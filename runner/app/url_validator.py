import ipaddress
from urllib.parse import urlparse


class URLValidationError(Exception):
    """Raised when a job URL fails security validation."""
    pass


class URLValidator:
    DISALLOWED_SCHEMES = {"file", "javascript", "data", "gopher", "ftp", "file"}

    @classmethod
    def validate_job_url(cls, url: str, allowed_domains: list[str] | None = None) -> str:
        """
        Validates URL scheme, host, and safety before browser navigation.
        Raises URLValidationError for unsafe URLs.
        """
        if not url or not isinstance(url, str):
            raise URLValidationError("URL must be a non-empty string.")

        parsed = urlparse(url.strip())
        scheme = parsed.scheme.lower()

        if scheme in cls.DISALLOWED_SCHEMES or scheme not in ("http", "https"):
            raise URLValidationError(f"Invalid or dangerous URL scheme: '{scheme}'. Only HTTP/HTTPS allowed.")

        hostname = parsed.hostname
        if not hostname:
            raise URLValidationError("URL missing valid hostname.")

        hostname_lower = hostname.lower()

        # Reject local IP sweep targets unless domain is explicitly approved (e.g. careeragentos.local)
        if hostname_lower in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            if "careeragentos.local" not in (allowed_domains or []) and "127.0.0.1" not in (allowed_domains or []):
                raise URLValidationError(f"Access to localhost/internal network target '{hostname}' rejected.")

        try:
            ip = ipaddress.ip_address(hostname_lower)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                if hostname_lower not in (allowed_domains or []):
                    raise URLValidationError(f"Private/local IP target '{hostname}' rejected.")
        except ValueError:
            pass  # Not an IP address, proceed with domain checks

        return url.strip()
