import pytest
from runner.app.url_validator import URLValidator, URLValidationError


def test_valid_https_url():
    valid_url = "https://careers.example.com/jobs/software-engineer-123"
    result = URLValidator.validate_job_url(valid_url, allowed_domains=["careers.example.com"])
    assert result == valid_url


def test_disallowed_file_scheme_rejected():
    with pytest.raises(URLValidationError) as excinfo:
        URLValidator.validate_job_url("file:///etc/passwd")
    assert "Invalid or dangerous URL scheme" in str(excinfo.value)


def test_disallowed_javascript_scheme_rejected():
    with pytest.raises(URLValidationError) as excinfo:
        URLValidator.validate_job_url("javascript:alert(1)")
    assert "Invalid or dangerous URL scheme" in str(excinfo.value)


def test_local_ip_sweep_rejected():
    with pytest.raises(URLValidationError) as excinfo:
        URLValidator.validate_job_url("http://192.168.1.1/admin")
    assert "rejected" in str(excinfo.value).lower()


def test_approved_local_mock_domain_allowed():
    mock_url = "https://careeragentos.local/example-job"
    result = URLValidator.validate_job_url(mock_url, allowed_domains=["careeragentos.local"])
    assert result == mock_url
