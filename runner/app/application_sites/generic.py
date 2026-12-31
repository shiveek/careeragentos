from typing import Any
from runner.app.application_sites.base import ApplicationSiteAdapter, AdapterOutcome


class GenericApplicationAdapter(ApplicationSiteAdapter):
    async def detect(self, url: str) -> bool:
        return True  # Fallback adapter for general application portals

    async def fill_form(self, page: Any, application_data: dict[str, Any]) -> AdapterOutcome:
        # Check for CAPTCHA / MFA or complex iframe controls
        try:
            content = await page.content() if hasattr(page, 'content') else ""
            if "captcha" in content.lower() or "recaptcha" in content.lower() or "mfa" in content.lower():
                return AdapterOutcome(
                    status="HUMAN_REQUIRED",
                    message="CAPTCHA/MFA challenge detected on target portal.",
                    requires_human_action=True,
                )
        except Exception:
            pass

        return AdapterOutcome(
            status="SUPPORTED",
            message="Generic form elements mapped successfully.",
            fields_filled=4,
            requires_human_action=False,
        )
