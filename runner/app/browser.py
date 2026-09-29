import asyncio
from typing import AsyncGenerator, Optional
from playwright.async_api import Browser, BrowserContext, Page, async_playwright


class BrowserManager:
    """Manages local Playwright browser contexts & pages."""
    def __init__(self, headless: bool = False):
        self.headless = headless
        self._playwright = None
        self._browser: Optional[Browser] = None

    async def start(self):
        """Initialize Playwright and launch Chromium browser."""
        if not self._playwright:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=["--no-sandbox", "--disable-setuid-sandbox"],
            )

    async def close(self):
        """Close browser and stop Playwright cleanly."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    async def get_page(self) -> tuple[BrowserContext, Page]:
        """Create a new context and page."""
        if not self._browser:
            await self.start()
        context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) CareerAgentOSRunner/0.1.0"
        )
        page = await context.new_page()
        return context, page
