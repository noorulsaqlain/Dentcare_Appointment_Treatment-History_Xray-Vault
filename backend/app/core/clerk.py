import logging
from typing import Any, Dict, Optional

import httpx
import jwt
from fastapi import HTTPException, status
from jwt import PyJWKClient, PyJWTError
from jwt.exceptions import (
    ExpiredSignatureError,
    ImmatureSignatureError,
    InvalidIssuerError,
    PyJWKClientConnectionError,
    PyJWKSetError,
)

from app.core.config import settings

logger = logging.getLogger("dentcare.clerk")
_jwk_client: Optional[PyJWKClient] = None


def get_jwk_client() -> PyJWKClient:
    """Return a cached Clerk JWKS client with key rotation support."""
    global _jwk_client
    if _jwk_client is None:
        _jwk_client = PyJWKClient(
            uri=settings.CLERK_JWKS_URL,
            cache_keys=True,
            max_cached_keys=16,
            cache_jwk_set=True,
            lifespan=3600,
        )
    return _jwk_client


def verify_clerk_token(token: str, request_id: Optional[str] = None) -> Dict[str, Any]:
    """Verify Clerk's RS256 session token without logging the token or claims."""
    if not token or not isinstance(token, str):
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    try:
        signing_key = get_jwk_client().get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=settings.CLERK_ISSUER,
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_nbf": True,
                "verify_iss": True,
                "require": ["exp", "iat", "sub", "iss"],
            },
            leeway=60,
        )
        allowed_parties = settings.CLERK_AUTHORIZED_PARTIES
        if isinstance(allowed_parties, str):
            allowed_parties = [item.strip() for item in allowed_parties.split(",") if item.strip()]
        azp = payload.get("azp")
        if azp and azp not in allowed_parties:
            logger.warning("clerk_verification_failed request_id=%s step=authorized_party", request_id or "unknown")
            raise HTTPException(status_code=401, detail="Your session could not be verified. Please sign in again.")
        if not isinstance(payload.get("sub"), str) or not payload["sub"]:
            logger.warning("clerk_verification_failed request_id=%s step=subject", request_id or "unknown")
            raise HTTPException(status_code=401, detail="Your session could not be verified. Please sign in again.")
        return payload
    except ExpiredSignatureError as exc:
        logger.warning("clerk_verification_failed request_id=%s step=expiration exception_type=%s", request_id or "unknown", type(exc).__name__)
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.") from exc
    except ImmatureSignatureError as exc:
        logger.warning("clerk_verification_failed request_id=%s step=not_before exception_type=%s", request_id or "unknown", type(exc).__name__)
        raise HTTPException(status_code=401, detail="Your session could not be verified. Please sign in again.") from exc
    except InvalidIssuerError as exc:
        logger.warning("clerk_verification_failed request_id=%s step=issuer exception_type=%s", request_id or "unknown", type(exc).__name__)
        raise HTTPException(status_code=401, detail="Your session could not be verified. Please sign in again.") from exc
    except (PyJWKClientConnectionError, PyJWKSetError) as exc:
        logger.error("clerk_verification_failed request_id=%s step=jwks_fetch exception_type=%s", request_id or "unknown", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Sign-in verification is temporarily unavailable. Please retry.") from exc
    except PyJWTError as exc:
        logger.warning("clerk_verification_failed request_id=%s step=token_validation exception_type=%s", request_id or "unknown", type(exc).__name__)
        raise HTTPException(status_code=401, detail="Your session could not be verified. Please sign in again.") from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("clerk_verification_failed request_id=%s step=unexpected exception_type=%s", request_id or "unknown", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Sign-in verification could not be completed. Please retry.") from exc


async def fetch_clerk_user_profile(clerk_id: str) -> Optional[Dict[str, Any]]:
    """Fetch app-safe identity fields and email verification state from Clerk."""
    if not settings.CLERK_SECRET_KEY:
        logger.warning("clerk_profile_fetch_unavailable step=configuration reason=missing_secret")
        return None
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"https://api.clerk.com/v1/users/{clerk_id}",
                headers={"Authorization": f"Bearer {settings.CLERK_SECRET_KEY}"},
            )
        if response.status_code != 200:
            logger.warning("clerk_profile_fetch_failed step=backend_api status=%s", response.status_code)
            return None
        data = response.json()
        addresses = data.get("email_addresses", [])
        primary_id = data.get("primary_email_address_id")
        primary = next((item for item in addresses if item.get("id") == primary_id), None)
        if primary is None and addresses:
            primary = addresses[0]
        email = primary.get("email_address") if primary else None
        verification = (primary or {}).get("verification") or {}
        first_name = data.get("first_name") or ""
        last_name = data.get("last_name") or ""
        full_name = f"{first_name} {last_name}".strip() or (email.split("@", 1)[0] if email else "DentCare Patient")
        return {
            "clerkId": clerk_id,
            "email": email.lower() if email else None,
            "emailVerified": verification.get("status") == "verified",
            "firstName": first_name,
            "lastName": last_name,
            "name": full_name,
            "avatar": data.get("image_url") or "default-avatar.png",
        }
    except (httpx.HTTPError, ValueError) as exc:
        logger.error("clerk_profile_fetch_failed step=backend_api exception_type=%s", type(exc).__name__)
        return None


async def clerk_user_exists(clerk_id: str) -> bool:
    """Check whether a previously linked Clerk identity still exists.

    A 404 is the only response treated as a deleted identity. Network and
    authorization failures are surfaced as unavailable so callers never
    replace an identity based on an inconclusive lookup.
    """
    if not settings.CLERK_SECRET_KEY:
        raise HTTPException(status_code=503, detail="Clerk account recovery is not configured.")
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"https://api.clerk.com/v1/users/{clerk_id}",
                headers={"Authorization": f"Bearer {settings.CLERK_SECRET_KEY}"},
            )
    except httpx.HTTPError as exc:
        logger.error("clerk_identity_lookup_failed step=account_recovery exception_type=%s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Clerk account recovery is temporarily unavailable.") from None
    if response.status_code == 404:
        return False
    if response.status_code == 200:
        return True
    logger.error("clerk_identity_lookup_failed step=account_recovery status=%s", response.status_code)
    raise HTTPException(status_code=503, detail="Clerk account recovery is temporarily unavailable.")


