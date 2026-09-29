import os
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class RunnerConfig(BaseModel):
    api_url: str = os.getenv("CAREERAGENTOS_API_URL", "http://127.0.0.1:8000")
    runner_token: Optional[str] = os.getenv("CAREERAGENTOS_RUNNER_TOKEN", None)
    runner_id: Optional[str] = os.getenv("RUNNER_ID", None)
    poll_interval_seconds: int = int(os.getenv("POLL_INTERVAL_SECONDS", "10"))
    browser_headless: bool = os.getenv("BROWSER_HEADLESS", "false").lower() == "true"
    allowed_domains: list[str] = [
        "careeragentos.local",
        "careers.example.com",
        "example.com",
    ]

    @classmethod
    def load(cls) -> "RunnerConfig":
        return cls()
