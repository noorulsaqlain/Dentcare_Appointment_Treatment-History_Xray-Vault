"""Safely diagnose MongoDB Atlas configuration and connectivity.

Run from the backend directory with `uv run python scripts/check_mongo.py`.
The script never prints a MongoDB URI, username, password, or raw driver message.
"""

import asyncio
import importlib.metadata
import os
import sys
import socket
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values
from pymongo import AsyncMongoClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

ENV_FILE = BACKEND_DIR / ".env"
PROCESS_ENV_AT_START = dict(os.environ)
env_file_values = dotenv_values(ENV_FILE) if ENV_FILE.is_file() else {}

from app.database.diagnostics import classify_mongo_failure, inspect_mongo_uri, safe_mongo_failure_summary  # noqa: E402


def _version(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return "not installed"


def _setting_source(name: str) -> str:
    if PROCESS_ENV_AT_START.get(name):
        return "process environment"
    if env_file_values.get(name):
        return "backend/.env"
    return "not set"


def _frontend_api_target() -> tuple[str, str]:
    frontend_dir = BACKEND_DIR.parent / "frontend"
    for name in ("VITE_API_URL", "VITE_API_BASE_URL"):
        value = PROCESS_ENV_AT_START.get(name)
        if value:
            return value, f"process environment ({name})"
    for filename in (".env.development.local", ".env.local", ".env.development", ".env"):
        values = dotenv_values(frontend_dir / filename) if (frontend_dir / filename).is_file() else {}
        for name in ("VITE_API_URL", "VITE_API_BASE_URL"):
            if values.get(name):
                return values[name], f"frontend/{filename} ({name})"
    return "http://localhost:8000/api", "frontend service default"


def _port_is_listening(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


async def _run_check() -> int:
    if all(_setting_source(name) == "not set" for name in ("MONGODB_URI", "MONGO_URI")):
        print(f"Backend env file: {ENV_FILE} ({'found' if ENV_FILE.is_file() else 'missing'})")
        print("MONGODB_URI/MONGO_URI: not set")
        print(f"DATABASE_NAME: {_setting_source('DATABASE_NAME')}")
        print(f"DB_NAME: {_setting_source('DB_NAME')}")
        print(f"pymongo: {_version('pymongo')}")
        print(f"dnspython: {_version('dnspython')}")
        print(f"pydantic-settings: {_version('pydantic-settings')}")
        print(f"python-dotenv: {_version('python-dotenv')}")
        print("Ping: FAIL")
        print("Category: configuration_error")
        print("Detail: MONGODB_URI or MONGO_URI is not configured.")
        return 1

    from app.core.config import settings

    uri = settings.MONGO_URI
    uri_info = inspect_mongo_uri(uri)
    print(f"Backend env file: {ENV_FILE} ({'found' if ENV_FILE.is_file() else 'missing'})")
    print(f"MONGODB_URI: {_setting_source('MONGODB_URI')}")
    print(f"MONGO_URI: {_setting_source('MONGO_URI')}")
    print(f"URI scheme: {uri_info['scheme']}")
    print(f"URI host: {uri_info['host']}")
    print(f"URI contains a known placeholder: {'yes' if uri_info['placeholder'] else 'no'}")
    print(f"URI has surrounding whitespace: {'yes' if uri_info['surrounding_whitespace'] else 'no'}")
    print(f"URI has surrounding quotes: {'yes' if uri_info['surrounding_quotes'] else 'no'}")
    print(f"Password has unencoded reserved characters: {'yes' if uri_info['unencoded_password_characters'] else 'no'}")
    print(f"DATABASE_NAME: {_setting_source('DATABASE_NAME')}")
    print(f"DB_NAME: {_setting_source('DB_NAME')}")
    print(f"Effective Mongo database name: {settings.DB_NAME}")
    print(f"pymongo: {_version('pymongo')}")
    print(f"dnspython: {_version('dnspython')}")
    print(f"pydantic-settings: {_version('pydantic-settings')}")
    print(f"python-dotenv: {_version('python-dotenv')}")
    api_target, api_target_source = _frontend_api_target()
    parsed_api_target = urlsplit(api_target)
    safe_api_target = f"{parsed_api_target.scheme}://{parsed_api_target.hostname or 'unreadable'}"
    if parsed_api_target.port:
        safe_api_target += f":{parsed_api_target.port}"
    safe_api_target += parsed_api_target.path
    print(f"Frontend API target: {safe_api_target} ({api_target_source})")
    print(f"Backend CORS origins: {', '.join(settings.CORS_ORIGINS)}")
    print(f"Local backend port 8000 listening: {'yes' if _port_is_listening(8000) else 'no'}")
    print(f"Local frontend port 5173 listening: {'yes' if _port_is_listening(5173) else 'no'}")

    if (
        uri_info["placeholder"]
        or uri_info["surrounding_whitespace"]
        or uri_info["surrounding_quotes"]
        or uri_info["unencoded_password_characters"]
        or uri_info["scheme"] not in {"mongodb", "mongodb+srv"}
        or uri_info["host"] == "unreadable"
    ):
        print("Ping: FAIL")
        print("Category: configuration_error")
        print("Detail: MongoDB URI failed a safe format check; URI contents were not printed.")
        return 1

    client = None
    try:
        client = AsyncMongoClient(
            uri,
            serverSelectionTimeoutMS=8000,
            connectTimeoutMS=8000,
            appName="DentCare MongoDB diagnostic",
            retryWrites=True,
        )
        await client.admin.command("ping")
        names = sorted(await client[settings.DB_NAME].list_collection_names())
        print("Ping: PASS")
        print("Category: connected")
        print(f"Collections: {', '.join(names) if names else '(none yet)'}")
        return 0
    except Exception as exc:
        category = classify_mongo_failure(exc)
        print("Ping: FAIL")
        print(f"Category: {category}")
        print(f"Exception type: {type(exc).__name__}")
        print(f"Detail: {safe_mongo_failure_summary(category)}")
        return 1
    finally:
        if client is not None:
            await client.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_run_check()))
