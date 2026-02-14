"""Tests for HTTP client module."""

import pytest
import httpx
import respx
from horns_agents.core.config import TargetConfig
from horns_agents.core.http_client import HTTPClient


@pytest.mark.asyncio
class TestHTTPClient:
    """Tests for HTTPClient."""

    async def test_context_manager(self):
        """Should work as async context manager."""
        config = TargetConfig.from_url("https://example.com")
        async with HTTPClient(config) as client:
            assert client._client is not None

    async def test_get_success(self, respx_mock):
        """Should execute successful GET request."""
        respx_mock.get("https://example.com/test").mock(
            return_value=httpx.Response(200, text="OK")
        )

        config = TargetConfig.from_url("https://example.com")
        async with HTTPClient(config) as client:
            response = await client.get("https://example.com/test")
            assert response is not None
            assert response.status_code == 200
            assert response.text == "OK"

    async def test_get_with_retry_on_timeout(self, respx_mock):
        """Should retry on timeout errors."""
        # First two attempts timeout, third succeeds
        respx_mock.get("https://example.com/test").mock(
            side_effect=[
                httpx.TimeoutException("Timeout"),
                httpx.TimeoutException("Timeout"),
                httpx.Response(200, text="OK"),
            ]
        )

        config = TargetConfig.from_url("https://example.com", max_retries=3)
        async with HTTPClient(config) as client:
            response = await client.get("https://example.com/test")
            assert response is not None
            assert response.status_code == 200

    async def test_get_exhausts_retries(self, respx_mock):
        """Should return None when all retries exhausted."""
        respx_mock.get("https://example.com/test").mock(
            side_effect=httpx.TimeoutException("Timeout")
        )

        config = TargetConfig.from_url("https://example.com", max_retries=2)
        async with HTTPClient(config) as client:
            response = await client.get("https://example.com/test")
            assert response is None

    async def test_get_no_retry(self, respx_mock):
        """Should not retry when retry=False."""
        respx_mock.get("https://example.com/test").mock(
            side_effect=httpx.TimeoutException("Timeout")
        )

        config = TargetConfig.from_url("https://example.com")
        async with HTTPClient(config) as client:
            response = await client.get("https://example.com/test", retry=False)
            assert response is None

    async def test_post_success(self, respx_mock):
        """Should execute successful POST request."""
        respx_mock.post("https://example.com/api").mock(
            return_value=httpx.Response(201, json={"created": True})
        )

        config = TargetConfig.from_url("https://example.com")
        async with HTTPClient(config) as client:
            response = await client.post(
                "https://example.com/api", json={"data": "test"}
            )
            assert response is not None
            assert response.status_code == 201

    async def test_head_success(self, respx_mock):
        """Should execute successful HEAD request."""
        respx_mock.head("https://example.com/test").mock(
            return_value=httpx.Response(200, headers={"content-length": "1234"})
        )

        config = TargetConfig.from_url("https://example.com")
        async with HTTPClient(config) as client:
            response = await client.head("https://example.com/test")
            assert response is not None
            assert response.status_code == 200
            assert response.headers["content-length"] == "1234"

    async def test_raises_when_used_outside_context(self):
        """Should raise error when used outside context manager."""
        config = TargetConfig.from_url("https://example.com")
        client = HTTPClient(config)

        with pytest.raises(RuntimeError, match="outside of context manager"):
            await client.get("https://example.com")
