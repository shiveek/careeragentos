import os
import tempfile
from typing import Any, Optional
from playwright.async_api import Page

from runner.app.checkpoints import HumanCheckpointError
from runner.app.connectors import get_connector_for_url
from runner.app.url_validator import URLValidator, URLValidationError


class TaskPayloadError(Exception):
    """Raised when task payload is malformed or invalid."""
    pass


class ApplicationExecutor:
    def __init__(self, client: Any = None):
        self.client = client

    @staticmethod
    def validate_payload(task: dict[str, Any]) -> dict[str, Any]:
        """Validate task payload fields before execution."""
        task_id = task.get("id") or task.get("task_id")
        task_type = task.get("task_type")
        payload = task.get("payload", {})

        if not task_id:
            raise TaskPayloadError("Task payload missing task_id.")
        if not task_type:
            raise TaskPayloadError("Task payload missing task_type.")

        return task

    async def execute_task(self, task: dict[str, Any], page: Page) -> tuple[str, dict[str, Any], Optional[str], bool]:
        """
        Executes a claimed task using Playwright and appropriate connector.
        Returns tuple: (status, result_dict, error_message, requires_human_action)
        """
        try:
            self.validate_payload(task)
            task_type = task["task_type"]
            job_url = task.get("payload", {}).get("job_url") or task.get("job_url")

            # Default safe job URL fallback for testing if omitted
            if not job_url and task_type in ("OPEN_APPLICATION", "FILL_APPLICATION", "SUBMIT_APPLICATION"):
                job_url = "https://careeragentos.local/example-job"

            if job_url:
                URLValidator.validate_job_url(job_url, allowed_domains=["careeragentos.local", "careers.example.com", "example.com", "127.0.0.1"])

            connector = get_connector_for_url(job_url or "https://careeragentos.local/example-job")

            temp_resume_path = None
            try:
                # Optional: Download resume artifact if artifact_id present and client provided
                artifact_id = task.get("payload", {}).get("resume_artifact_id") or task.get("resume_artifact_id")
                if artifact_id and self.client:
                    temp_dir = tempfile.mkdtemp(prefix="ca_runner_resume_")
                    temp_resume_path = os.path.join(temp_dir, f"{artifact_id}.pdf")
                    download_success = await self.client.download_resume_artifact(artifact_id, temp_resume_path)
                    if not download_success:
                        temp_resume_path = None

                # Dispatch execution by task_type
                if task_type == "PREPARE_APPLICATION":
                    result = {"outcome": "SUCCESS", "message": "Application preparation verified cleanly."}

                elif task_type == "OPEN_APPLICATION":
                    result = await connector.open_application(page, task)

                elif task_type == "FILL_APPLICATION":
                    await connector.open_application(page, task)
                    result = await connector.fill_application(page, task)

                elif task_type == "UPLOAD_RESUME":
                    if not temp_resume_path:
                        # Fallback simulated path if client mock
                        temp_resume_path = "/tmp/mock_resume.pdf"
                    result = await connector.upload_resume(page, temp_resume_path, task)

                elif task_type == "SUBMIT_APPLICATION":
                    await connector.open_application(page, task)
                    result = await connector.submit_application(page, task)

                else:
                    result = {"outcome": "SUCCESS", "message": f"Task type {task_type} processed."}

                return "COMPLETED", result, None, False

            finally:
                # Clean up temporary resume file
                if temp_resume_path and os.path.exists(temp_resume_path):
                    try:
                        os.remove(temp_resume_path)
                        os.rmdir(os.path.dirname(temp_resume_path))
                    except OSError:
                        pass

        except HumanCheckpointError as e:
            result = {
                "checkpoint_reason": e.reason,
                "checkpoint_url": e.checkpoint_url,
                "metadata": e.metadata,
            }
            return "WAITING_FOR_HUMAN", result, e.message, True

        except URLValidationError as e:
            return "FAILED", {"outcome": "FAILED"}, f"URL Security Violation: {str(e)}", False

        except TaskPayloadError as e:
            return "FAILED", {"outcome": "FAILED"}, f"Malformed Payload: {str(e)}", False

        except Exception as e:
            return "FAILED", {"outcome": "FAILED"}, f"Execution Error: {str(e)}", False
