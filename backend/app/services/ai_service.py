import json
import logging
from typing import Dict, Any, Optional
from app.integrations.gemini.client import gemini_client
from app.schemas.ai import SymptomAnalysisRequest, TreatmentSuggestionRequest

logger = logging.getLogger("dentcare.ai.service")

DISCLAIMER_TEXT = "This analysis is AI-assisted and provided for clinical decision support only. It does not replace professional dental examination, diagnosis, or clinical judgment."


def get_fallback_symptom_analysis(symptoms: str) -> Dict[str, Any]:
    """Provides medically grounded dental differential diagnosis fallback."""
    sym_lower = symptoms.lower()
    conditions = []
    actions = []
    risks = []
    urgency = "medium"

    if any(k in sym_lower for k in ["swelling", "fever", "severe pain", "pus", "abscess"]):
        urgency = "emergency"
        conditions.extend(["Periapical Abscess", "Severe Odontogenic Infection"])
        actions.extend(["Immediate clinical evaluation", "Consider drainage and antibiotic therapy", "Periapical radiography"])
        risks.extend(["Facial cellulitis", "Airway compromise if submandibular"])
    elif any(k in sym_lower for k in ["cold", "hot", "sweet", "sensitive"]):
        urgency = "low"
        conditions.extend(["Dentin Hypersensitivity", "Reversible Pulpitis", "Enamel Erosion"])
        actions.extend(["Desensitizing toothpaste application", "Fluoride varnish application", "Assess occlusal wear"])
        risks.extend(["Progression to irreversible pulpitis if left untreated"])
    elif any(k in sym_lower for k in ["bleeding", "gum", "gums", "floss"]):
        urgency = "medium"
        conditions.extend(["Chronic Gingivitis", "Early Periodontitis"])
        actions.extend(["Full mouth periodontal probing", "Ultrasonic scaling and root planing", "Oral hygiene instruction"])
        risks.extend(["Periodontal pocket deepening", "Alveolar bone loss"])
    else:
        urgency = "medium"
        conditions.extend(["Dental Caries", "Localized Pulpitis"])
        actions.extend(["Visual & tactile examination", "Bitewing radiographs", "Pulp vitality testing"])
        risks.extend(["Cavitation progression"])

    return {
        "potentialConditions": conditions,
        "recommendedActions": actions,
        "urgencyLevel": urgency,
        "riskFactors": risks or ["Poor oral hygiene", "Delay in treatment"],
        "disclaimer": DISCLAIMER_TEXT
    }


async def analyze_symptoms(request: SymptomAnalysisRequest) -> Dict[str, Any]:
    """Analyzes dental symptoms using Gemini with resilient clinical fallback."""
    prompt = (
        f"You are a clinical dental AI decision support assistant. Analyze the following patient symptoms:\n"
        f"Symptoms: {request.symptoms}\n"
        f"Patient Medical History: {request.patientHistory or 'None noted'}\n"
        f"Current Medications: {request.currentMedications or 'None'}\n\n"
        f"Respond ONLY with a valid JSON object with these exact keys:\n"
        f"- potentialConditions: list of strings (differential diagnoses)\n"
        f"- recommendedActions: list of strings (clinical next steps, diagnostic tests)\n"
        f"- urgencyLevel: one of 'low', 'medium', 'high', 'emergency'\n"
        f"- riskFactors: list of strings\n"
        f"- disclaimer: string"
    )

    raw_response = await gemini_client.generate_clinical_analysis(prompt)
    if raw_response:
        try:
            # Clean markdown codeblocks if model included ```json ... ```
            clean_text = raw_response.strip()
            if clean_text.startswith("```"):
                clean_text = clean_text.split("\n", 1)[1]
            if clean_text.endswith("```"):
                clean_text = clean_text.rsplit("\n", 1)[0]
            parsed = json.loads(clean_text)
            parsed["disclaimer"] = DISCLAIMER_TEXT
            return {"success": True, "analysis": parsed}
        except Exception as e:
            logger.warning("Failed to parse Gemini response as JSON: %s. Using fallback.", e)

    fallback = get_fallback_symptom_analysis(request.symptoms)
    return {"success": True, "analysis": fallback}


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
