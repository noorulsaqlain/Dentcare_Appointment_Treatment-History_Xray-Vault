import asyncio
from datetime import datetime, timezone
from typing import Optional
from pymongo import AsyncMongoClient, ASCENDING
from pymongo.asynchronous.database import AsyncDatabase
from fastapi import HTTPException, status
from app.core.config import settings
from app.database.diagnostics import classify_mongo_failure, safe_mongo_failure_summary
import logging
from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError

logger = logging.getLogger("dentcare.database")

client: Optional[AsyncMongoClient] = None
db: Optional[AsyncDatabase] = None
database_ready = False
_database_initialized = False
connection_failure_category: Optional[str] = None
_connection_checked_at: Optional[str] = None
_connection_lock = asyncio.Lock()
_retry_delay_seconds = 2
_next_retry_at = 0.0


def _checked_at() -> str:
    return datetime.now(timezone.utc).isoformat()


def record_mongo_failure(exc: Exception, step: str) -> str:
    """Record and log a Mongo failure using only safe, classified details."""
    global database_ready, connection_failure_category, _connection_checked_at
    global _retry_delay_seconds, _next_retry_at

    category = classify_mongo_failure(exc)
    database_ready = False
    connection_failure_category = category
    _connection_checked_at = _checked_at()
    try:
        _next_retry_at = asyncio.get_running_loop().time() + _retry_delay_seconds
    except RuntimeError:
        _next_retry_at = 0.0
    error_code = getattr(exc, "code", None)
    if not isinstance(error_code, int):
        error_code = "none"
    logger.error(
        "mongodb_connection_failed step=%s exception_type=%s error_code=%s reason=%s detail=%s",
        step,
        type(exc).__name__,
        error_code,
        category,
        safe_mongo_failure_summary(category, error_code if isinstance(error_code, int) else None),
    )
    _retry_delay_seconds = min(_retry_delay_seconds * 2, 60)
    return category


def record_mongo_operation_failure(exc: Exception, step: str) -> None:
    """Only invalidate the shared connection for a confirmed connection failure."""
    if isinstance(exc, (ConfigurationError, ServerSelectionTimeoutError)) or (
        isinstance(exc, OperationFailure) and getattr(exc, "code", None) == 18
    ):
        record_mongo_failure(exc, step)
    else:
        logger.error("mongodb_operation_failed step=%s exception_type=%s", step, type(exc).__name__)


def get_mongo_health_state() -> dict:
    """Return a secret-free snapshot suitable for the health endpoint."""
    return {
        "status": "healthy" if database_ready else "unhealthy",
        "database": "connected" if database_ready else "unavailable",
        "reason": "unknown" if database_ready else connection_failure_category or "unknown",
        "checkedAt": _connection_checked_at or _checked_at(),
    }


def record_mongo_health_success() -> None:
    """Refresh the last successful diagnostic timestamp after a ping."""
    global database_ready, connection_failure_category, _connection_checked_at
    database_ready = True
    connection_failure_category = None
    _connection_checked_at = _checked_at()


async def connect_to_mongo() -> None:
    """Connect once and initialize indexes, serialized with lazy retries."""
    async with _connection_lock:
        await _connect_to_mongo_locked()


async def _connect_to_mongo_locked() -> None:
    """Connect or reuse the process-wide client; caller owns the connection lock."""
    global client, db, database_ready, connection_failure_category, _database_initialized
    global _connection_checked_at, _retry_delay_seconds, _next_retry_at

    logger.info("Connecting to MongoDB...")
    mongo_client = client
    step = "client_initialization"
    try:
        if mongo_client is None:
            client_kwargs = {
                "serverSelectionTimeoutMS": 30000,
                "connectTimeoutMS": 20000,
                "socketTimeoutMS": 30000,
                "maxPoolSize": 50,
                "minPoolSize": 0,
                "maxIdleTimeMS": 45000,
                "retryWrites": True,
                "appName": "DentCare API",
            }
            try:
                import certifi
                client_kwargs["tlsCAFile"] = certifi.where()
            except ImportError:
                pass

            mongo_client = AsyncMongoClient(
                settings.MONGO_URI,
                **client_kwargs,
            )
            client = mongo_client
        db = mongo_client[settings.DB_NAME]
        step = "ping"
        await mongo_client.admin.command("ping")
        logger.info("MongoDB ping succeeded for database: %s", settings.DB_NAME)
        if not _database_initialized:
            step = "index_initialization"
            await ensure_indexes(db)
            step = "default_clinic_initialization"
            await ensure_default_clinic(db)
            step = "staff_account_initialization"
            from app.core.staff_auth import seed_staff_accounts
            await seed_staff_accounts(db)
            _database_initialized = True
        database_ready = True
        connection_failure_category = None
        _connection_checked_at = _checked_at()
        _retry_delay_seconds = 2
        _next_retry_at = 0.0
        logger.info("MongoDB initialization completed successfully.")
    except Exception as exc:
        record_mongo_failure(exc, step)
        raise RuntimeError(
            "MongoDB is unavailable. Verify MONGODB_URI, the Atlas database user/password, and Atlas Network Access."
        ) from None


