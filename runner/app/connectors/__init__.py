from runner.app.connectors.base import ApplicationConnector
from runner.app.connectors.mock_site import MockJobSiteConnector

CONNECTORS: list[ApplicationConnector] = [
    MockJobSiteConnector(),
]


def get_connector_for_url(url: str) -> ApplicationConnector:
    """Find a matching connector for the given job URL or return generic connector."""
    for conn in CONNECTORS:
        if conn.supports(url):
            return conn
    # Default fallback is MockJobSiteConnector for local execution simulation
    return MockJobSiteConnector()
