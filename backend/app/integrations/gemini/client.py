import json
import logging
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger("dentcare.ai.gemini")


class GeminiClient:
    """Wrapper for Google Gemini API with clinical fallback handling."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL
        self._client = None
        if self.api_key:
            try:
                from google import genai
                self._client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.warning("Could not initialize google.genai Client: %s", e)

    async def generate_clinical_analysis(self, prompt: str) -> Optional[str]:
        """Calls Gemini model with prompt, returning raw text or None."""
        if not self._client:
            return None
        try:
            # Synchronous SDK call wrapped or async client
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            return response.text
        except Exception as e:
            logger.error("Gemini API call error: %s", e)
            return None


gemini_client = GeminiClient()