async def ensure_mongo_connection() -> Optional[AsyncDatabase]:
    """Retry a failed connection on demand with shared exponential backoff."""
    if database_ready and db is not None:
        return db
    loop = asyncio.get_running_loop()
    if loop.time() < _next_retry_at:
        return None
    async with _connection_lock:
        if database_ready and db is not None:
            return db
        if loop.time() < _next_retry_at:
            return None
        try:
            await _connect_to_mongo_locked()
        except RuntimeError:
            return None
        return db if database_ready else None


def seconds_until_mongo_retry() -> float:
    """Expose only a delay for the lifespan retry loop."""
    try:
        return max(0.0, _next_retry_at - asyncio.get_running_loop().time())
    except RuntimeError:
        return 0.0


async def close_mongo_connection() -> None:
    """Closes the one process-wide MongoDB client pool."""
    global client, db, database_ready, connection_failure_category, _connection_checked_at, _database_initialized
    mongo_client = client
    client = None
    db = None
    database_ready = False
    _database_initialized = False
    connection_failure_category = None
    _connection_checked_at = _checked_at()
    if mongo_client:
        logger.info("Closing MongoDB connection...")
        await mongo_client.close()
        logger.info("MongoDB connection closed.")


async def ensure_indexes(database: AsyncDatabase) -> None:
    """Creates indexes matching schemas to maintain data integrity and performance."""
    # Replace the old globally-unique patientId index. Patient numbers are
    # unique within a clinic, and separate clinics may use the same sequence.
    async for index in await database.patients.list_indexes():
        keys = list(index.get("key", {}).items())
        if keys == [("patientId", ASCENDING)] and index.get("unique"):
            await database.patients.drop_index(index["name"])

    clerk_id_keys = [("clerkId", ASCENDING)]
    clerk_id_filter = {"clerkId": {"$gt": ""}}
    async for index in await database.users.list_indexes():
        keys = list(index.get("key", {}).items())
        if keys == clerk_id_keys and (not index.get("unique") or index.get("partialFilterExpression") != clerk_id_filter):
            await database.users.drop_index(index["name"])
    await database.users.create_index(
        clerk_id_keys,
        unique=True,
        partialFilterExpression=clerk_id_filter,
    )
    email_keys = [("email", ASCENDING)]
    email_filter = {"email": {"$gt": ""}}
    async for index in await database.users.list_indexes():
        keys = list(index.get("key", {}).items())
        if keys == email_keys and (not index.get("unique") or index.get("partialFilterExpression") != email_filter):
            await database.users.drop_index(index["name"])
    await database.users.create_index(
        email_keys,
        unique=True,
        partialFilterExpression=email_filter,
    )
    await database.users.create_index([("clinicId", ASCENDING), ("role", ASCENDING)])
    await database.users.create_index([("status", ASCENDING)])

    await database.users_staff.create_index([("email", ASCENDING)], unique=True)
    await database.users_staff.create_index([("role", ASCENDING)], unique=True)

    patient_number_keys = [("clinicId", ASCENDING), ("patientNumber", ASCENDING)]
    patient_number_filter = {"patientNumber": {"$type": "string"}}
    async for index in await database.patients.list_indexes():
        if list(index.get("key", {}).items()) == patient_number_keys and (not index.get("unique") or index.get("partialFilterExpression") != patient_number_filter):
            await database.patients.drop_index(index["name"])
    await database.patients.create_index(
        patient_number_keys,
        unique=True,
        partialFilterExpression=patient_number_filter,
    )
    patient_user_filter = {"userId": {"$type": "objectId"}}
    async for index in await database.patients.list_indexes():
        if list(index.get("key", {}).items()) == [("userId", ASCENDING)] and (not index.get("unique") or index.get("partialFilterExpression") != patient_user_filter):
            await database.patients.drop_index(index["name"])
    await database.patients.create_index(
        [("userId", ASCENDING)],
        unique=True,
        partialFilterExpression=patient_user_filter,
    )
    clerk_patient_filter = {"clerkUserId": {"$type": "string", "$gt": ""}}
    async for index in await database.patients.list_indexes():
        if list(index.get("key", {}).items()) == [("clerkUserId", ASCENDING)] and (
            not index.get("unique") or index.get("partialFilterExpression") != clerk_patient_filter
        ):
            await database.patients.drop_index(index["name"])
    await database.patients.create_index(
        [("clerkUserId", ASCENDING)],
        unique=True,
        partialFilterExpression=clerk_patient_filter,
    )
    await database.patients.create_index([("clinicId", ASCENDING), ("createdAt", ASCENDING)])
    await database.patients.create_index([("phone", ASCENDING)])
    await database.patients.create_index([("name", ASCENDING)])

    await database.appointments.create_index(
        [("clinicId", ASCENDING), ("dentistId", ASCENDING), ("date", ASCENDING), ("status", ASCENDING)]
    )
    await database.appointments.create_index([("clinicId", ASCENDING), ("patientId", ASCENDING), ("date", ASCENDING)])
    active_slot_filter = {
        "slotActive": True,
        "doctorId": {"$type": "objectId"},
        "slotDateTime": {"$type": "date"},
    }
    await database.appointments.create_index(
        [("doctorId", ASCENDING), ("slotDateTime", ASCENDING)],
        unique=True,
        partialFilterExpression=active_slot_filter,
        name="uniq_active_doctor_slot_datetime",
    )
    await database.appointments.create_index(
        [("doctorId", ASCENDING), ("slotMinuteKeys", ASCENDING)],
        unique=True,
        partialFilterExpression={
            "slotActive": True,
            "doctorId": {"$type": "objectId"},
            "slotMinuteKeys": {"$type": "array"},
        },
        name="uniq_active_doctor_slot_minute",
    )

    await database.treatments.create_index([("clinicId", ASCENDING), ("patientId", ASCENDING), ("createdAt", ASCENDING)])
    await database.xrays.create_index([("clinicId", ASCENDING), ("patientId", ASCENDING), ("createdAt", ASCENDING)])
    await database.xrays.create_index([("clinicId", ASCENDING), ("patientId", ASCENDING), ("takenDate", ASCENDING)])
    await database.xray_files.create_index([("xrayId", ASCENDING)], unique=True)
    invoice_number_keys = [("clinicId", ASCENDING), ("invoiceNumber", ASCENDING)]
    invoice_number_filter = {"invoiceNumber": {"$type": "string"}}
    async for index in await database.invoices.list_indexes():
        if list(index.get("key", {}).items()) == invoice_number_keys and (not index.get("unique") or index.get("partialFilterExpression") != invoice_number_filter):
            await database.invoices.drop_index(index["name"])
    await database.invoices.create_index(
        invoice_number_keys,
        unique=True,
        partialFilterExpression=invoice_number_filter,
    )
    await database.invoices.create_index([("clinicId", ASCENDING), ("patientId", ASCENDING), ("createdAt", ASCENDING)])

    await database.audit_logs.create_index([("clinicId", ASCENDING), ("timestamp", ASCENDING)])
    await database.audit_logs.create_index([("clinicId", ASCENDING), ("createdAt", ASCENDING)])
    await database.audit_logs.create_index([("clinicId", ASCENDING), ("action", ASCENDING), ("timestamp", ASCENDING)])
    await database.services.create_index([("clinicId", ASCENDING), ("isActive", ASCENDING), ("name", ASCENDING)])
    await database.notifications.create_index([("clinicId", ASCENDING), ("userId", ASCENDING), ("createdAt", ASCENDING)])
    await database.notifications.create_index([("clinicId", ASCENDING), ("userId", ASCENDING), ("read", ASCENDING)])
    await database.clinics.create_index([("slug", ASCENDING)], unique=True)
    await database.clerk_webhook_events.create_index([("eventId", ASCENDING)], unique=True)
    logger.info("Database indexes ensured successfully.")


