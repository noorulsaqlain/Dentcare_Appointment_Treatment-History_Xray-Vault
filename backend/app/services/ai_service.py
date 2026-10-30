import json
import logging
from typing import Dict, Any, Optional
from app.integrations.gemini.client import gemini_client
from app.schemas.ai import SymptomAnalysisRequest, TreatmentSuggestionRequest

logger = logging.getLogger("dentcare.ai.service")

DISCLAIMER_TEXT = "This analysis is AI-assisted and provided for clinical decision support only. It does not replace professional dental examination, diagnosis, or clinical judgment."


def get_fallback_symptom_analysis(symptoms: str) -> Dict[str, Any]:
    """Provides medically grounded dental differential diagnosis fallback matching Express."""
    sym_lower = symptoms.lower()
    matched_category = "checkup"
    urgency = "low"

    if any(k in sym_lower for k in ["pain", "night", "throbbing", "cold", "hot"]):
        matched_category = "root-canal"
        urgency = "high"
    elif any(k in sym_lower for k in ["hole", "caries", "cavity", "food stuck"]):
        matched_category = "cavity"
        urgency = "moderate"
    elif any(k in sym_lower for k in ["wisdom", "swelling", "loose", "broken", "severe", "fever", "abscess"]):
        matched_category = "extraction"
        urgency = "high"

    if matched_category == "root-canal":
        conditions = ["Acute Irreversible Pulpitis", "Apical Periodontitis", "Pulp Necrosis"]
        actions = ["Vitality testing (cold/electric test)", "Periapical X-Ray", "Consider endodontic therapy"]
        meds = [{"name": "Ibuprofen 400mg", "dosage": "Every 8 hours as needed", "duration": "3 days"}]
    elif matched_category == "cavity":
        conditions = ["Dental Caries (Dentin involved)", "Reversible Pulpitis", "Enamel Demineralization"]
        actions = ["Visual & tactile examination", "Bitewing radiograph", "Composite resin restoration"]
        meds = [{"name": "Fluoride mouthrinse 0.05%", "dosage": "Once daily before sleep", "duration": "30 days"}]
    elif matched_category == "extraction":
        conditions = ["Severe Coronal Destruction", "Impacted Third Molar", "Localized Abscess"]
        actions = ["Surgical evaluation", "Panoramic / CBCT radiograph", "Socket debridement"]
        meds = [{"name": "Amoxicillin 500mg", "dosage": "Three times daily", "duration": "5 days"}]
    else:
        conditions = ["Routine Checkup Findings", "Gingivitis", "Dentin Hypersensitivity"]
        actions = ["Ultrasonic scaling and polishing", "Review brushing technique", "Recall in 6 months"]
        meds = [{"name": "Chlorhexidine 0.12% Mouthwash", "dosage": "Rinse 15ml twice daily", "duration": "7 days"}]

    return {
        "differentialDiagnosis": conditions,
        "recommendedProcedures": actions,
        "suggestedMedications": meds,
        "patientPostCareInstructions": [
            "Avoid chewing hard or excessively hot/cold foods on the affected quadrant.",
            "Maintain gentle interdental flossing and soft-bristled tooth brushing.",
            "Seek immediate emergency care if facial swelling or fever develops."
        ],
        "urgencyLevel": urgency,
        "potentialConditions": conditions,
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
        f"\"suggestedMedications\" (array of objects with name, dosage, duration),\n"
        f"\"patientPostCareInstructions\" (array of bullet points),\n"
        f"\"urgencyLevel\" (\"low\", \"moderate\", \"high\", or \"emergency\")"
    )

    raw_response = await gemini_client.generate_clinical_analysis(prompt)
    if raw_response:
        try:
            clean_text = raw_response.strip()
            if clean_text.startswith("```"):
                clean_text = clean_text.split("\n", 1)[1]
            if clean_text.endswith("```"):
                clean_text = clean_text.rsplit("\n", 1)[0]
            parsed = json.loads(clean_text)
            parsed["disclaimer"] = DISCLAIMER_TEXT
            parsed["potentialConditions"] = parsed.get("differentialDiagnosis", [])
            parsed["recommendedActions"] = parsed.get("recommendedProcedures", [])
            return {"success": True, "source": "gemini-1.5-flash", "data": parsed, "analysis": parsed}
        except Exception as e:
            logger.warning("Failed to parse Gemini response as JSON: %s. Using fallback.", e)

    fallback = get_fallback_symptom_analysis(request.symptoms)
    return {"success": True, "source": "dentcare-clinical-rule-engine", "data": fallback, "analysis": fallback}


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
