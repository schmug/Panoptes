import re
from fastapi import HTTPException

def validate_path_component(component: str, component_name: str = "ID") -> str:
    """
    Validate a path component (like session_id or instance_id) to prevent path traversal.

    Allowed characters: alphanumeric, hyphen, underscore, dot.
    Explicitly rejects '.' and '..' to prevent traversal.

    Args:
        component: The string to validate
        component_name: Name of the component for error messages

    Returns:
        The validated component string

    Raises:
        HTTPException: If the component contains invalid characters or traversal patterns.
    """
    if not component:
        raise HTTPException(status_code=400, detail=f"{component_name} cannot be empty")

    # Check for path separators
    if "/" in component or "\\" in component:
        raise HTTPException(status_code=400, detail=f"{component_name} cannot contain path separators")

    # Check for traversal tokens
    if component == "." or component == "..":
        raise HTTPException(status_code=400, detail=f"{component_name} cannot be '.' or '..'")

    # Strict regex validation (alphanumeric, -, _, .)
    # Matches 'a', 'A-Z', '0-9', '_', '-', '.'
    if not re.match(r"^[a-zA-Z0-9_\-\.]+$", component):
        raise HTTPException(status_code=400, detail=f"{component_name} contains invalid characters")

    return component