async def ensure_default_clinic(database: AsyncDatabase) -> dict:
    """Create the configured default clinic once; never overwrite clinic settings."""
    from datetime import datetime, timezone

    clinic_id = settings.DEFAULT_CLINIC_ID.strip()
    now = datetime.now(timezone.utc)
    clinic = await database.clinics.find_one({"_id": clinic_id})
    if clinic:
        return clinic
    clinic = await database.clinics.find_one({"isDefault": True}) or await database.clinics.find_one({"slug": "default"})
    if clinic:
        await database.clinics.update_one(
            {"_id": clinic["_id"]},
            {"$set": {"isDefault": True, "isActive": clinic.get("isActive", True)}},
        )
        return await database.clinics.find_one({"_id": clinic["_id"]})
    await database.clinics.update_one(
        {"_id": clinic_id},
        {"$setOnInsert": {
            "name": settings.DEFAULT_CLINIC_NAME,
            "slug": "default",
            "isDefault": True,
            "isActive": True,
            "createdAt": now,
            "updatedAt": now,
        }},
        upsert=True,
    )
    clinic = await database.clinics.find_one({"_id": clinic_id})
    if not clinic:
        raise RuntimeError("Default clinic initialization failed")
    return clinic


async def get_database() -> AsyncDatabase:
    """FastAPI dependency to retrieve the active AsyncDatabase instance."""
    database = await ensure_mongo_connection()
    if database is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service is unavailable")
    return database


def get_database_if_available() -> Optional[AsyncDatabase]:
    """Provides auth with a nullable DB so missing credentials remain a 401."""
    return db if database_ready else None
