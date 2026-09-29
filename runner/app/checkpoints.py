from typing import Any, Optional


class HumanCheckpointError(Exception):
    """Raised when an execution step encounters a human checkpoint requiring candidate action."""
    def __init__(self, reason: str, message: str, checkpoint_url: Optional[str] = None, metadata: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.reason = reason
        self.message = message
        self.checkpoint_url = checkpoint_url
        self.metadata = metadata or {}


class CheckpointDetector:
    CAPTCHA_PATTERNS = [
        "g-recaptcha",
        "h-captcha",
        "cf-turnstile",
        "captcha",
        "please verify you are human",
        "are you human",
    ]

    MFA_PATTERNS = [
        "enter verification code",
        "two-factor authentication",
        "enter your mfa code",
        "security code sent to your phone",
    ]

    LEGAL_PATTERNS = [
        "legal attestation",
        "i certify that all information",
        "under penalty of perjury",
        "voluntary self-identification",
    ]

    @classmethod
    def check_page_content(cls, page_text: str, page_url: str = "") -> None:
        """Scan page content for automated human checkpoint triggers."""
        text_lower = page_text.lower()

        for pattern in cls.CAPTCHA_PATTERNS:
            if pattern in text_lower:
                raise HumanCheckpointError(
                    reason="CAPTCHA_DETECTED",
                    message=f"CAPTCHA challenge detected on page ({pattern}). Human action required.",
                    checkpoint_url=page_url,
                )

        for pattern in cls.MFA_PATTERNS:
            if pattern in text_lower:
                raise HumanCheckpointError(
                    reason="MFA_REQUIRED",
                    message=f"MFA/2FA prompt encountered ({pattern}). Human action required.",
                    checkpoint_url=page_url,
                )

        for pattern in cls.LEGAL_PATTERNS:
            if pattern in text_lower:
                raise HumanCheckpointError(
                    reason="LEGAL_ATTESTATION_REQUIRED",
                    message=f"Legal attestation statement encountered ({pattern}). Human verification required under Zero AI Fabrication policy.",
                    checkpoint_url=page_url,
                )
