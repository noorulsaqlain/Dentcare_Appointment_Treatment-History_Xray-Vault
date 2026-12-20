import time
import uuid
import re
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from app.core.config import settings


class _RequestBodyTooLarge(Exception):
    pass


class RequestSizeLimitMiddleware:
    """Caps API request bodies, including streamed requests without Content-Length."""

    GENERAL_LIMIT_BYTES = 2 * 1024 * 1024
    MULTIPART_OVERHEAD_BYTES = 1024 * 1024

    def __init__(self, app):
        self.app = app
        self.upload_limit_bytes = min(max(1, settings.MAX_UPLOAD_SIZE_BYTES), 10 * 1024 * 1024) + self.MULTIPART_OVERHEAD_BYTES

    @staticmethod
    async def _reject(scope, receive, send):
        response = JSONResponse(
            status_code=413,
            content={
                "success": False,
                "detail": "Request body exceeds the allowed size.",
                "code": "REQUEST_TOO_LARGE",
                "error": "Request body exceeds the allowed size.",
            },
        )
        await response(scope, receive, send)

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "").rstrip("/")
        upload_path = f"{settings.API_V1_PREFIX.rstrip('/')}/xrays/upload"
        limit = self.upload_limit_bytes if path == upload_path else self.GENERAL_LIMIT_BYTES
        headers = dict(scope.get("headers", []))
        raw_length = headers.get(b"content-length")
        if raw_length:
            try:
                if int(raw_length) > limit:
                    await self._reject(scope, receive, send)
                    return
            except ValueError:
                await self._reject(scope, receive, send)
                return

        received_bytes = 0

        async def limited_receive():
            nonlocal received_bytes
            message = await receive()
            if message.get("type") == "http.request":
                received_bytes += len(message.get("body", b""))
                if received_bytes > limit:
                    raise _RequestBodyTooLarge
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _RequestBodyTooLarge:
            await self._reject(scope, receive, send)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Applies security headers to every HTTP response:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - X-XSS-Protection: 1; mode=block
    - Referrer-Policy: strict-origin-when-cross-origin
    - Strict-Transport-Security: max-age=31536000; includeSubDomains
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class RequestIdMiddleware(BaseHTTPMiddleware):
    """
    Injects or propagates an X-Request-ID header for distributed tracing and logging.
    Also measures response duration in X-Response-Time.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        provided_request_id = request.headers.get("X-Request-ID", "")
        request_id = provided_request_id if re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}", provided_request_id) else str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()
        
        response: Response = await call_next(request)
        
        process_time_ms = (time.perf_counter() - start_time) * 1000.0
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{process_time_ms:.2f}ms"
        return response
