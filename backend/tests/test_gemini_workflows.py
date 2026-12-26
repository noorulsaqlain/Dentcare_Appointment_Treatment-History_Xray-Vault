from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.integrations.gemini.client import GeminiClient
from app.schemas.ai import SymptomAnalysisRequest


@pytest.mark.parametrize("age", ["Adult", 35, "35"])
def test_symptom_age_formats(age):
    request = SymptomAnalysisRequest(symptoms="Tooth sensitivity", patientAge=age)
    assert request.patientAge in ("Adult", 35)


def test_symptom_age_out_of_range():
    with pytest.raises(ValidationError):
        SymptomAnalysisRequest(symptoms="Tooth sensitivity", patientAge=200)


@pytest.mark.asyncio
async def test_transient_provider_failure_retries_once():
    class Unavailable(Exception):
        status_code = 503

    generate = AsyncMock(side_effect=[Unavailable(), SimpleNamespace(text='{"ok":true}')])
    client = GeminiClient()
    client._client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate)))
    assert await client.generate_clinical_analysis("Example") == '{"ok":true}'
    assert generate.await_count == 2
