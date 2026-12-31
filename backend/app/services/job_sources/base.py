from abc import ABC, abstractmethod
import ipaddress
import socket
from typing import Any
from urllib.parse import urlparse
from app.schemas.job_discovery import NormalizedJob


def is_safe_external_url(url: str) -> bool:
    """Validate that a user-supplied URL is HTTP(S) and does not target internal/private networks (SSRF defense)."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
        return False

    hostname = parsed.hostname.lower().strip("[]")
    if hostname in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or hostname.endswith(".local"):
        return False

    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified or ip.is_multicast:
            return False
        return True
    except ValueError:
        pass

    try:
        addr_infos = socket.getaddrinfo(hostname, None)
        for _, _, _, _, sockaddr in addr_infos:
            resolved_ip = ipaddress.ip_address(sockaddr[0])
            if (
                resolved_ip.is_private
                or resolved_ip.is_loopback
                or resolved_ip.is_link_local
                or resolved_ip.is_reserved
                or resolved_ip.is_unspecified
                or resolved_ip.is_multicast
            ):
                return False
    except socket.gaierror:
        return False
    return True


class JobSourceConnector(ABC):
    """Abstract connector interface for external job discovery sources."""

    @abstractmethod
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        """Fetch and normalize job postings from the external source."""
        pass

    @abstractmethod
    async def get_job(self, external_id: str, config: dict[str, Any], base_url: str | None = None) -> NormalizedJob | None:
        """Fetch single normalized job posting by external ID."""
        pass
