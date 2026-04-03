"""
Custom validators for business-specific validation rules.
"""

import re


def validate_password_strength(password: str) -> list[str]:
    """
    Validate password strength and return list of issues.
    Returns empty list if password meets all requirements.
    """
    issues = []
    if len(password) < 8:
        issues.append("Password must be at least 8 characters long")
    if not re.search(r"[A-Z]", password):
        issues.append("Password must contain at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        issues.append("Password must contain at least one lowercase letter")
    if not re.search(r"\d", password):
        issues.append("Password must contain at least one digit")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\\/~`]", password):
        issues.append("Password must contain at least one special character")
    return issues


def validate_amount(amount: float) -> float:
    """
    Validate and normalize a monetary amount.
    - Must be positive
    - Rounded to 2 decimal places
    """
    if amount <= 0:
        raise ValueError("Amount must be greater than zero")
    return round(amount, 2)
