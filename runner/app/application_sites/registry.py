from runner.app.application_sites.base import ApplicationSiteAdapter
from runner.app.application_sites.generic import GenericApplicationAdapter


class AdapterRegistry:
    _adapters: list[ApplicationSiteAdapter] = [
        GenericApplicationAdapter(),
    ]

    @classmethod
    async def get_adapter_for_url(cls, url: str) -> ApplicationSiteAdapter:
        for adapter in cls._adapters:
            if await adapter.detect(url):
                return adapter
        return GenericApplicationAdapter()
