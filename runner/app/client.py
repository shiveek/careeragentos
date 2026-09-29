import asyncio
import os
import logging
from typing import Any, Optional
import httpx

logger = logging.getLogger("runner.client")


class RunnerClientError(Exception):
    """Raised when REST API calls fail."""
    pass


class RunnerClient:
    def __init__(self, api_url: str = "http://127.0.0.1:8000", token: Optional[str] = None):
        self.api_url = api_url.rstrip("/")
        self.token = token
        self.connection_state = "DISCONNECTED"

    def set_token(self, token: str):
        self.token = token

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["X-Runner-Token"] = self.token
        return headers

    async def exchange_enrollment_code(self, enrollment_code: str) -> dict[str, Any]:
        """Exchange one-time enrollment code for scoped runner token."""
        payload = {"enrollment_code": enrollment_code}
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.api_url}/api/v1/runners/exchange", json=payload, timeout=10.0)
                if resp.status_code != 200:
                    raise RunnerClientError(f"Enrollment exchange failed ({resp.status_code}): {resp.text}")
                self.connection_state = "CONNECTED"
                return resp.json()
            except httpx.RequestError as e:
                self.connection_state = "DISCONNECTED"
                raise RunnerClientError(f"Network error during enrollment exchange: {e}")

    async def register_runner(self, user_token: str, name: str, platform: str = "unknown", version: str = "0.1.0") -> dict[str, Any]:
        """Register a new runner using candidate's JWT token."""
        headers = {
            "Authorization": f"Bearer {user_token}",
            "Content-Type": "application/json",
        }
        payload = {"name": name, "platform": platform, "version": version}
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.api_url}/api/v1/runners/register", json=payload, headers=headers, timeout=10.0)
                if resp.status_code != 201:
                    raise RunnerClientError(f"Registration failed ({resp.status_code}): {resp.text}")
                self.connection_state = "CONNECTED"
                return resp.json()
            except httpx.RequestError as e:
                self.connection_state = "DISCONNECTED"
                raise RunnerClientError(f"Network error during registration: {e}")

    async def send_heartbeat(self, runner_id: str) -> dict[str, Any]:
        """Send runner online heartbeat with backoff."""
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.api_url}/api/v1/runners/{runner_id}/heartbeat", headers=self._headers(), timeout=10.0)
                if resp.status_code != 200:
                    self.connection_state = "RECONNECTING"
                    raise RunnerClientError(f"Heartbeat failed ({resp.status_code}): {resp.text}")
                self.connection_state = "CONNECTED"
                return resp.json()
            except httpx.RequestError as e:
                self.connection_state = "DISCONNECTED"
                raise RunnerClientError(f"Network error during heartbeat: {e}")

    async def claim_task(self, runner_id: str) -> Optional[dict[str, Any]]:
        """Claim next queued task from cloud queue."""
        payload = {"runner_id": runner_id}
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.api_url}/api/v1/runner/tasks/claim", json=payload, headers=self._headers(), timeout=10.0)
                if resp.status_code != 200:
                    self.connection_state = "RECONNECTING"
                    raise RunnerClientError(f"Task claim failed ({resp.status_code}): {resp.text}")
                self.connection_state = "CONNECTED"
                return resp.json()
            except httpx.RequestError as e:
                self.connection_state = "DISCONNECTED"
                raise RunnerClientError(f"Network error claiming task: {e}")

    async def send_task_heartbeat(self, task_id: str, runner_id: str, current_state: str = "RUNNING") -> dict[str, Any]:
        """Send task execution lease heartbeat."""
        payload = {"runner_id": runner_id, "current_state": current_state}
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.api_url}/api/v1/runner/tasks/{task_id}/heartbeat", json=payload, headers=self._headers(), timeout=10.0)
                if resp.status_code != 200:
                    raise RunnerClientError(f"Task heartbeat failed ({resp.status_code}): {resp.text}")
                return resp.json()
            except httpx.RequestError as e:
                raise RunnerClientError(f"Network error during task heartbeat: {e}")

    async def submit_task_result(
        self,
        task_id: str,
        runner_id: str,
        status: str,
        result: Optional[dict[str, Any]] = None,
        error_message: Optional[str] = None,
        requires_human_action: bool = False,
        message: Optional[str] = None,
    ) -> dict[str, Any]:
        """Submit task result to cloud backend."""
        payload = {
            "runner_id": runner_id,
            "status": status,
            "result": result or {},
            "error_message": error_message,
            "requires_human_action": requires_human_action,
            "message": message,
        }
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.api_url}/api/v1/runner/tasks/{task_id}/result", json=payload, headers=self._headers(), timeout=10.0)
                if resp.status_code != 200:
                    raise RunnerClientError(f"Result submission failed ({resp.status_code}): {resp.text}")
                return resp.json()
            except httpx.RequestError as e:
                raise RunnerClientError(f"Network error submitting result: {e}")

    async def download_resume_artifact(self, artifact_id: str, dest_path: str) -> bool:
        """Download resume artifact PDF file securely."""
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(f"{self.api_url}/api/v1/resume-artifacts/{artifact_id}/download", headers=self._headers(), timeout=15.0)
                if resp.status_code != 200:
                    return False
                os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
                with open(dest_path, "wb") as f:
                    f.write(resp.content)
                return True
            except httpx.RequestError:
                return False
