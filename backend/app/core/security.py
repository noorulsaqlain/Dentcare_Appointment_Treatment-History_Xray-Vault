import hmac
from typing import Optional


def constant_time_compare(val1: str, val2: str) -> bool:
    """Safely compares two strings in constant time to prevent timing attacks."""
    if not isinstance(val1, str) or not isinstance(val2, str):
        return False
    return hmac.compare_digest(val1.encode("utf-8"), val2.encode("utf-8"))


def sanitize_for_log(data: Optional[str], visible_chars: int = 4) -> str:
    """Masks sensitive strings (e.g. credentials, tokens) for secure logging."""
    if not data or not isinstance(data, str):
        return "[EMPTY]"
    if len(data) <= visible_chars * 2:
        return "***"
    return f"{data[:visible_chars]}...{data[-visible_chars:]}"
