import pytest
from unittest.mock import AsyncMock, MagicMock

from runner.app.config import RunnerConfig
from runner.app.task_worker import TaskWorker


@pytest.mark.asyncio
async def test_task_worker_run_once_no_task():
    config = RunnerConfig(browser_headless=True, poll_interval_seconds=1)
    mock_client = AsyncMock()
    mock_client.send_heartbeat = AsyncMock(return_value={"status": "ONLINE"})
    mock_client.claim_task = AsyncMock(return_value=None)

    worker = TaskWorker(config=config, client=mock_client, runner_id="runner-123")
    executed = await worker.run_once()

    assert executed is False
    mock_client.send_heartbeat.assert_called_once_with("runner-123")
    mock_client.claim_task.assert_called_once_with("runner-123")


@pytest.mark.asyncio
async def test_task_worker_run_once_with_task():
    config = RunnerConfig(browser_headless=True, poll_interval_seconds=1)
    mock_client = AsyncMock()
    mock_client.send_heartbeat = AsyncMock(return_value={"status": "ONLINE"})
    mock_client.claim_task = AsyncMock(return_value={
        "id": "task-789",
        "task_type": "PREPARE_APPLICATION",
        "application_id": "app-100",
        "payload": {},
    })
    mock_client.submit_task_result = AsyncMock(return_value={"status": "COMPLETED"})

    worker = TaskWorker(config=config, client=mock_client, runner_id="runner-123")
    worker.browser_mgr.get_page = AsyncMock(return_value=(AsyncMock(), AsyncMock()))

    executed = await worker.run_once()
    assert executed is True
    mock_client.submit_task_result.assert_called_once()
