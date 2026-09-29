import json
import os
from typing import Optional

CREDENTIALS_FILE = os.path.join(os.path.dirname(__file__), "..", "runner_credentials.json")


class AuthManager:
    @staticmethod
    def save_credentials(runner_id: str, token: str, user_name: Optional[str] = None):
        """Save runner credentials locally."""
        data = {
            "runner_id": runner_id,
            "token": token,
            "user_name": user_name,
        }
        os.makedirs(os.path.dirname(os.path.abspath(CREDENTIALS_FILE)), exist_ok=True)
        with open(CREDENTIALS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def load_credentials() -> tuple[Optional[str], Optional[str], Optional[str]]:
        """Load runner credentials from file or environment."""
        if os.path.exists(CREDENTIALS_FILE):
            try:
                with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("runner_id"), data.get("token"), data.get("user_name")
            except Exception:
                pass

        token = os.getenv("CAREERAGENTOS_RUNNER_TOKEN")
        runner_id = os.getenv("RUNNER_ID")
        return runner_id, token, None

    @staticmethod
    def get_auth_headers(token: str) -> dict[str, str]:
        """Return HTTP headers required for authenticated runner requests."""
        if not token:
            raise ValueError("Runner token is missing.")
        return {
            "X-Runner-Token": token,
            "Content-Type": "application/json",
        }

    @staticmethod
    def clear_credentials():
        """Remove saved credentials on revoke/logout."""
        if os.path.exists(CREDENTIALS_FILE):
            try:
                os.remove(CREDENTIALS_FILE)
            except OSError:
                pass
