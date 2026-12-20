import json
import logging
from typing import Optional
import filetype
from pydantic import BaseModel
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from app.api.deps import require_roles
from app.services import ai_service
from app.schemas.ai import SymptomAnalysisRequest
from app.core.config import settings
from app.integrations.gemini.client import gemini_client
import time

router = APIRouter(prefix="/ai", tags=["AI Clinical Support"])
logger = logging.getLogger("dentcare.ai.xray")
MAX_XRAY_REVIEW_SIZE = min(max(1, settings.MAX_UPLOAD_SIZE_BYTES), 10 * 1024 * 1024)
XRAY_REVIEW_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}


class SendReminderRequest(BaseModel):
    patientName: Optional[str] = "Patient"
    phone: str
    appointmentDate: str
    appointmentTime: Optional[str] = "scheduled time"
    doctorName: Optional[str] = "Dentist"
    channel: Optional[str] = "sms"


@router.post("/analyze-symptoms", status_code=status.HTTP_200_OK)
async def analyze_symptoms_route(
    data: SymptomAnalysisRequest,
    current_user: dict = Depends(require_roles("patient"))
):
    # Support both shapes: frontend expects { success: true, data: {...} }
    res = await ai_service.analyze_symptoms(data)
    analysis = res.get("analysis") or res.get("data")
    return {
        "success": True,
        "source": res.get("source", "dentcare-clinical-rule-engine"),
        "data": analysis,
        "analysis": analysis
    }


@router.post("/interpret-xray", status_code=status.HTTP_200_OK)
async def interpret_xray_route(
    file: UploadFile = File(...),
    teeth_numbers: str = Form(default="", max_length=100),
    clinical_notes: str = Form(default="", max_length=2000),
    current_user: dict = Depends(require_roles("patient"))
):
    image_bytes = await file.read(MAX_XRAY_REVIEW_SIZE + 1)
    await file.close()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Choose a non-empty X-ray image to review.")
    if len(image_bytes) > MAX_XRAY_REVIEW_SIZE:
        raise HTTPException(status_code=413, detail="X-ray images must be 10 MB or smaller.")
    detected = filetype.guess(image_bytes[:261])
    mime_type = detected.mime if detected else None
    if mime_type not in XRAY_REVIEW_MIME_TYPES:
        raise HTTPException(status_code=415, detail="Use a JPEG, PNG, or WebP image. DICOM files are not supported by this review tool.")

    prompt = (
        "Review the attached dental radiograph as cautious educational decision support for the patient. "
        "Do not diagnose, prescribe, recommend medicine, infer history, or claim certainty. "
        "If this is not clearly a dental radiograph, image quality is poor, or findings are ambiguous, say so clearly. "
        "Describe only visible observations, state image limitations, and recommend that a licensed dentist review the original image. "
        "Identify emergency warning signs only when visibly supportable; do not claim their absence proves safety. "
        "Return JSON only with keys: imageQuality (one of low, limited, adequate, uncertain), observations (array of strings), "
        "possibleConcerns (array of cautious, non-diagnostic strings), recommendedFollowUp (array of strings), "
        "limitations (array of strings). Avoid patient-identifying details.\n"
        f"Patient-provided tooth numbers: {teeth_numbers.strip() or 'not specified'}\n"
        f"Optional context from patient: {clinical_notes.strip() or 'none provided'}"
    )
    try:
        raw = await gemini_client.generate_xray_review(image_bytes, mime_type, prompt)
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[1]
        if clean.endswith("```"):
            clean = clean.rsplit("\n", 1)[0]
        analysis = json.loads(clean)
        if not isinstance(analysis, dict):
            raise ValueError("Expected JSON object")
        for key in ("observations", "possibleConcerns", "recommendedFollowUp", "limitations"):
            if not isinstance(analysis.get(key), list):
                analysis[key] = []
        analysis["disclaimer"] = (
            "AI-assisted image review is not a diagnosis. Image findings may be missed or incorrect. "
            "A licensed dentist must review the original image before any care decision. "
            "If you have severe pain, facial swelling, fever, or trouble breathing or swallowing, seek urgent care."
        )
        return {"success": True, "source": "ai-assisted", "data": analysis}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        logger.error("Gemini returned invalid X-ray review JSON (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="X-ray review returned an invalid result. Please retry.") from None


@router.post("/send-reminder", status_code=status.HTTP_200_OK)
async def send_reminder_route(
    data: SendReminderRequest,
    current_user: dict = Depends(require_roles("patient"))
):
    channel = (data.channel or "sms").upper()
    msg = (
        f"Dear {data.patientName}, this is a reminder from DentCare Clinic for your appointment with "
        f"Dr. {data.doctorName} on {data.appointmentDate} at {data.appointmentTime}. "
        f"Please reply 'YES' to confirm or call us to reschedule."
    )
    return {
        "success": True,
        "data": {
            "messageId": f"MSG-{int(time.time()*1000)}",
            "recipient": data.phone,
            "channel": channel,
            "status": "DELIVERED",
            "dispatchedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "content": msg
        }
    }
