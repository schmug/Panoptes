
import pytest
from unittest.mock import MagicMock, AsyncMock
from supervisor.tools.instance_tools import InstanceToolHandler

@pytest.fixture
def instance_tools():
    instance_manager = MagicMock()
    # Mock async method
    instance_manager.spawn_instance = AsyncMock(return_value=True)

    log_reader = MagicMock()
    tokenizer = MagicMock()
    return InstanceToolHandler(
        session_dir=".",
        instance_manager=instance_manager,
        log_reader=log_reader,
        tokenizer=tokenizer
    )

def test_validate_instance_id_valid(instance_tools):
    valid_ids = ["instance1", "my-instance", "test_123", "a"]
    for iid in valid_ids:
        assert instance_tools._validate_instance_id(iid) is None

def test_validate_instance_id_invalid(instance_tools):
    invalid_ids = [
        "../test",
        "test/123",
        "test space",
        "test@123",
        "$(whoami)",
        "|bash",
        "../../etc/passwd"
    ]
    for iid in invalid_ids:
        error = instance_tools._validate_instance_id(iid)
        assert error is not None
        assert "invalid characters" in error

@pytest.mark.asyncio
async def test_spawn_codex_validation(instance_tools):
    # Test valid
    result = await instance_tools._spawn_codex({
        "instance_id": "valid_id",
        "task_description": "task"
    })
    assert "Spawned instance" in result

    # Test invalid
    result = await instance_tools._spawn_codex({
        "instance_id": "../invalid",
        "task_description": "task"
    })
    assert "invalid characters" in result

@pytest.mark.asyncio
async def test_read_logs_validation(instance_tools):
    # Test invalid
    result = await instance_tools._read_instance_logs({
        "instance_id": "../invalid"
    })
    assert "invalid characters" in result
