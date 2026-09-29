import os
import pytest
from runner.app.auth import AuthManager


def test_auth_headers_generation():
    token = "ca_runner_test_token_123"
    headers = AuthManager.get_auth_headers(token)
    assert headers["X-Runner-Token"] == token
    assert headers["Content-Type"] == "application/json"


def test_auth_headers_empty_token_fails():
    with pytest.raises(ValueError):
        AuthManager.get_auth_headers("")


def test_save_and_load_credentials():
    AuthManager.save_credentials(runner_id="runner_123", token="token_abc", user_name="Test User")
    runner_id, token, user_name = AuthManager.load_credentials()
    assert runner_id == "runner_123"
    assert token == "token_abc"
    assert user_name == "Test User"
    AuthManager.clear_credentials()
