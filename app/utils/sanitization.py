"""
Input sanitization utilities for defense-in-depth security.
Protects against XSS and NoSQL injection attacks.
"""

import re
from typing import Optional

from fastapi import HTTPException, status


# ── HTML/XSS Sanitization ────────────────────────────────────

# Pattern to match HTML tags
_HTML_TAG_PATTERN = re.compile(r"<[^>]+>")

# Pattern to match common XSS vectors
_XSS_PATTERNS = [
    re.compile(r"javascript:", re.IGNORECASE),
    re.compile(r"on\w+\s*=", re.IGNORECASE),  # onclick=, onerror=, etc.
    re.compile(r"<\s*script", re.IGNORECASE),
]


def sanitize_string(value: str) -> str:
    """
    Sanitize a string input:
    1. Strip leading/trailing whitespace
    2. Remove HTML tags
    3. Check for XSS patterns
    4. Check for NoSQL injection operators
    """
    if not value:
        return value

    # Strip whitespace
    value = value.strip()

    # Remove HTML tags
    value = _HTML_TAG_PATTERN.sub("", value)

    # Check for XSS patterns
    for pattern in _XSS_PATTERNS:
        if pattern.search(value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Input contains potentially unsafe content",
            )

    # Check for NoSQL injection
    check_nosql_injection(value)

    return value


# ── NoSQL Injection Protection ───────────────────────────────

# MongoDB operators that could be used for injection
_NOSQL_OPERATORS = [
    "$gt", "$gte", "$lt", "$lte", "$ne", "$in", "$nin",
    "$or", "$and", "$not", "$nor", "$exists", "$regex",
    "$where", "$expr", "$lookup",
]


def check_nosql_injection(value: str) -> None:
    """
    Check if a string contains MongoDB operators that could indicate
    a NoSQL injection attempt.

    Raises:
        HTTPException: If injection pattern is detected.
    """
    if not isinstance(value, str):
        return

    lowered = value.lower()
    for operator in _NOSQL_OPERATORS:
        if operator in lowered:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Input contains invalid characters",
            )


def sanitize_dict(data: dict) -> dict:
    """Sanitize all string values in a dictionary recursively."""
    sanitized = {}
    for key, value in data.items():
        if isinstance(value, str):
            sanitized[key] = sanitize_string(value)
        elif isinstance(value, dict):
            sanitized[key] = sanitize_dict(value)
        else:
            sanitized[key] = value
    return sanitized
