import pytest
from unittest.mock import AsyncMock, MagicMock
from runner.app.execution import ApplicationExecutor, TaskPayloadError


@pytest.mark.asyncio
async def test_execute_prepare_application_task():
    executor = ApplicationExecutor()
    task = {
        "id": "task-123",
        "task_type": "PREPARE_APPLICATION",
        "application_id": "app-456",
        "payload": {"job_url": "https://careeragentos.local/example-job"},
    }
    mock_page = AsyncMock()

    status, result, error_msg, req_human = await executor.execute_task(task, mock_page)
    assert status == "COMPLETED"
    assert result["outcome"] == "SUCCESS"
    assert error_msg is None
    assert req_human is False


@pytest.mark.asyncio
async def test_execute_task_simulated_captcha_checkpoint():
    executor = ApplicationExecutor()
    task = {
        "id": "task-123",
        "task_type": "OPEN_APPLICATION",
        "application_id": "app-456",
        "job_url": "https://careeragentos.local/example-job",
        "simulate_checkpoint": "CAPTCHA",
    }
    mock_page = AsyncMock()

    status, result, error_msg, req_human = await executor.execute_task(task, mock_page)
    assert status == "WAITING_FOR_HUMAN"
    assert req_human is True
    assert result["checkpoint_reason"] == "CAPTCHA_DETECTED"
    assert "CAPTCHA" in error_msg


@pytest.mark.asyncio
async def test_execute_task_malformed_payload():
    executor = ApplicationExecutor()
    task = {"invalid": "payload"}
    mock_page = AsyncMock()

    status, result, error_msg, req_human = await executor.execute_task(task, mock_page)
    assert status == "FAILED"
    assert "Malformed Payload" in error_msg
