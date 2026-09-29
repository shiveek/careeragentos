import pytest
from runner.app.checkpoints import CheckpointDetector, HumanCheckpointError


def test_captcha_detection():
    html = "<html><body>Please complete the g-recaptcha below</body></html>"
    with pytest.raises(HumanCheckpointError) as excinfo:
        CheckpointDetector.check_page_content(html, page_url="https://example.com/apply")
    assert excinfo.value.reason == "CAPTCHA_DETECTED"
    assert "CAPTCHA challenge detected" in str(excinfo.value)


def test_mfa_detection():
    html = "<html><body>Enter verification code sent to phone</body></html>"
    with pytest.raises(HumanCheckpointError) as excinfo:
        CheckpointDetector.check_page_content(html, page_url="https://example.com/apply")
    assert excinfo.value.reason == "MFA_REQUIRED"
    assert "MFA/2FA prompt" in str(excinfo.value)


def test_legal_attestation_detection():
    html = "<html><body>I certify under penalty of perjury that all info is true</body></html>"
    with pytest.raises(HumanCheckpointError) as excinfo:
        CheckpointDetector.check_page_content(html, page_url="https://example.com/apply")
    assert excinfo.value.reason == "LEGAL_ATTESTATION_REQUIRED"


def test_clean_page_no_checkpoint():
    html = "<html><body>Welcome to Application Form</body></html>"
    # Should not raise exception
    CheckpointDetector.check_page_content(html, page_url="https://example.com/apply")
