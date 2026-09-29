from abc import ABC, abstractmethod
from typing import Any
from playwright.async_api import Page


class ApplicationConnector(ABC):
    @abstractmethod
    def supports(self, url: str) -> bool:
        """Return True if connector supports the given job URL."""
        pass

    @abstractmethod
    async def open_application(self, page: Page, task_payload: dict[str, Any]) -> dict[str, Any]:
        """Navigate to application page."""
        pass

    @abstractmethod
    async def fill_application(self, page: Page, task_payload: dict[str, Any]) -> dict[str, Any]:
        """Fill application form fields using provided candidate answers."""
        pass

    @abstractmethod
    async def upload_resume(self, page: Page, resume_path: str, task_payload: dict[str, Any]) -> dict[str, Any]:
        """Attach resume PDF to application form chooser."""
        pass

    @abstractmethod
    async def submit_application(self, page: Page, task_payload: dict[str, Any]) -> dict[str, Any]:
        """Perform final application submission."""
        pass
