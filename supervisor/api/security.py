"""
Security utilities for the API.
"""

from fastapi import HTTPException


def validate_path_component(value: str, name: str = "ID") -> str:
    """
    Validate that a path component is safe (no slashes or dot-dot).

    Args:
        value: The string to validate.
        name: Name of the component for error message.

    Returns:
        The validated string.

    Raises:
        HTTPException: If the value contains invalid characters.
    """
    if not value or value == "." or ".." in value or "/" in value or "\\" in value:
        raise HTTPException(status_code=400, detail=f"Invalid {name}")
    return value
