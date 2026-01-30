import re
from fastapi import HTTPException

# Allow alphanumeric, hyphens, and underscores
IDENTIFIER_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")

def validate_identifier(identifier: str, name: str = "Identifier") -> str:
    """
    Validate that an identifier contains only safe characters.

    Prevents path traversal and other injection attacks by allowing only
    alphanumeric characters, hyphens, and underscores.

    Args:
        identifier: The identifier string to validate
        name: The name of the field for error messages

    Returns:
        The validated identifier string

    Raises:
        HTTPException: If the identifier contains invalid characters
    """
    if not identifier:
        raise HTTPException(status_code=400, detail=f"{name} cannot be empty")

    if not IDENTIFIER_PATTERN.match(identifier):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {name.lower()}: must contain only alphanumeric characters, underscores, and hyphens"
        )

    return identifier
