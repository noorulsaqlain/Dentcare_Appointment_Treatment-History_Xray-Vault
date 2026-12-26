"""Safe, shared MongoDB failure classification for API and operator diagnostics."""

import re
from typing import Literal
from urllib.parse import urlsplit

MongoFailureCategory = Literal[
    "authentication_failed",
    "network_timeout",
    "dns_error",
    "tls_error",
    "configuration_error",
    "unknown",
]


def classify_mongo_failure(exc: Exception) -> MongoFailureCategory:
    """Return a stable category without returning driver text or credentials."""
    error_type = type(exc).__name__.lower()
    message = str(exc).lower()
    code = getattr(exc, "code", None)

    if code == 18 or "authentication failed" in message or "bad auth" in message:
        return "authentication_failed"
    if any(marker in message for marker in ("tls", "ssl", "certificate verify", "handshake")):
        return "tls_error"
    if any(marker in message for marker in ("dns", "srv record", "resolution lifetime", "getaddrinfo", "name resolution")):
        return "dns_error"
    if "configurationerror" in error_type:
        return "configuration_error"
    if any(marker in message for marker in ("invalid uri", "invalid scheme", "must begin with", "invalid mongodb uri")):
        return "configuration_error"
    if any(marker in error_type for marker in ("timeout", "serverselection")):
        return "network_timeout"
    if any(marker in message for marker in ("timed out", "timeout", "server selection", "connection refused")):
        return "network_timeout"
    return "unknown"


def safe_mongo_failure_summary(category: MongoFailureCategory, error_code: int | None = None) -> str:
    """Human-readable operator message that cannot contain URI or token data."""
    if error_code == 11000:
        return "MongoDB rejected a unique index because existing records conflict."
    return {
        "authentication_failed": "MongoDB rejected the configured database credentials.",
        "network_timeout": "MongoDB server selection or network connection timed out.",
        "dns_error": (
            "MongoDB Atlas endpoint DNS resolution failed. Verify the configured cluster hostname and that the cluster is active; "
            "make sure the system DNS resolver can resolve Atlas SRV/TXT records and replica-set node hostnames."
        ),
        "tls_error": "TLS negotiation with MongoDB failed.",
        "configuration_error": "MongoDB URI or client configuration is invalid.",
        "unknown": "MongoDB driver reported an unclassified connection or command failure.",
    }[category]


def inspect_mongo_uri(uri: str) -> dict:
    """Return only non-secret URI metadata and safe format checks."""
    stripped = uri.strip()
    try:
        parsed = urlsplit(stripped)
        scheme = parsed.scheme or "unreadable"
        host = parsed.hostname or "unreadable"
    except ValueError:
        scheme, host = "unreadable", "unreadable"

    authority = stripped.split("://", 1)[-1].split("/", 1)[0]
    user_info = authority.rsplit("@", 1)[0] if "@" in authority else ""
    _, separator, password = user_info.partition(":")
    return {
        "scheme": scheme,
        "host": host,
        "placeholder": bool(re.search(
            r"<\s*(?:db_password|password|username|cluster-host)\s*>|your_(?:username|password)",
            uri,
            re.I,
        )),
        "surrounding_whitespace": uri != stripped,
        "surrounding_quotes": len(stripped) >= 2 and stripped[0] in "'\"" and stripped[-1] == stripped[0],
        "unencoded_password_characters": bool(separator and (
            re.search(r"[$:/?#\[\]@\s]", password)
            or re.search(r"%(?![0-9a-fA-F]{2})", password)
        )),
    }
