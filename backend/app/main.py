import asyncio
from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.database import connection as database_connection
from app.database.connection import connect_to_mongo, close_mongo_connection
from app.middleware.errors import (
    validation_exception_handler,
    http_exception_handler,
    generic_exception_handler,
)
from app.middleware.security import SecurityHeadersMiddleware, RequestIdMiddleware
from app.middleware.security import RequestSizeLimitMiddleware
from app.core.rate_limits import limiter
from app.api.routes import (
    auth,
    patients,
    appointments,
    treatments,
    ai,
    dashboard,
    admin,
    xrays,
    invoices,
    audit,
    webhooks,
    notifications,
    admin_management,
    clinic_services,
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("dentcare.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manages application startup and shutdown lifecycle."""
    logger.info("Initializing %s v%s...", settings.PROJECT_NAME, settings.VERSION)
    try:
        await connect_to_mongo()
    except RuntimeError:
        logger.warning("MongoDB is unavailable; API will start with readiness reported as unhealthy.")

    retry_task = asyncio.create_task(_retry_mongo_connection())
    try:
        yield
    finally:
        retry_task.cancel()
        try:
            await retry_task
        except asyncio.CancelledError:
            pass
        logger.info("Shutting down %s...", settings.PROJECT_NAME)
        await close_mongo_connection()


async def _retry_mongo_connection() -> None:
    """Re-attempt Atlas connectivity in the background after a startup outage."""
    while True:
        if database_connection.database_ready:
            await asyncio.sleep(5)
            continue
        await asyncio.sleep(max(1.0, database_connection.seconds_until_mongo_retry()))
        if database_connection.database_ready:
            continue
        await database_connection.ensure_mongo_connection()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Register Exception Handlers for Strict Express Contract Parity
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(Exception, generic_exception_handler)
app.state.limiter = limiter

# Custom Middlewares
app.add_middleware(RequestSizeLimitMiddleware)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

# CORS Middleware
origins = settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else [settings.CORS_ORIGINS]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-DentCare-Request", "X-DentCare-Selected-Role", "X-Request-ID"],
)

# API Routers under /api
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(patients.router, prefix=settings.API_V1_PREFIX)
app.include_router(appointments.router, prefix=settings.API_V1_PREFIX)
app.include_router(treatments.router, prefix=settings.API_V1_PREFIX)
app.include_router(ai.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)
app.include_router(xrays.router, prefix=settings.API_V1_PREFIX)
app.include_router(invoices.router, prefix=settings.API_V1_PREFIX)
app.include_router(audit.router, prefix=settings.API_V1_PREFIX)
app.include_router(webhooks.router, prefix=settings.API_V1_PREFIX)
app.include_router(notifications.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_management.router, prefix=settings.API_V1_PREFIX)
app.include_router(clinic_services.router, prefix=settings.API_V1_PREFIX)


@app.get("/", status_code=status.HTTP_200_OK, tags=["Health"])
async def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "online"
    }


@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
@app.get("/api/health", status_code=status.HTTP_200_OK, tags=["Health"])
async def health_check():
    database = await database_connection.ensure_mongo_connection()
    if database is None:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=database_connection.get_mongo_health_state(),
        )
    try:
        await database.command("ping")
    except Exception as exc:
        database_connection.record_mongo_failure(exc, "health_ping")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=database_connection.get_mongo_health_state(),
        )
    database_connection.record_mongo_health_success()
    return database_connection.get_mongo_health_state()
