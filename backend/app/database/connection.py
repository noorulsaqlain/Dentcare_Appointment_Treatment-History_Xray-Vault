from typing import Optional
from pymongo import AsyncMongoClient, ASCENDING
from pymongo.asynchronous.database import AsyncDatabase
from app.core.config import settings
import logging

logger = logging.getLogger("dentcare.database")

client: Optional[AsyncMongoClient] = None
db: Optional[AsyncDatabase] = None


async def connect_to_mongo() -> None:
    """Initializes the native async MongoDB client and ensures essential indexes."""
    global client, db
    logger.info("Connecting to MongoDB at %s...", settings.MONGO_URI)
    client = AsyncMongoClient(settings.MONGO_URI)
    db = client[settings.DB_NAME]
    try:
        # Ping the server to verify connection
        await client.admin.command('ping')
        logger.info("MongoDB connected successfully to database: %s", settings.DB_NAME)
        await ensure_indexes(db)
    except Exception as e:
        logger.error("Failed to connect to MongoDB: %s", e)
        # In development, we don't crash the server if DB is temporarily unreachable
        if settings.ENVIRONMENT == "production":
            raise e


async def close_mongo_connection() -> None:
    """Closes the MongoDB connection pool."""
    global client
    if client:
        logger.info("Closing MongoDB connection...")
        await client.close()
        logger.info("MongoDB connection closed.")


async def ensure_indexes(database: AsyncDatabase) -> None:
    """Creates indexes matching Mongoose schemas to maintain data integrity and performance."""
    try:
        # Users indexes
        await database.users.create_index([("email", ASCENDING)], unique=True)
        await database.users.create_index([("clinicId", ASCENDING)])
        await database.users.create_index([("role", ASCENDING)])

        # Patients indexes
        await database.patients.create_index([("patientId", ASCENDING)], unique=True)
        await database.patients.create_index([("clinicId", ASCENDING)])
        await database.patients.create_index([("phone", ASCENDING)])
        await database.patients.create_index([("name", ASCENDING)])

        # Appointments indexes
        await database.appointments.create_index([("dentistId", ASCENDING), ("date", ASCENDING), ("status", ASCENDING)])
        await database.appointments.create_index([("clinicId", ASCENDING)])
        await database.appointments.create_index([("patientId", ASCENDING)])

        # Treatments indexes
        await database.treatments.create_index([("patientId", ASCENDING)])
        await database.treatments.create_index([("clinicId", ASCENDING)])

        # Audit Logs indexes
        await database.audit_logs.create_index([("timestamp", ASCENDING)])
        await database.audit_logs.create_index([("clinicId", ASCENDING)])

        logger.info("Database indexes ensured successfully.")
    except Exception as e:
        logger.warning("Index creation notice: %s", e)


def get_database() -> AsyncDatabase:
    """FastAPI dependency to retrieve the active AsyncDatabase instance."""
    if db is None:
        raise RuntimeError("Database connection has not been initialized.")
    return db
