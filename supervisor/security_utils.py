
import os
from pathlib import Path
from fastapi import HTTPException

def validate_path_component(component: str, name: str = "path component") -> str:
    """
    Validate a path component to prevent path traversal.

    Args:
        component: The path component to validate (e.g., session_id, instance_id)
        name: Name of the component for error messages

    Returns:
        The validated component string

    Raises:
        HTTPException: If the component contains invalid characters or traversal patterns
    """
    if not component:
        raise HTTPException(status_code=400, detail=f"{name} cannot be empty")

    # Prevent path traversal and special characters
    # Reject:
    # - .. (parent directory)
    # - / (directory separator)
    # - \ (windows directory separator)
    # - \0 (null byte)
    if ".." in component or "/" in component or "\\" in component or "\0" in component:
        raise HTTPException(status_code=400, detail=f"Invalid characters in {name}")

    # Also reject . strictly if it's the whole string, though .foo is valid for filenames
    if component == ".":
        raise HTTPException(status_code=400, detail=f"Invalid characters in {name}")

    return component
