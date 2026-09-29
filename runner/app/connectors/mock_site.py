from typing import Any
from urllib.parse import urlparse
from playwright.async_api import Page

from runner.app.checkpoints import CheckpointDetector, HumanCheckpointError
from runner.app.connectors.base import ApplicationConnector


class MockJobSiteConnector(ApplicationConnector):
    """
    Mock Job Site Connector for local testing against mock application URLs
    (e.g. https://careeragentos.local/example-job or test URLs).
    """

    def supports(self, url: str) -> bool:
        if not url:
            return False
        parsed = urlparse(url.lower())
        return "careeragentos.local" in parsed.netloc or "127.0.0.1" in parsed.netloc or "example.com" in parsed.netloc

    async def open_application(self, page: Page, task_payload: dict[str, Any]) -> dict[str, Any]:
        job_url = task_payload.get("job_url")
        if not job_url:
            raise ValueError("Task payload missing job_url.")

        # Simulate page navigation or mock content check
        page_content = f"<h1>Mock Application Form</h1><p>Company: {task_payload.get('company_name', 'Example Tech')}</p>"
        
        # Check for mock checkpoint in payload (for test trigger)
        if task_payload.get("simulate_checkpoint") == "CAPTCHA":
            raise HumanCheckpointError(
                reason="CAPTCHA_DETECTED",
                message="Simulated CAPTCHA challenge detected.",
                checkpoint_url=job_url,
            )
        elif task_payload.get("simulate_checkpoint") == "MFA":
            raise HumanCheckpointError(
                reason="MFA_REQUIRED",
                message="Simulated MFA verification required.",
                checkpoint_url=job_url,
            )
        elif task_payload.get("simulate_checkpoint") == "LEGAL":
            raise HumanCheckpointError(
                reason="LEGAL_ATTESTATION_REQUIRED",
                message="Simulated legal attestation statement encountered.",
                checkpoint_url=job_url,
            )

        CheckpointDetector.check_page_content(page_content, page_url=job_url)

        return {
            "status": "OPENED",
            "url": job_url,
            "title": "Mock Application Form",
        }

    async def fill_application(self, page: Page, task_payload: dict[str, Any]) -> dict[str, Any]:
        payload_data = task_payload.get("payload", {})
        candidate = payload_data.get("candidate", {})
        answers = payload_data.get("answers", [])

        filled_fields = []
        if candidate.get("full_name"):
            filled_fields.append("full_name")
        if candidate.get("email"):
            filled_fields.append("email")
        if candidate.get("phone"):
            filled_fields.append("phone")

        for ans in answers:
            q = ans.get("question", "")
            a = ans.get("answer", "")
            if not ans.get("verified", False):
                raise HumanCheckpointError(
                    reason="UNVERIFIED_ANSWER",
                    message=f"Answer for '{q}' requires human verification.",
                    checkpoint_url=task_payload.get("job_url"),
                )
            filled_fields.append(f"question: {q[:30]}")

        return {
            "status": "FILLED",
            "filled_fields_count": len(filled_fields),
            "fields": filled_fields,
        }

    async def upload_resume(self, page: Page, resume_path: str, task_payload: dict[str, Any]) -> dict[str, Any]:
        if not resume_path:
            raise ValueError("Resume file path is missing.")

        return {
            "status": "UPLOADED",
            "file_attached": True,
            "resume_path": resume_path,
        }

    async def submit_application(self, page: Page, task_payload: dict[str, Any]) -> dict[str, Any]:
        # Under safety rules, explicit submission requires manual confirmation flag unless explicitly enabled for mock test
        if not task_payload.get("allow_auto_submit", False):
            raise HumanCheckpointError(
                reason="MANUAL_SUBMISSION_CONFIRMATION",
                message="Final submission requires candidate confirmation.",
                checkpoint_url=task_payload.get("job_url"),
            )

        return {
            "status": "SUBMITTED",
            "confirmation_number": "MOCK-CONF-12345",
        }
