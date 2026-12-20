import logging
import asyncio
import time
import httpx
from typing import Optional
from app.core.config import settings

logger = logging.getLogger("dentcare.ai.gemini")


class GeminiClient:
    """Wrapper for Google Gemini API with clinical fallback handling."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY.strip()
        self.model = settings.GEMINI_MODEL.strip() or "gemini-3.5-flash-lite"
        self._client = None
        if self.api_key:
            try:
                from google import genai
                from google.genai import types
                self._client = genai.Client(
                    api_key=self.api_key,
                    http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
                )
            except Exception as exc:
                logger.error("Gemini client initialization failed (%s)", type(exc).__name__)

    async def _generate(self, content, deadline: float) -> str:
        """Bound total latency and retry a transient provider failure once."""
        if not self._client:
            raise RuntimeError("Gemini is not configured. Set GEMINI_API_KEY in backend/.env and restart the API.")
        end = time.monotonic() + deadline
        for attempt in range(2):
            remaining = end - time.monotonic()
            if remaining <= 0:
                break
            try:
                from google.genai import types
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=self.model, contents=content,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            max_output_tokens=1600,
                        ),
                    ),
                    timeout=remaining,
                )
                if not response.text:
                    raise ValueError("Empty response")
                return response.text
            except Exception as exc:
                code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
                transient = code in (502, 503, 504) or isinstance(exc, (TimeoutError, ConnectionError, httpx.TransportError))
                logger.warning("Gemini request failed (%s, status=%s)", type(exc).__name__, code)
                if attempt == 0 and transient and end - time.monotonic() > 2:
                    await asyncio.sleep(0.5)
                    continue
                break
        raise RuntimeError("The live AI service is temporarily unavailable. Please try again.") from None

    async def generate_clinical_analysis(self, prompt: str) -> Optional[str]:
        return await self._generate(prompt, 24)

    async def generate_xray_review(self, image_bytes: bytes, mime_type: str, prompt: str) -> str:
        """Send an in-memory diagnostic image to Gemini without logging image data."""
        from google.genai import types
        return await self._generate([prompt, types.Part.from_bytes(data=image_bytes, mime_type=mime_type)], 42)


gemini_client = GeminiClient()
