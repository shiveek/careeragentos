from app.services.job_sources.base import JobSourceConnector
from app.services.job_sources.ashby import AshbyConnector
from app.services.job_sources.lever import LeverConnector
from app.services.job_sources.greenhouse import GreenhouseConnector
from app.services.job_sources.rss import RSSConnector
from app.services.job_sources.generic_json import GenericJSONConnector


class ConnectorRegistry:
    _connectors: dict[str, JobSourceConnector] = {
        "ASHBY": AshbyConnector(),
        "LEVER": LeverConnector(),
        "GREENHOUSE": GreenhouseConnector(),
        "RSS": RSSConnector(),
        "GENERIC_JSON": GenericJSONConnector(),
    }

    @classmethod
    def get_connector(cls, source_type: str) -> JobSourceConnector:
        st_upper = source_type.upper()
        if st_upper in cls._connectors:
            return cls._connectors[st_upper]
        return cls._connectors["GENERIC_JSON"]
