import os
import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("CareerAgentOSRunner")


class LocalRunnerConfig:
    @staticmethod
    def get_appdata_dir() -> Path:
        if os.name == "nt":
            base = os.getenv("APPDATA", os.path.expanduser("~\\AppData\\Roaming"))
        else:
            base = os.path.expanduser("~/.config")
        config_dir = Path(base) / "CareerAgentOS"
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir

    @classmethod
    def get_config_file_path(cls) -> Path:
        return cls.get_appdata_dir() / "runner_config.json"

    @classmethod
    def load(cls) -> dict[str, Any]:
        path = cls.get_config_file_path()
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    @classmethod
    def save(cls, data: dict[str, Any]):
        path = cls.get_config_file_path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def setup_local_logging(cls):
        log_dir = cls.get_appdata_dir() / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "runner.log"

        logging.basicConfig(
            filename=str(log_file),
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
