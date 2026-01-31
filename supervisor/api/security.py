"""
Security utilities for the API.
"""

import re
from fastapi import HTTPException

# Regex for valid identifiers: alphanumeric, underscore, hyphen
# This prevents path traversal and other injection attacks via IDs
IDENTIFIER_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


def validate_identifier(identifier: str) -> str:
    """
    Validate that an identifier string is safe.

    Allows only alphanumeric characters, underscores, and hyphens.
    This prevents path traversal (../) and other injection attacks
    when identifiers are used in file paths or commands.

    Args:
        identifier: The identifier string to validate

    Returns:
        The validated identifier (same as input)

    Raises:
        HTTPException: If the identifier format is invalid
    """
    if not identifier:
        raise HTTPException(status_code=400, detail="Identifier cannot be empty")

    if not IDENTIFIER_PATTERN.match(identifier):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid identifier format: '{identifier}'. Only alphanumeric, underscore, and hyphen characters are allowed."
        )

    return identifier
