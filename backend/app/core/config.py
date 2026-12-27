from typing import List, Union, Optional, Literal
from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from urllib.parse import urlsplit
import os
import json

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def _vercel_deployment_origin() -> Optional[str]:
    """Resolve Vercel's canonical production or current preview origin."""
    vercel_environment = os.getenv("VERCEL_ENV", "").strip().lower()
    host = None
    if vercel_environment == "production":
        host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
    elif vercel_environment == "preview":
        host = os.getenv("VERCEL_URL")
    if host:
        normalized_host = host.removeprefix("https://").removeprefix("http://").rstrip("/")
        return f"https://{normalized_host}"
    return None


def _default_cors_origins() -> List[str]:
    """Use the Vercel deployment origin when no explicit CORS origin is set."""
    deployment_origin = _vercel_deployment_origin()
    if deployment_origin:
        return [deployment_origin]
    return ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]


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
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT", "VERCEL_ENV")
    )
    LOG_LEVEL: str = "INFO"

    # Security & CORS
    CORS_ORIGINS: Union[List[str], str] = Field(default_factory=_default_cors_origins)

    # Clerk Authentication
    CLERK_JWKS_URL: str = Field(
        default="https://still-redbird-3527.clerk.accounts.dev/.well-known/jwks.json",
        description="Clerk JWKS endpoint URL for RS256 token verification"
    )
    CLERK_ISSUER: str = Field(
        default="https://still-redbird-3527.clerk.accounts.dev",
        description="Clerk expected token issuer (iss claim)"
    )
    CLERK_AUTHORIZED_PARTIES: Optional[Union[List[str], str]] = Field(
        default=None,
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
    XRAY_STORAGE_BACKEND: Optional[Literal["local", "mongodb"]] = None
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
        vercel_environment = os.getenv("VERCEL_ENV", "").strip().lower()
        deployment_origin = _vercel_deployment_origin()
        is_vercel_deployment = vercel_environment in {"production", "preview"} and bool(deployment_origin)
        if is_vercel_deployment:
            # Vercel's runtime environment is authoritative. This prevents a
            # stale APP_ENV or localhost-only auth variable from rejecting
            # otherwise valid Clerk tokens on the deployed frontend.
            self.ENVIRONMENT = vercel_environment
            self.CORS_ORIGINS = [deployment_origin]
            self.CLERK_AUTHORIZED_PARTIES = [deployment_origin]
            self.XRAY_STORAGE_BACKEND = "mongodb"

        is_production = str(self.ENVIRONMENT).strip().lower() == "production"
        is_secure_deployment = is_production or (is_vercel_deployment and vercel_environment == "preview")
        origins = self.CORS_ORIGINS if isinstance(self.CORS_ORIGINS, list) else [self.CORS_ORIGINS]
        if not is_secure_deployment:
            if not self.CLERK_AUTHORIZED_PARTIES:
                self.CLERK_AUTHORIZED_PARTIES = list(origins)
            if not self.XRAY_STORAGE_BACKEND:
                is_vercel = os.getenv("VERCEL_ENV", "").strip().lower() in {"production", "preview"}
                self.XRAY_STORAGE_BACKEND = "mongodb" if is_vercel else "local"
            return self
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
        # The frontend and API share one Vercel origin. Trust exactly that
        # origin for Clerk's azp claim, replacing stale localhost settings.
        self.CLERK_AUTHORIZED_PARTIES = [origin]

        # Vercel function filesystems are ephemeral. Persist X-Ray bytes in
        # MongoDB instead of a local function instance.
        if is_production or is_vercel_deployment:
            self.XRAY_STORAGE_BACKEND = "mongodb"
        return self


settings = Settings()
