import re
from fastapi import HTTPException

# Safe regex for path components
# Allowed: Alphanumeric, underscore, hyphen, dot
# Disallowed: Slashes, spaces, control chars, etc.
# Note: We must explicitly check for ".." separately as dots are allowed.
SAFE_PATH_COMPONENT_REGEX = re.compile(r"^[a-zA-Z0-9_\-\.]+$")

def validate_path_component(component: str, name: str = "path component") -> str:
    """
    Validate that a path component is safe to use in file paths.

    Prevents path traversal and other filesystem attacks by strictly allowlisting characters.

    Args:
        component: The string to validate
        name: Name of the field for error messages

    Returns:
        The validated component string

    Raises:
        HTTPException(400): If validation fails
    """
    if not component:
        raise HTTPException(status_code=400, detail=f"{name} cannot be empty")

    if "\0" in component:
        raise HTTPException(status_code=400, detail=f"{name} contains null byte")

    # Explicitly check for path traversal sequences
    if ".." in component:
        raise HTTPException(status_code=400, detail=f"{name} cannot contain path traversal sequences (..)")

    # Explicitly check for separators (though regex handles this, it's good for clarity)
    if "/" in component or "\\" in component:
        raise HTTPException(status_code=400, detail=f"{name} cannot contain path separators")

    if not SAFE_PATH_COMPONENT_REGEX.match(component):
        raise HTTPException(status_code=400, detail=f"{name} contains invalid characters (allowed: a-z, A-Z, 0-9, -, _, .)")

    return component
