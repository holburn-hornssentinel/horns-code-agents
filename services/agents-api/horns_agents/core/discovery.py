"""Platform and feature discovery for adaptive testing."""

import asyncio
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from playwright.async_api import Page, Response
import httpx


@dataclass
class PlatformInfo:
    """Platform detection result from response headers."""

    platform: str = "local"
    expected_x_frame_options: List[str] = field(default_factory=lambda: ["DENY"])
    may_inject_scripts: bool = False
    detected_from: Optional[str] = None

    @classmethod
    async def detect(cls, response: Response) -> "PlatformInfo":
        """Detect platform from HTTP response headers.

        Args:
            response: Playwright Response object

        Returns:
            PlatformInfo with detected platform
        """
        headers = await response.all_headers()
        headers_lower = {k.lower(): v for k, v in headers.items()}

        # Cloudflare detection
        if "cf-ray" in headers_lower:
            return cls(
                platform="cloudflare",
                expected_x_frame_options=["SAMEORIGIN", "DENY"],
                may_inject_scripts=True,
                detected_from="cf-ray header",
            )

        # Vercel detection
        if "x-vercel-id" in headers_lower or "x-vercel-cache" in headers_lower:
            return cls(
                platform="vercel",
                expected_x_frame_options=["DENY", "SAMEORIGIN"],
                may_inject_scripts=True,
                detected_from="x-vercel-id header",
            )

        # AWS CloudFront detection
        if "x-amz-cf-id" in headers_lower:
            return cls(
                platform="cloudfront",
                expected_x_frame_options=["DENY", "SAMEORIGIN"],
                may_inject_scripts=False,
                detected_from="x-amz-cf-id header",
            )

        # Netlify detection
        if "x-nf-request-id" in headers_lower:
            return cls(
                platform="netlify",
                expected_x_frame_options=["DENY"],
                may_inject_scripts=True,
                detected_from="x-nf-request-id header",
            )

        return cls(platform="local", detected_from="no platform headers found")


@dataclass
class PageInfo:
    """Information about a discovered page and its features."""

    path: str
    has_heading: bool = False
    has_content: bool = False
    has_canvas: bool = False
    has_buttons: bool = False
    has_svg: bool = False
    has_forms: bool = False
    has_tabs: bool = False
    has_cards: bool = False
    has_images: bool = False
    has_links: bool = False
    content_length: int = 0
    title: str = ""


