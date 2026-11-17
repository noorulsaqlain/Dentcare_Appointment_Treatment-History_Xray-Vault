from typing import List, Union, Optional, Literal
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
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

    # AI Integrations
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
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


settings = Settings()
