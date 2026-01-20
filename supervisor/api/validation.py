import re
from fastapi import HTTPException

# Regex for valid IDs: alphanumeric, underscores, hyphens
ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


def validate_id(id_str: str, param_name: str = "id") -> str:
    """
    Validate that an ID string contains only allowed characters.

    Prevents path traversal and injection attacks by enforcing strict
    allowlist validation (alphanumeric, underscores, hyphens).

    Args:
        id_str: The ID string to validate
        param_name: Name of the parameter for error messages

    Returns:
        The validated ID string (unchanged)

    Raises:
        HTTPException(400): If the ID contains invalid characters
    """
    if not id_str:
        raise HTTPException(status_code=400, detail=f"{param_name} cannot be empty")

    if not ID_PATTERN.match(id_str):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {param_name} format. Only alphanumeric characters, underscores, and hyphens are allowed."
        )

    return id_str
