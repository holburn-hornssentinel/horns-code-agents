"""Shared HTTP client with retry logic and timeout configuration."""

import asyncio
from typing import Optional
import httpx
from horns_agents.core.config import TargetConfig


class HTTPClient:
    """Async HTTP client with retry logic and configurable timeouts."""

    def __init__(self, config: TargetConfig):
        """Initialize HTTP client with target configuration.

        Args:
            config: Target configuration with timeout and retry settings
        """
        self.config = config
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> "HTTPClient":
        """Async context manager entry."""
        timeout_seconds = self.config.timeout / 1000.0
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds),
            follow_redirects=True,
            verify=True,  # Verify SSL certificates
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()

    async def get(
        self, url: str, retry: bool = True, **kwargs
    ) -> Optional[httpx.Response]:
        """Execute GET request with optional retry logic.

        Args:
            url: Target URL
            retry: Whether to retry on failure
            **kwargs: Additional arguments passed to httpx.get()

        Returns:
            Response object or None if all retries failed
        """
        if not self._client:
            raise RuntimeError("HTTPClient used outside of context manager")

        attempts = self.config.max_retries if retry else 1

        for attempt in range(attempts):
            try:
                response = await self._client.get(url, **kwargs)
                return response
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                if attempt < attempts - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    await asyncio.sleep(2**attempt)
                    continue
                # All retries exhausted
                return None
            except httpx.HTTPError:
                # Other HTTP errors (don't retry)
                return None

        return None

    async def post(
        self, url: str, retry: bool = False, **kwargs
    ) -> Optional[httpx.Response]:
        """Execute POST request with optional retry logic.

        Args:
            url: Target URL
            retry: Whether to retry on failure (default False for POST)
            **kwargs: Additional arguments passed to httpx.post()

        Returns:
            Response object or None if request failed
        """
        if not self._client:
            raise RuntimeError("HTTPClient used outside of context manager")

        attempts = self.config.max_retries if retry else 1

        for attempt in range(attempts):
            try:
                response = await self._client.post(url, **kwargs)
                return response
            except (httpx.TimeoutException, httpx.ConnectError):
                if attempt < attempts - 1:
                    await asyncio.sleep(2**attempt)
                    continue
                return None
            except httpx.HTTPError:
                return None

        return None

    async def head(self, url: str, retry: bool = True, **kwargs) -> Optional[httpx.Response]:
        """Execute HEAD request with optional retry logic.

        Args:
            url: Target URL
            retry: Whether to retry on failure
            **kwargs: Additional arguments passed to httpx.head()

        Returns:
            Response object or None if request failed
        """
        if not self._client:
            raise RuntimeError("HTTPClient used outside of context manager")

        attempts = self.config.max_retries if retry else 1

        for attempt in range(attempts):
            try:
                response = await self._client.head(url, **kwargs)
                return response
            except (httpx.TimeoutException, httpx.ConnectError):
                if attempt < attempts - 1:
                    await asyncio.sleep(2**attempt)
                    continue
                return None
            except httpx.HTTPError:
                return None

        return None
