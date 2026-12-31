from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel


class AdapterOutcome(BaseModel):
    status: str  # "SUPPORTED", "UNSUPPORTED", "HUMAN_REQUIRED", "FAILED"
    message: str = ""
    fields_filled: int = 0
    requires_human_action: bool = False


class ApplicationSiteAdapter(ABC):
    @abstractmethod
    async def detect(self, url: str) -> bool:
        """Return True if this adapter handles the target job portal URL."""
        pass

    @abstractmethod
    async def fill_form(self, page: Any, application_data: dict[str, Any]) -> AdapterOutcome:
        """Automate application form fields using Playwright page."""
        pass
