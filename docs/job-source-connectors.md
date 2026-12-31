# Job Source Connectors Specification

## Connector Interface (`JobSourceConnector`)

All external job discovery connectors implement the abstract interface defined in `backend/app/services/job_sources/base.py`:

```python
class JobSourceConnector(ABC):
    @abstractmethod
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        ...

    @abstractmethod
    async def get_job(self, external_id: str, config: dict[str, Any], base_url: str | None = None) -> NormalizedJob | None:
        ...
```

---

## Supported Provider Connectors

| Provider | Connector Class | Default Endpoint / Public API | Configuration Schema |
|---|---|---|---|
| **Ashby** | `AshbyConnector` | `https://api.ashbyhq.com/posting-api/job-board/{board_name}` | `{"board_name": "company_slug"}` |
| **Lever** | `LeverConnector` | `https://api.lever.co/v0/postings/{company}?mode=json` | `{"company_slug": "company"}` |
| **Greenhouse** | `GreenhouseConnector` | `https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true` | `{"board_token": "board_slug"}` |
| **RSS / Atom** | `RSSConnector` | `base_url` or `config.feed_url` | `{"feed_url": "https://..."}` |
| **Generic JSON** | `GenericJSONConnector` | `base_url` or `config.endpoint_url` | `{"mapping": {"id_key": "id", ...}}` |