async def update_clerk_public_metadata(clerk_id: str, metadata: Dict[str, Any]) -> None:
    """Patch specified public metadata fields through Clerk's dedicated endpoint."""
    if not settings.CLERK_SECRET_KEY:
        raise HTTPException(status_code=503, detail="Clerk account synchronization is not configured.")
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.patch(
                f"https://api.clerk.com/v1/users/{clerk_id}/metadata",
                headers={"Authorization": f"Bearer {settings.CLERK_SECRET_KEY}", "Content-Type": "application/json"},
                json={"public_metadata": metadata},
            )
        if response.status_code >= 400:
            logger.error("clerk_metadata_sync_failed step=patch status=%s", response.status_code)
            raise HTTPException(status_code=503, detail="Clerk account synchronization is temporarily unavailable.")
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        logger.error("clerk_metadata_sync_failed step=network exception_type=%s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Clerk account synchronization is temporarily unavailable.") from exc


async def fetch_clerk_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Find one Clerk user for the explicit first-administrator bootstrap."""
    if not settings.CLERK_SECRET_KEY:
        raise RuntimeError("CLERK_SECRET_KEY is required to bootstrap the first admin")
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                "https://api.clerk.com/v1/users",
                params=[("email_address[]", email.strip().lower())],
                headers={"Authorization": f"Bearer {settings.CLERK_SECRET_KEY}"},
            )
        if response.status_code >= 400:
            logger.error("clerk_user_lookup_failed step=admin_bootstrap status=%s", response.status_code)
            raise RuntimeError("Clerk user lookup failed; verify the Clerk configuration and retry")
        users = response.json()
        if not isinstance(users, list):
            raise RuntimeError("Clerk returned an unexpected user-list response")
        matches = [
            item for item in users
            if any(str(address.get("email_address", "")).lower() == email.strip().lower() for address in item.get("email_addresses", []))
        ]
        if len(matches) > 1:
            raise RuntimeError("More than one Clerk account uses that email; resolve it in Clerk first")
        return matches[0] if matches else None
    except httpx.HTTPError as exc:
        logger.error("clerk_user_lookup_failed step=admin_bootstrap exception_type=%s", type(exc).__name__)
        raise RuntimeError("Clerk user lookup is temporarily unavailable") from exc
