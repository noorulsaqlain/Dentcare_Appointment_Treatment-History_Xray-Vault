from typing import List, Union, Optional, Literal
from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from urllib.parse import urlsplit
import json

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Server Configuration
    PROJECT_NAME: str = "DentCare API"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api"
    PORT: int = 8000
    HOST: str = "127.0.0.1"
    ENVIRONMENT: str = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT")
    )
    LOG_LEVEL: str = "INFO"

    # Security & CORS
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]

    # Clerk Authentication
    CLERK_JWKS_URL: str = Field(
        default="https://still-redbird-3527.clerk.accounts.dev/.well-known/jwks.json",
        description="Clerk JWKS endpoint URL for RS256 token verification"
    )
    CLERK_ISSUER: str = Field(
        default="https://still-redbird-3527.clerk.accounts.dev",
        description="Clerk expected token issuer (iss claim)"
    )
    CLERK_AUTHORIZED_PARTIES: Union[List[str], str] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
        description="Allowed frontend origin parties (azp claim)"
    )
    CLERK_SECRET_KEY: Optional[str] = Field(
        default=None,
        description="Clerk Backend API secret key for server-side user lookup"
    )
    CLERK_WEBHOOK_SECRET: Optional[str] = Field(
        default=None,
        description="Svix signing secret for Clerk webhooks"
    )

    # Environment-managed staff accounts. Passwords are hashed before they reach MongoDB.
    STAFF_JWT_SECRET: str = ""
    STAFF_ADMIN_EMAIL: str = ""
    STAFF_ADMIN_NAME: str = ""
    STAFF_ADMIN_PASSWORD: str = ""
    STAFF_RECEPTION_EMAIL: str = ""
    STAFF_RECEPTION_NAME: str = ""
    STAFF_RECEPTION_PASSWORD: str = ""
    STAFF_DOCTOR_EMAIL: str = ""
    STAFF_DOCTOR_NAME: str = ""
    STAFF_DOCTOR_PASSWORD: str = ""
    STAFF_DOCTOR_DEGREE: str = "BDS"
    STAFF_DOCTOR_SPECIALIZATION: str = "FCPS (Orthodontics)"
    STAFF_DOCTOR_EXPERIENCE_YEARS: int = 12
    STAFF_DOCTOR_CONSULTATION_FEE_PKR: int = 3000
    STAFF_DOCTOR_WEEKLY_TIMINGS: str = "Monday-Saturday, 10:00-18:00"
    STAFF_DOCTOR_BIO: str = "Dr. Ayesha Khan provides orthodontic care focused on comfortable, clear treatment plans."
    STAFF_DOCTOR_PHOTO: str = "/images/login-doctor.webp"

    # Database
    MONGO_URI: str = Field(
        default="",
        validation_alias=AliasChoices("MONGODB_URI", "MONGO_URI")
    )
    DB_NAME: str = Field(
        default="dentcare",
        validation_alias=AliasChoices("DATABASE_NAME", "DB_NAME")
    )
    DEFAULT_CLINIC_ID: str = "dentcare-default"
    DEFAULT_CLINIC_NAME: str = "DentCare Clinic"
    CLINIC_TIMEZONE: str = "Asia/Karachi"

    # AI Integrations
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    OPENAI_API_KEY: str = ""

    # Storage Vault
    STORAGE_VAULT_DIR: str = "./storage/vault"
    XRAY_STORAGE_BACKEND: Literal["local", "mongodb"] = "local"
    MAX_UPLOAD_SIZE_BYTES: int = 15728640  # 15 MB

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("CLERK_AUTHORIZED_PARTIES", mode="before")
    @classmethod
    def assemble_clerk_authorized_parties(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                return [party.strip() for party in v.split(",") if party.strip()]
        return v

    @field_validator("STAFF_DOCTOR_EXPERIENCE_YEARS", mode="before")
    @classmethod
    def default_doctor_experience(cls, value):
        return 12 if value is None or str(value).strip() == "" else value

    @field_validator("STAFF_DOCTOR_CONSULTATION_FEE_PKR", mode="before")
    @classmethod
    def default_doctor_fee(cls, value):
        return 3000 if value is None or str(value).strip() == "" else value

    @field_validator("CLINIC_TIMEZONE", mode="before")
    @classmethod
    def default_clinic_timezone(cls, value):
        return str(value or "").strip() or "Asia/Karachi"

    @model_validator(mode="after")
    def require_single_secure_production_origin(self):
        if str(self.ENVIRONMENT).strip().lower() != "production":
            return self

        origins = self.CORS_ORIGINS if isinstance(self.CORS_ORIGINS, list) else [self.CORS_ORIGINS]
        if len(origins) != 1:
            raise ValueError("Production CORS_ORIGINS must contain exactly the frontend origin")

        origin = str(origins[0]).strip()
        parsed = urlsplit(origin)
        try:
            parsed.port  # validate malformed port values
        except ValueError as exc:
            raise ValueError("Production CORS_ORIGINS must be a valid HTTPS origin") from exc
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or "*" in origin
            or origin != f"https://{parsed.netloc}"
        ):
            raise ValueError("Production CORS_ORIGINS must be one exact HTTPS frontend origin without a path")
        return self


settings = Settings()
