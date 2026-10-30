from fastapi import APIRouter, Depends, status
from app.api.deps import get_current_user
from app.schemas.ai import SymptomAnalysisRequest, TreatmentSuggestionRequest
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI Clinical Support"])


@router.post("/analyze-symptoms", status_code=status.HTTP_200_OK)
async def analyze_symptoms_route(
    data: SymptomAnalysisRequest,
    current_user: dict = Depends(get_current_user)
):
    return await ai_service.analyze_symptoms(data)


@router.post("/treatment-suggestions", status_code=status.HTTP_200_OK)
async def treatment_suggestions_route(
    data: TreatmentSuggestionRequest,
    current_user: dict = Depends(get_current_user)
):
    return await ai_service.get_treatment_suggestions(data)
