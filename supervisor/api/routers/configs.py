"""
Config file management endpoints.

Provides REST API for listing, reading, creating, updating, and deleting
configuration files used for supervisor sessions.

Security: Paths are validated to prevent directory traversal attacks.
All config operations are restricted to the ./configs directory.
"""

import os
from pathlib import Path
from typing import Dict, Any

import yaml  # type: ignore[import-untyped]
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/configs", tags=["Configs"])


class ConfigFile(BaseModel):
    """Configuration file model."""

    path: str
    content: Dict[str, Any]


def _validate_config_path(path: str) -> Path:
    """
    Validate that a config path is within the configs directory.

    Prevents path traversal attacks by ensuring the resolved path
    stays within the allowed configs directory.

    Args:
        path: The user-provided config path

    Returns:
        Resolved Path object within configs directory

    Raises:
        HTTPException: If path is invalid or outside configs directory
    """
    configs_dir = Path("./configs").resolve()

    # Handle both relative paths and full paths starting with configs/
    if path.startswith("configs/") or path.startswith("configs\\"):
        target = Path(path).resolve()
    else:
        target = (configs_dir / path).resolve()

    # Ensure the resolved path is within configs directory
    if not str(target).startswith(str(configs_dir) + os.sep) and target != configs_dir:
        raise HTTPException(status_code=400, detail="Invalid config path")

    return target


@router.get("")
async def list_configs():
    """List all available config files."""
    configs = []
    configs_dir = Path("./configs")
    for root, dirs, files in os.walk(configs_dir):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                rel_path = os.path.relpath(os.path.join(root, file), ".")
                configs.append(rel_path)
    return configs


@router.get("/{path:path}")
async def get_config(path: str):
    """Get a specific config file."""
    target_path = _validate_config_path(path)

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")
    try:
        with open(target_path, "r") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {e}")


@router.post("")
async def create_config(config: ConfigFile):
    """Create a new config file."""
    valid_extensions = [".yaml", ".yml"]
    if not any(config.path.endswith(ext) for ext in valid_extensions):
        config.path += ".yaml"

    # Validate path is within configs directory
    target_path = _validate_config_path(config.path)

    if target_path.exists():
        raise HTTPException(status_code=400, detail="Config already exists")

    # Create parent directories
    target_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(target_path, "w") as f:
            yaml.dump(config.content, f, default_flow_style=False)
        return {"status": "created", "path": str(target_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{path:path}")
async def update_config(path: str, config: ConfigFile):
    """Update an existing config file."""
    target_path = _validate_config_path(path)

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")

    try:
        with open(target_path, "w") as f:
            yaml.dump(config.content, f, default_flow_style=False)
        return {"status": "updated", "path": str(target_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{path:path}")
async def delete_config(path: str):
    """Delete a config file."""
    target_path = _validate_config_path(path)

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")

    try:
        os.remove(target_path)
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
