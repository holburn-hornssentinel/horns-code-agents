"""Browser lifecycle management with Playwright."""

from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright
from horns_agents.core.config import BrowserConfig


class BrowserManager:
    """Manages Playwright browser lifecycle with shared browser instance.

    Multiple agents can share a single BrowserManager. Each agent gets
    its own Page instance for isolation.
    """

    def __init__(self, config: BrowserConfig):
        """Initialize browser manager.

        Args:
            config: Browser configuration
        """
        self.config = config
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None

    async def __aenter__(self) -> "BrowserManager":
        """Async context manager entry - launch browser."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.config.headless
        )

        # Create browser context with configuration
        self._context = await self._browser.new_context(
            viewport={
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            },
            user_agent=self.config.user_agent,
        )

        # Set default timeout
        self._context.set_default_timeout(self.config.timeout)
        self._context.set_default_navigation_timeout(self.config.navigation_timeout)

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit - cleanup browser."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def new_page(self) -> Page:
        """Create a new page for an agent.

        Returns:
            New Page instance

        Raises:
            RuntimeError: If browser not initialized (used outside context manager)
        """
        if not self._context:
            raise RuntimeError("BrowserManager used outside of context manager")

        return await self._context.new_page()

    async def close_page(self, page: Page) -> None:
        """Close a page created by new_page().

        Args:
            page: Page to close
        """
        if page and not page.is_closed():
            await page.close()
