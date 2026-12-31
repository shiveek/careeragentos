# Application Site Adapters & Browser Automation Architecture

## Overview

The CareerAgentOS Local Runner uses an extensible site adapter framework located in `runner/app/application_sites/` to interact with diverse career portals and job application systems.

---

## 1. Adapter Interface (`ApplicationSiteAdapter`)

All form adapters inherit from `ApplicationSiteAdapter` ([base.py](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/runner/app/application_sites/base.py)) and implement the standard workflow lifecycle:

```python
class ApplicationSiteAdapter(ABC):
    @abstractmethod
    async def detect(self, page: Page, url: str) -> bool:
        """Determines if this adapter supports the target application URL."""
        pass

    @abstractmethod
    async def prepare(self, page: Page, payload: dict) -> AdapterResult:
        """Navigates to application portal and checks session/profile status."""
        pass

    @abstractmethod
    async def fill(self, page: Page, payload: dict) -> AdapterResult:
        """Fills form inputs using verified candidate answers."""
        pass

    @abstractmethod
    async def upload_resume(self, page: Page, resume_path: str) -> AdapterResult:
        """Uploads the tailored PDF resume artifact."""
        pass

    @abstractmethod
    async def submit(self, page: Page) -> AdapterResult:
        """Executes final submission (requires explicit user consent flag)."""
        pass
```

---

## 2. Adapter Registry & Resolution

The `AdapterRegistry` ([registry.py](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/runner/app/application_sites/registry.py)) inspects target URLs and selects the most specific adapter available:

```text
URL: https://company.greenhouse.io/jobs/12345
       ↓
AdapterRegistry.get_adapter(url)
       ↓
GreenhouseAdapter (Supported) / GenericApplicationAdapter (Fallback)
```

Available Status Outcomes:
- `SUPPORTED` — All form fields mapped and filled with evidence-grounded candidate data.
- `UNSUPPORTED` — Portal structure cannot be parsed; fallback to manual apply link.
- `HUMAN_REQUIRED` — CAPTCHA, MFA, or ungrounded custom question encountered.
- `FAILED` — Network timeout or browser crash.

---

## 3. Generic & Mock Application Adapters

`GenericApplicationAdapter` ([generic.py](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/runner/app/application_sites/generic.py)) handles standard HTML forms using common field selector heuristics (`input[name='name']`, `input[type='email']`, `input[type='file']`).

For testing and end-to-end integration verification, a controlled `MockApplicationAdapter` handles offline simulated career pages.

---

## 4. Security & Isolation Guarantees

1. **No Password Storage**: Adapters rely on persistent local browser profile sessions (`%APPDATA%\CareerAgentOS\profile\`). External account passwords are never stored or transmitted to the cloud.
2. **Zero Bypassing**: CAPTCHAs, MFA prompts, and anti-bot systems are **never** automatically bypassed. The adapter immediately pauses execution and requests human intervention (`HUMAN_REQUIRED`).
3. **Mandatory Final Gate**: Final submission button clicks require the `payload["user_approved"] == True` flag.
