"""Metasploit Framework integration module with async RPC client wrapper.

This module provides async wrappers around pymetasploit3 for integrating
Metasploit Framework functionality into Panoptes. It handles connection
management, exploit operations, and session management.

Environment Variables:
    MSF_RPC_HOST: msfrpcd host (default: 127.0.0.1)
    MSF_RPC_PORT: msfrpcd port (default: 55553)
    MSF_RPC_USERNAME: msfrpcd username (default: msf)
    MSF_RPC_PASSWORD: msfrpcd password (required)
    MSF_RPC_SSL: Enable SSL (default: true)
"""

import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Singleton client instance
_msf_client = None
_client_lock = asyncio.Lock()


@dataclass
class MsfConnectionConfig:
    """Configuration for Metasploit RPC connection."""

    host: str
    port: int
    username: str
    password: str
    ssl: bool


def get_msf_config() -> MsfConnectionConfig:
    """Get Metasploit RPC configuration from environment variables.

    Returns:
        MsfConnectionConfig with connection parameters.

    Raises:
        ValueError: If MSF_RPC_PASSWORD is not set.
    """
    password = os.getenv("MSF_RPC_PASSWORD")
    if not password:
        raise ValueError("MSF_RPC_PASSWORD environment variable is required")

    return MsfConnectionConfig(
        host=os.getenv("MSF_RPC_HOST", "127.0.0.1"),
        port=int(os.getenv("MSF_RPC_PORT", "55553")),
        username=os.getenv("MSF_RPC_USERNAME", "msf"),
        password=password,
        ssl=os.getenv("MSF_RPC_SSL", "true").lower() in ("true", "1", "yes"),
    )


async def get_msf_client(force_reconnect: bool = False) -> Any:
    """Get or create singleton Metasploit RPC client instance.

    This function implements a thread-safe singleton pattern for the
    MsfRpcClient to avoid multiple connections to msfrpcd.

    Args:
        force_reconnect: If True, closes existing connection and creates new one.

    Returns:
        MsfRpcClient instance.

    Raises:
        Exception: If connection fails or msfrpcd is not available.
    """
    global _msf_client

    async with _client_lock:
        if force_reconnect and _msf_client is not None:
            logger.info("Forcing reconnect to msfrpcd")
            _msf_client = None

        if _msf_client is None:
            config = get_msf_config()
            logger.info(
                "Connecting to msfrpcd at %s:%d (SSL: %s)",
                config.host,
                config.port,
                config.ssl,
            )

            try:
                # Import here to allow module to load even if pymetasploit3 not installed
                from pymetasploit3.msfrpc import MsfRpcClient

                # Wrap synchronous connection in asyncio.to_thread
                _msf_client = await asyncio.to_thread(
                    MsfRpcClient,
                    config.password,
                    server=config.host,
                    port=config.port,
                    username=config.username,
                    ssl=config.ssl,
                )
                logger.info("✓ Connected to msfrpcd successfully")
            except ImportError as e:
                logger.error("pymetasploit3 library not installed: %s", e)
                raise
            except Exception as e:
                logger.error("Failed to connect to msfrpcd: %s", e)
                raise

        return _msf_client


async def check_msf_connection() -> Dict[str, Any]:
    """Check Metasploit RPC connection status.

    Returns:
        Dictionary with connection status and metadata:
        {
            "connected": bool,
            "version": str or None,
            "error": str or None
        }
    """
    try:
        client = await get_msf_client()

        # Get core version info
        version_info = await asyncio.to_thread(lambda: client.core.version)

        return {
            "connected": True,
            "version": version_info.get("version"),
            "api": version_info.get("api"),
            "error": None,
        }
    except ValueError as e:
        # Configuration error
        logger.warning("MSF configuration error: %s", e)
        return {"connected": False, "version": None, "error": str(e)}
    except Exception as e:
        # Connection or other error
        logger.warning("MSF connection check failed: %s", e)
        return {"connected": False, "version": None, "error": str(e)}


