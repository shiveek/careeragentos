from runner.app.config import RunnerConfig


def test_config_defaults():
    config = RunnerConfig.load()
    assert config.api_url is not None
    assert config.poll_interval_seconds > 0
    assert "careeragentos.local" in config.allowed_domains
