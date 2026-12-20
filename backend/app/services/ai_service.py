import json
import logging
from typing import Dict, Any, Optional
from app.integrations.gemini.client import gemini_client
from app.schemas.ai import SymptomAnalysisRequest, TreatmentSuggestionRequest

logger = logging.getLogger("dentcare.ai.service")

DISCLAIMER_TEXT = "AI decision support only; not a diagnosis or prescription. A licensed dentist or pharmacist must review any medicine advice. Do not start antibiotics or change prescription medicines without a clinician's instructions. Seek urgent care for facial/neck swelling, fever, or trouble breathing or swallowing."


def get_fallback_symptom_analysis(symptoms: str) -> Dict[str, Any]:
    """Give safe triage guidance without pretending to diagnose offline."""
    sym_lower = symptoms.lower()
    breathing_or_swallowing = any(term in sym_lower for term in ("trouble breathing", "difficulty breathing", "can't swallow", "cannot swallow", "difficulty swallowing"))
    urgent_signs = any(term in sym_lower for term in ("swelling", "fever", "face swollen", "jaw swollen", "abscess"))
    urgency = "emergency" if breathing_or_swallowing else "high" if urgent_signs else "moderate" if any(term in sym_lower for term in ("pain", "toothache", "bleeding", "broken")) else "uncertain"
    actions = ["Arrange an examination with a licensed dentist; text symptoms alone cannot confirm a diagnosis."]
    if urgent_signs:
        actions.insert(0, "Contact an urgent dental service today, especially if swelling is increasing or fever is present.")
    if breathing_or_swallowing:
        actions.insert(0, "Seek emergency medical care now for breathing or swallowing difficulty.")
    return {
        "differentialDiagnosis": ["A diagnosis cannot be determined safely from text alone."],
        "recommendedProcedures": actions,
        "suggestedMedications": [],
        "patientPostCareInstructions": [
            "Avoid foods or drinks that trigger the symptoms and chew on the other side if comfortable.",
            "For temporary pain relief, ask a pharmacist about suitable over-the-counter options and follow the package label.",
            "Do not start antibiotics or change prescription medicines without a clinician's instructions."
        ],
        "urgencyLevel": urgency,
        "potentialConditions": ["A diagnosis cannot be determined safely from text alone."],
        "recommendedActions": actions,
        "disclaimer": DISCLAIMER_TEXT
    }


async def analyze_symptoms(request: SymptomAnalysisRequest) -> Dict[str, Any]:
    """Analyzes dental symptoms using Gemini with resilient clinical fallback."""
    med_history = getattr(request, "medicalHistory", None) or getattr(request, "patientHistory", None) or "None reported"
    current_meds = getattr(request, "currentMedications", None) or getattr(request, "medications", None) or "None"
    teeth_nums = getattr(request, "teethNumbers", None) or "Unspecified"

    prompt = (
        f"You are an expert dental clinical decision support AI for DentCare clinic.\n"
        f"Analyze these patient parameters:\n"
        f"- Patient Age: {getattr(request, 'patientAge', 'Adult')}\n"
        f"- Teeth Numbers (Universal): {teeth_nums}\n"
        f"- Reported Symptoms: \"{request.symptoms}\"\n"
        f"- Pertinent Medical History: \"{med_history}\"\n"
        f"- Current Medications: \"{current_meds}\"\n\n"
        f"Provide a structured clinical suggestion in valid JSON with these exact keys:\n"
        f"\"differentialDiagnosis\" (array of 2-3 possible conditions),\n"
        f"\"recommendedProcedures\" (array of procedures),\n"
        f"\"suggestedMedications\" (array of objects with name and generalAdvice; no individualized doses),\n"
        f"\"patientPostCareInstructions\" (array of bullet points),\n"
        f"\"urgencyLevel\" (\"low\", \"moderate\", \"high\", or \"emergency\")"
    )

    prompt += (
        "\nSafety rules: do not diagnose definitively; do not prescribe antibiotics, prescription drugs, or individualized doses. "
        "For temporary pain relief, give only general OTC options and advise checking the label and asking a pharmacist, "
        "especially for pregnancy, children, allergies, chronic illness, or other medicines. Include urgent red flags. "
        "Set suggestedMedications to an empty array unless only general, non-prescriptive OTC guidance is appropriate. "
        "Return JSON only."
    )

    try:
        raw_response = await gemini_client.generate_clinical_analysis(prompt)
    except RuntimeError:
        logger.warning("Gemini unavailable; returning clearly labeled safe triage guidance.")
        fallback = get_fallback_symptom_analysis(request.symptoms)
        return {"success": True, "source": "offline-safe-guidance", "data": fallback, "analysis": fallback}
    if raw_response:
        try:
            clean_text = raw_response.strip()
            if clean_text.startswith("```"):
                clean_text = clean_text.split("\n", 1)[1]
            if clean_text.endswith("```"):
                clean_text = clean_text.rsplit("\n", 1)[0]
            parsed = json.loads(clean_text)
            parsed["disclaimer"] = DISCLAIMER_TEXT
            parsed["suggestedMedications"] = parsed.get("suggestedMedications") or []
            parsed["potentialConditions"] = parsed.get("differentialDiagnosis", [])
            parsed["recommendedActions"] = parsed.get("recommendedProcedures", [])
            return {"success": True, "source": "ai-assisted", "data": parsed, "analysis": parsed}
        except Exception as exc:
            logger.warning("Gemini response was not valid clinical JSON (%s); using safe guidance.", type(exc).__name__)

    fallback = get_fallback_symptom_analysis(request.symptoms)
    return {"success": True, "source": "offline-safe-guidance", "data": fallback, "analysis": fallback}


async def get_treatment_suggestions(request: TreatmentSuggestionRequest) -> Dict[str, Any]:
    """Returns AI-guided treatment considerations for a diagnosed dental condition."""
    return {
        "success": True,
        "suggestions": {
            "condition": request.condition,
            "severity": request.severity,
            "primaryTreatment": f"Standard clinical restorative or periodontal protocol for {request.condition}",
            "alternatives": ["Minimally invasive therapy", "Watchful monitoring with topical remineralization"],
            "precautions": ["Verify patient drug allergies before prescribing analgesics/antibiotics"],
            "disclaimer": DISCLAIMER_TEXT
        }
    }