async def get_exploits() -> List[str]:
    """Get list of available Metasploit exploit modules.

    Returns:
        List of exploit module names (e.g., ["exploit/windows/smb/ms17_010_eternalblue", ...]).
        Returns empty list if connection fails or no exploits available.

    Example:
        >>> exploits = await get_exploits()
        >>> print(f"Found {len(exploits)} exploit modules")
    """
    try:
        client = await get_msf_client()

        # Get exploit modules list - wrap in asyncio.to_thread for async execution
        exploits = await asyncio.to_thread(lambda: client.modules.exploits)

        logger.info("Retrieved %d exploit modules from Metasploit", len(exploits))
        return exploits

    except ValueError as e:
        # Configuration error
        logger.warning("MSF configuration error while listing exploits: %s", e)
        return []
    except Exception as e:
        # Connection or other error
        logger.warning("Failed to retrieve exploit modules: %s", e)
        return []


async def execute_exploit(
    exploit_name: str,
    target: str,
    options: Optional[Dict[str, Any]] = None,
    payload: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute a Metasploit exploit module against a target.

    Args:
        exploit_name: Full exploit module name (e.g., "exploit/windows/smb/ms17_010_eternalblue")
        target: Target host/IP address
        options: Optional exploit options to set (e.g., {"LPORT": 4444, "LHOST": "192.168.1.1"})
        payload: Optional payload to use (e.g., "windows/meterpreter/reverse_tcp")

    Returns:
        Dictionary with execution results:
        {
            "success": bool,
            "job_id": str or None,
            "session_id": str or None,
            "uuid": str or None,
            "error": str or None,
            "exploit": str,
            "target": str,
            "payload": str or None
        }

    Raises:
        ValueError: If required parameters are invalid
    """
    # Validate required parameters
    if not exploit_name or not isinstance(exploit_name, str):
        raise ValueError("exploit_name must be a non-empty string")
    if not target or not isinstance(target, str):
        raise ValueError("target must be a non-empty string")

    exploit_name = exploit_name.strip()
    target = target.strip()

    # Normalize optional parameters
    if options is None:
        options = {}
    if not isinstance(options, dict):
        raise ValueError("options must be a dictionary")

    logger.info(
        "Executing exploit %s against target %s (payload: %s)",
        exploit_name,
        target,
        payload or "default",
    )

    try:
        client = await get_msf_client()

        # Execute exploit in thread pool to avoid blocking
        def _execute() -> Dict[str, Any]:
            """Synchronous exploit execution in thread."""
            try:
                # Get the exploit module
                exploit = client.modules.use("exploit", exploit_name)

                # Set target
                exploit["RHOSTS"] = target

                # Set payload if specified
                if payload:
                    exploit["PAYLOAD"] = payload

                # Set additional options
                for key, value in options.items():
                    exploit[key] = value

                # Execute the exploit
                result = exploit.execute()

                # Parse result
                job_id = result.get("job_id")
                uuid = result.get("uuid")

                # Check for session creation (may not be immediate)
                session_id = None
                sessions = client.sessions.list
                if sessions:
                    # Get the most recent session (highest ID)
                    session_ids = [int(sid) for sid in sessions.keys()]
                    if session_ids:
                        session_id = str(max(session_ids))

                return {
                    "success": True,
                    "job_id": job_id,
                    "session_id": session_id,
                    "uuid": uuid,
                    "error": None,
                    "exploit": exploit_name,
                    "target": target,
                    "payload": payload,
                }

            except Exception as e:
                logger.error("Exploit execution failed: %s", e)
                return {
                    "success": False,
                    "job_id": None,
                    "session_id": None,
                    "uuid": None,
                    "error": str(e),
                    "exploit": exploit_name,
                    "target": target,
                    "payload": payload,
                }

        result = await asyncio.to_thread(_execute)
        return result

    except ValueError as e:
        # Configuration error (re-raise validation errors)
        logger.error("MSF configuration error: %s", e)
        raise
    except Exception as e:
        # Connection or other error
        logger.error("Failed to execute exploit: %s", e)
        return {
            "success": False,
            "job_id": None,
            "session_id": None,
            "uuid": None,
            "error": str(e),
            "exploit": exploit_name,
            "target": target,
            "payload": payload,
        }


async def list_sessions() -> List[Dict[str, Any]]:
    """Get list of active Metasploit sessions.

    Returns:
        List of session dictionaries with basic information:
        [
            {
                "session_id": str,
                "type": str,
                "tunnel_local": str,
                "tunnel_peer": str,
                "via_exploit": str,
                "via_payload": str,
                "desc": str,
                "info": str,
                "workspace": str,
                "target_host": str,
                "username": str,
                "uuid": str,
                "exploit_uuid": str
            },
            ...
        ]
        Returns empty list if connection fails or no sessions available.

    Example:
        >>> sessions = await list_sessions()
        >>> print(f"Found {len(sessions)} active sessions")
    """
    try:
        client = await get_msf_client()

        # Get sessions list - wrap in asyncio.to_thread for async execution
        def _get_sessions() -> List[Dict[str, Any]]:
            """Synchronous session listing in thread."""
            sessions_dict = client.sessions.list
            if not sessions_dict:
                return []

            # Convert sessions dict to list with normalized structure
            sessions = []
            for session_id, session_data in sessions_dict.items():
                sessions.append(
                    {
                        "session_id": str(session_id),
                        "type": session_data.get("type"),
                        "tunnel_local": session_data.get("tunnel_local"),
                        "tunnel_peer": session_data.get("tunnel_peer"),
                        "via_exploit": session_data.get("via_exploit"),
                        "via_payload": session_data.get("via_payload"),
                        "desc": session_data.get("desc"),
                        "info": session_data.get("info"),
                        "workspace": session_data.get("workspace"),
                        "target_host": session_data.get("target_host"),
                        "username": session_data.get("username"),
                        "uuid": session_data.get("uuid"),
                        "exploit_uuid": session_data.get("exploit_uuid"),
                    }
                )
            return sessions

        sessions = await asyncio.to_thread(_get_sessions)
        logger.info("Retrieved %d active sessions from Metasploit", len(sessions))
        return sessions

    except ValueError as e:
        # Configuration error
        logger.warning("MSF configuration error while listing sessions: %s", e)
        return []
    except Exception as e:
        # Connection or other error
        logger.warning("Failed to retrieve sessions: %s", e)
        return []


async def get_session(session_id: str) -> Dict[str, Any]:
    """Get detailed information about a specific Metasploit session.

    Args:
        session_id: The session ID to retrieve (e.g., "1", "2")

    Returns:
        Dictionary with session details:
        {
            "success": bool,
            "session_id": str,
            "session_data": dict or None,
            "error": str or None
        }

    Raises:
        ValueError: If session_id is invalid
    """
    # Validate required parameter
    if not session_id or not isinstance(session_id, str):
        raise ValueError("session_id must be a non-empty string")

    session_id = session_id.strip()

    logger.info("Retrieving details for session %s", session_id)

    try:
        client = await get_msf_client()

        # Get session details in thread pool
        def _get_session_details() -> Dict[str, Any]:
            """Synchronous session retrieval in thread."""
            try:
                sessions_dict = client.sessions.list
                if not sessions_dict:
                    return {
                        "success": False,
                        "session_id": session_id,
                        "session_data": None,
                        "error": "No active sessions available",
                    }

                # Check if session exists
                if session_id not in sessions_dict:
                    return {
                        "success": False,
                        "session_id": session_id,
                        "session_data": None,
                        "error": f"Session {session_id} not found",
                    }

                # Get session data
                session_data = sessions_dict[session_id]
                return {
                    "success": True,
                    "session_id": session_id,
                    "session_data": {
                        "type": session_data.get("type"),
                        "tunnel_local": session_data.get("tunnel_local"),
                        "tunnel_peer": session_data.get("tunnel_peer"),
                        "via_exploit": session_data.get("via_exploit"),
                        "via_payload": session_data.get("via_payload"),
                        "desc": session_data.get("desc"),
                        "info": session_data.get("info"),
                        "workspace": session_data.get("workspace"),
                        "target_host": session_data.get("target_host"),
                        "username": session_data.get("username"),
                        "uuid": session_data.get("uuid"),
                        "exploit_uuid": session_data.get("exploit_uuid"),
                    },
                    "error": None,
                }

            except Exception as e:
                logger.error("Failed to get session details: %s", e)
                return {
                    "success": False,
                    "session_id": session_id,
                    "session_data": None,
                    "error": str(e),
                }

        result = await asyncio.to_thread(_get_session_details)
        return result

    except ValueError as e:
        # Configuration error (re-raise validation errors)
        logger.error("MSF configuration error: %s", e)
        raise
    except Exception as e:
        # Connection or other error
        logger.error("Failed to get session: %s", e)
        return {
            "success": False,
            "session_id": session_id,
            "session_data": None,
            "error": str(e),
        }


async def execute_command(session_id: str, command: str) -> Dict[str, Any]:
    """Execute a command in a Metasploit session.

    Args:
        session_id: The session ID to execute command in (e.g., "1", "2")
        command: The command to execute

    Returns:
        Dictionary with execution results:
        {
            "success": bool,
            "session_id": str,
            "command": str,
            "output": str or None,
            "error": str or None
        }

    Raises:
        ValueError: If required parameters are invalid
    """
    # Validate required parameters
    if not session_id or not isinstance(session_id, str):
        raise ValueError("session_id must be a non-empty string")
    if not command or not isinstance(command, str):
        raise ValueError("command must be a non-empty string")

    session_id = session_id.strip()
    command = command.strip()

    logger.info("Executing command in session %s: %s", session_id, command)

    try:
        client = await get_msf_client()

        # Execute command in thread pool
        def _execute_command() -> Dict[str, Any]:
            """Synchronous command execution in thread."""
            try:
                # Get the session object
                session = client.sessions.session(session_id)
                if not session:
                    return {
                        "success": False,
                        "session_id": session_id,
                        "command": command,
                        "output": None,
                        "error": f"Session {session_id} not found or inactive",
                    }

                # Execute the command
                output = session.write(command)

                return {
                    "success": True,
                    "session_id": session_id,
                    "command": command,
                    "output": output,
                    "error": None,
                }

            except Exception as e:
                logger.error("Command execution failed: %s", e)
                return {
                    "success": False,
                    "session_id": session_id,
                    "command": command,
                    "output": None,
                    "error": str(e),
                }

        result = await asyncio.to_thread(_execute_command)
        return result

    except ValueError as e:
        # Configuration error (re-raise validation errors)
        logger.error("MSF configuration error: %s", e)
        raise
    except Exception as e:
        # Connection or other error
        logger.error("Failed to execute command: %s", e)
        return {
            "success": False,
            "session_id": session_id,
            "command": command,
            "output": None,
            "error": str(e),
        }


async def disconnect_msf_client() -> None:
    """Disconnect and cleanup the singleton MSF client.

    This should be called during application shutdown.
    """
    global _msf_client

    async with _client_lock:
        if _msf_client is not None:
            logger.info("Disconnecting from msfrpcd")
            try:
                # pymetasploit3 client doesn't have explicit disconnect,
                # just clear the reference
                _msf_client = None
                logger.info("✓ Disconnected from msfrpcd")
            except Exception as e:
                logger.error("Error during disconnect: %s", e)
                _msf_client = None
