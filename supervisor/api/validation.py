"""
Input validation utilities for API endpoints.
"""

import re
from fastapi import HTTPException

# Pattern for safe IDs: alphanumeric, hyphens, underscores.
# Prevents path traversal and other injection attacks.
ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


def validate_id(id_value: str, id_name: str = "ID") -> str:
    """
    Validate that an ID string contains only safe characters.

    Args:
        id_value: The ID string to validate
        id_name: Name of the ID parameter for error messages

    Returns:
        The validated ID string

    Raises:
        HTTPException: If the ID contains invalid characters
    """
    if not id_value:
        raise HTTPException(status_code=400, detail=f"{id_name} cannot be empty")

    if not ID_PATTERN.match(id_value):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {id_name} format. Only alphanumeric characters, underscores, and hyphens are allowed.",
        )

    return id_value