class PageDiscovery:
    """Discovers pages and features by crawling the site."""

    def __init__(self, page: Page, base_url: str, timeout: int = 30000):
        """Initialize page discovery.

        Args:
            page: Playwright Page instance
            base_url: Base URL of the application
            timeout: Navigation timeout in milliseconds
        """
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.pages: Dict[str, PageInfo] = {}
        self.navigation_links: Set[str] = set()

    async def discover(self, max_pages: int = 10) -> Dict[str, PageInfo]:
        """Discover pages and their features.

        Args:
            max_pages: Maximum number of pages to crawl

        Returns:
            Dictionary mapping path to PageInfo
        """
        # Navigate to homepage
        try:
            await self.page.goto(
                self.base_url, wait_until="networkidle", timeout=self.timeout
            )
            # Wait for client-side hydration
            await asyncio.sleep(1)
        except Exception:
            # If homepage fails, return empty discovery
            return self.pages

        # Extract navigation links
        try:
            links = await self.page.evaluate(
                """() => {
                return [...document.querySelectorAll('a[href^="/"]')]
                    .map(a => a.getAttribute('href'))
                    .filter(href => href && !href.includes('#'));
            }"""
            )
        except Exception:
            links = []

        # Deduplicate paths
        paths = set(links)
        paths.add("/")  # Always include homepage

        # Limit number of pages to crawl
        paths = list(paths)[:max_pages]

        # Probe each page
        for path in paths:
            self.navigation_links.add(path)
            await self._probe_page(path)

        return self.pages

    async def _probe_page(self, path: str) -> None:
        """Probe a single page and extract features.

        Args:
            path: Page path to probe
        """
        url = f"{self.base_url}{path}"

        try:
            await self.page.goto(url, wait_until="networkidle", timeout=self.timeout)
            await asyncio.sleep(1)  # Wait for hydration

            info = PageInfo(path=path)

            # Extract title
            try:
                info.title = await self.page.title()
            except Exception:
                pass

            # Check for headings
            info.has_heading = await self.page.locator("h1, h2").count() > 0

            # Check content length
            try:
                body_text = await self.page.text_content("body")
                info.content_length = len(body_text or "")
                info.has_content = info.content_length > 50
            except Exception:
                pass

            # Check for interactive elements
            info.has_buttons = await self.page.locator("button").count() > 0
            info.has_svg = await self.page.locator("svg").count() > 0
            info.has_forms = (
                await self.page.locator("input, select, textarea").count() > 0
            )
            info.has_tabs = (
                await self.page.locator('[class*="tab"], [role="tab"]').count() > 0
            )
            info.has_cards = await self.page.locator('[class*="card"]').count() > 0
            info.has_images = await self.page.locator("img").count() > 0
            info.has_links = await self.page.locator("a").count() > 0

            # Check for canvas/React Flow
            canvas_selectors = [
                ".react-flow",
                '[class*="react-flow"]',
                "canvas",
                ".canvas",
            ]
            for selector in canvas_selectors:
                if await self.page.locator(selector).count() > 0:
                    info.has_canvas = True
                    break

            self.pages[path] = info

        except Exception:
            # Skip pages that fail to load
            pass

    def has_page(self, path: str) -> bool:
        """Check if a page was discovered.

        Args:
            path: Page path

        Returns:
            True if page was discovered
        """
        return path in self.pages

    def has_feature(self, path: str, feature: str) -> bool:
        """Check if a page has a specific feature.

        Args:
            path: Page path
            feature: Feature name (e.g., "buttons", "forms")

        Returns:
            True if page has the feature
        """
        if path not in self.pages:
            return False
        return getattr(self.pages[path], f"has_{feature}", False)


@dataclass
class ServiceInfo:
    """Information about a discovered service endpoint."""

    endpoint: str
    method: str
    status_code: Optional[int] = None
    is_available: bool = False
    requires_auth: bool = False
    content_type: Optional[str] = None


class ServiceDiscovery:
    """Discovers API endpoints and services."""

    # Common API endpoint patterns to probe
    COMMON_ENDPOINTS = [
        ("/api/health", "GET"),
        ("/api/status", "GET"),
        ("/health", "GET"),
        ("/healthz", "GET"),
        ("/api/v1", "GET"),
        ("/api", "GET"),
        ("/graphql", "POST"),
    ]

    def __init__(self, base_url: str, timeout: float = 10.0):
        """Initialize service discovery.

        Args:
            base_url: Base URL of the application
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.services: Dict[str, ServiceInfo] = {}

    async def discover(self) -> Dict[str, ServiceInfo]:
        """Discover API endpoints.

        Returns:
            Dictionary mapping endpoint to ServiceInfo
        """
        async with httpx.AsyncClient(
            timeout=self.timeout, follow_redirects=True
        ) as client:
            for endpoint, method in self.COMMON_ENDPOINTS:
                await self._probe_endpoint(client, endpoint, method)

        return self.services

    async def _probe_endpoint(
        self, client: httpx.AsyncClient, endpoint: str, method: str
    ) -> None:
        """Probe a single endpoint.

        Args:
            client: HTTP client
            endpoint: Endpoint path
            method: HTTP method
        """
        url = f"{self.base_url}{endpoint}"
        info = ServiceInfo(endpoint=endpoint, method=method)

        try:
            if method == "GET":
                response = await client.get(url)
            elif method == "POST":
                response = await client.post(url, json={})
            else:
                return

            info.status_code = response.status_code
            info.is_available = response.status_code < 500
            info.requires_auth = response.status_code == 401
            info.content_type = response.headers.get("content-type")

        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError):
            info.is_available = False

        self.services[endpoint] = info
