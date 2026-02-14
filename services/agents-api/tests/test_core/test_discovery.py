"""Tests for discovery module."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from horns_agents.core.discovery import (
    PlatformInfo,
    PageInfo,
    PageDiscovery,
    ServiceInfo,
    ServiceDiscovery,
)


@pytest.mark.asyncio
class TestPlatformInfo:
    """Tests for PlatformInfo detection."""

    async def test_detect_cloudflare(self):
        """Should detect Cloudflare from cf-ray header."""
        mock_response = AsyncMock()
        mock_response.all_headers = AsyncMock(return_value={"cf-ray": "abc123"})

        platform = await PlatformInfo.detect(mock_response)

        assert platform.platform == "cloudflare"
        assert "SAMEORIGIN" in platform.expected_x_frame_options
        assert platform.may_inject_scripts is True
        assert "cf-ray" in platform.detected_from

    async def test_detect_vercel(self):
        """Should detect Vercel from x-vercel-id header."""
        mock_response = AsyncMock()
        mock_response.all_headers = AsyncMock(
            return_value={"x-vercel-id": "xyz789"}
        )

        platform = await PlatformInfo.detect(mock_response)

        assert platform.platform == "vercel"
        assert platform.may_inject_scripts is True
        assert "vercel" in platform.detected_from

    async def test_detect_cloudfront(self):
        """Should detect AWS CloudFront from x-amz-cf-id header."""
        mock_response = AsyncMock()
        mock_response.all_headers = AsyncMock(
            return_value={"x-amz-cf-id": "cloudfront123"}
        )

        platform = await PlatformInfo.detect(mock_response)

        assert platform.platform == "cloudfront"
        assert platform.may_inject_scripts is False

    async def test_detect_netlify(self):
        """Should detect Netlify from x-nf-request-id header."""
        mock_response = AsyncMock()
        mock_response.all_headers = AsyncMock(
            return_value={"x-nf-request-id": "netlify456"}
        )

        platform = await PlatformInfo.detect(mock_response)

        assert platform.platform == "netlify"
        assert platform.may_inject_scripts is True

    async def test_detect_local(self):
        """Should detect local when no platform headers present."""
        mock_response = AsyncMock()
        mock_response.all_headers = AsyncMock(return_value={"server": "nginx"})

        platform = await PlatformInfo.detect(mock_response)

        assert platform.platform == "local"
        assert platform.expected_x_frame_options == ["DENY"]
        assert platform.may_inject_scripts is False

    async def test_header_case_insensitive(self):
        """Should detect headers case-insensitively."""
        mock_response = AsyncMock()
        mock_response.all_headers = AsyncMock(return_value={"CF-Ray": "ABC123"})

        platform = await PlatformInfo.detect(mock_response)

        assert platform.platform == "cloudflare"


class TestPageInfo:
    """Tests for PageInfo dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        info = PageInfo(path="/test")

        assert info.path == "/test"
        assert info.has_heading is False
        assert info.has_content is False
        assert info.content_length == 0
        assert info.title == ""

    def test_custom_values(self):
        """Should accept custom values."""
        info = PageInfo(
            path="/about",
            has_heading=True,
            has_content=True,
            has_buttons=True,
            content_length=1500,
            title="About Us",
        )

        assert info.path == "/about"
        assert info.has_heading is True
        assert info.has_buttons is True
        assert info.content_length == 1500
        assert info.title == "About Us"


@pytest.mark.asyncio
class TestPageDiscovery:
    """Tests for PageDiscovery."""

    async def test_has_page(self):
        """Should check if page exists in discovery results."""
        mock_page = MagicMock()
        discovery = PageDiscovery(mock_page, "http://localhost:3000")
        discovery.pages["/"] = PageInfo(path="/")

        assert discovery.has_page("/") is True
        assert discovery.has_page("/missing") is False

    async def test_has_feature(self):
        """Should check if page has specific feature."""
        mock_page = MagicMock()
        discovery = PageDiscovery(mock_page, "http://localhost:3000")
        discovery.pages["/"] = PageInfo(path="/", has_buttons=True, has_forms=False)

        assert discovery.has_feature("/", "buttons") is True
        assert discovery.has_feature("/", "forms") is False
        assert discovery.has_feature("/missing", "buttons") is False


class TestServiceInfo:
    """Tests for ServiceInfo dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        info = ServiceInfo(endpoint="/api/health", method="GET")

        assert info.endpoint == "/api/health"
        assert info.method == "GET"
        assert info.status_code is None
        assert info.is_available is False
        assert info.requires_auth is False

    def test_available_service(self):
        """Should represent available service."""
        info = ServiceInfo(
            endpoint="/api/status",
            method="GET",
            status_code=200,
            is_available=True,
            content_type="application/json",
        )

        assert info.is_available is True
        assert info.status_code == 200
        assert info.content_type == "application/json"

    def test_auth_required(self):
        """Should indicate authentication required."""
        info = ServiceInfo(
            endpoint="/api/private",
            method="GET",
            status_code=401,
            is_available=True,
            requires_auth=True,
        )

        assert info.requires_auth is True
        assert info.status_code == 401


class TestServiceDiscovery:
    """Tests for ServiceDiscovery."""

    def test_common_endpoints_defined(self):
        """Should have common API endpoints to probe."""
        assert len(ServiceDiscovery.COMMON_ENDPOINTS) > 0
        assert ("/health", "GET") in ServiceDiscovery.COMMON_ENDPOINTS
        assert ("/api/health", "GET") in ServiceDiscovery.COMMON_ENDPOINTS

    def test_initialization(self):
        """Should initialize with base URL."""
        discovery = ServiceDiscovery("http://localhost:3000", timeout=5.0)

        assert discovery.base_url == "http://localhost:3000"
        assert discovery.timeout == 5.0
        assert discovery.services == {}

    def test_strips_trailing_slash(self):
        """Should strip trailing slash from base URL."""
        discovery = ServiceDiscovery("http://localhost:3000/")

        assert discovery.base_url == "http://localhost:3000"
