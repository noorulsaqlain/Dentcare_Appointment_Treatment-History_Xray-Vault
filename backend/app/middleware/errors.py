from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from pymongo.errors import PyMongoError
from app.database.connection import record_mongo_operation_failure
from app.database.diagnostics import classify_mongo_failure
import logging

logger = logging.getLogger("dentcare.errors")


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Overrides default FastAPI 422 error response to maintain contract parity with Express 400.
    Express returns { success: false, error: "..." } with HTTP 400.
    """
    errors = exc.errors()
    if errors:
        first_err = errors[0]
        field = ".".join(str(loc) for loc in first_err.get("loc", []) if loc != "body")
        msg = first_err.get("msg", "Invalid value")
        error_msg = f"{field}: {msg}" if field else msg
    else:
        error_msg = "Validation failed"

    logger.warning("Validation error on %s %s: %s", request.method, request.url.path, error_msg)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"success": False, "detail": error_msg, "code": "VALIDATION_ERROR", "error": error_msg}
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """
    Standardizes HTTPException to Express format: { success: false, error: "..." }
    """
    error_msg = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    code = f"HTTP_{exc.status_code}"
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "detail": error_msg, "code": code, "error": error_msg}
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catches unhandled exceptions, logs them securely without leaking stack traces in production.
    """
    if isinstance(exc, PyMongoError):
        category = classify_mongo_failure(exc)
        if category != "unknown":
            record_mongo_operation_failure(exc, "request_database_operation")
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "success": False,
                    "detail": "DentCare database service is temporarily unavailable. Please retry.",
                    "code": "DATABASE_UNAVAILABLE",
                    "error": "DentCare database service is temporarily unavailable. Please retry.",
                },
            )
    logger.error(
        "Unhandled server exception on %s %s (%s)",
        request.method,
        request.url.path,
        type(exc).__name__,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"success": False, "detail": "Server Error", "code": "INTERNAL_SERVER_ERROR", "error": "Server Error"}
    )
