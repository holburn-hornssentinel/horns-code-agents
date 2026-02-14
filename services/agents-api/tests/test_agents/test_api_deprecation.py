"""Tests for APIDeprecationAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.api_deprecation import APIDeprecationAgent
from horns_agents.core.base_agent import TestVerdict
from datetime import datetime, timedelta


@pytest.fixture
def api_deprecation_agent(target_config):
    """Create APIDeprecationAgent for testing."""
    return APIDeprecationAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestAPIDeprecationAgent:
    """Tests for APIDeprecationAgent."""

    async def test_initialization(self, api_deprecation_agent, target_config):
        """Should initialize with correct config."""
        assert api_deprecation_agent.agent_name == "api_deprecation"
        assert api_deprecation_agent.target_url == target_config.url
        assert api_deprecation_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_finds_no_api_endpoints(self, api_deprecation_agent):
        """Should handle case where no API endpoints are found."""
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_deprecation_agent.discover()

        assert len(discovery["api_endpoints_found"]) == 0
        assert discovery["versioning_scheme"] is None
        assert discovery["has_openapi"] is False

    @respx.mock
    async def test_discover_finds_path_versioning(self, api_deprecation_agent):
        """Should detect path-based versioning."""
        respx.get("https://example.com/api/v1").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get("https://example.com/api/v2").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_deprecation_agent.discover()

        assert discovery["versioning_scheme"] == "path"
        assert len(discovery["api_endpoints_found"]) >= 2

    @respx.mock
    async def test_discover_finds_header_versioning(self, api_deprecation_agent):
        """Should detect header-based versioning."""
        respx.get("https://example.com/api").mock(
            return_value=Response(
                200, json={"status": "ok"}, headers={"API-Version": "2.0"}
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_deprecation_agent.discover()

        assert discovery["versioning_scheme"] == "header"

    @respx.mock
    async def test_discover_detects_openapi_spec(self, api_deprecation_agent):
        """Should detect OpenAPI spec presence."""
        respx.get("https://example.com/openapi.json").mock(
            return_value=Response(
                200,
                json={"openapi": "3.0.0", "info": {"title": "API", "version": "1.0"}},
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_deprecation_agent.discover()

        assert discovery["has_openapi"] is True

    @respx.mock
    async def test_discover_finds_deprecation_headers(self, api_deprecation_agent):
        """Should detect Deprecation and Sunset headers."""
        future_date = (datetime.utcnow() + timedelta(days=60)).strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )

        respx.get("https://example.com/api/v1").mock(
            return_value=Response(
                200,
                json={"status": "deprecated"},
                headers={"Deprecation": "true", "Sunset": future_date},
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_deprecation_agent.discover()

        assert len(api_deprecation_agent.deprecated_endpoints) == 1
        assert api_deprecation_agent.deprecated_endpoints[0]["deprecation"] == "true"
        assert api_deprecation_agent.deprecated_endpoints[0]["sunset"] == future_date

    @respx.mock
    async def test_universal_tests_skip_no_endpoints(self, api_deprecation_agent):
        """Should skip when no API endpoints found."""
        api_deprecation_agent.api_endpoints = []

        await api_deprecation_agent.run_universal_tests()

        results = api_deprecation_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP
        assert "No API endpoints detected" in results[0].details

    @respx.mock
    async def test_universal_tests_pass_with_versioning(self, api_deprecation_agent):
        """Should pass when versioning scheme detected."""
        api_deprecation_agent.api_endpoints = [{"path": "/api/v1"}]
        api_deprecation_agent.versioning_scheme = "path"

        await api_deprecation_agent.run_universal_tests()

        results = api_deprecation_agent.report.test_results
        versioning_test = next(
            (r for r in results if "Versioning Scheme" in r.name), None
        )
        assert versioning_test is not None
        assert versioning_test.verdict == TestVerdict.PASS
        assert "path-based versioning" in versioning_test.details

    @respx.mock
    async def test_universal_tests_warning_no_versioning(self, api_deprecation_agent):
        """Should warn when no versioning scheme detected."""
        api_deprecation_agent.api_endpoints = [{"path": "/api"}]
        api_deprecation_agent.versioning_scheme = None

        await api_deprecation_agent.run_universal_tests()

        results = api_deprecation_agent.report.test_results
        versioning_test = next(
            (r for r in results if "Versioning Scheme" in r.name), None
        )
        assert versioning_test is not None
        assert versioning_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_feature_tests_pass_no_deprecated(self, api_deprecation_agent):
        """Should pass when no deprecated endpoints found."""
        api_deprecation_agent.deprecated_endpoints = []

        await api_deprecation_agent.run_feature_tests()

        results = api_deprecation_agent.report.test_results
        deprecated_test = next(
            (r for r in results if "Deprecated API" in r.name), None
        )
        assert deprecated_test is not None
        assert deprecated_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_pass_future_sunset(self, api_deprecation_agent):
        """Should pass when sunset date is in the future."""
        future_date = (datetime.utcnow() + timedelta(days=60)).strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )

        api_deprecation_agent.deprecated_endpoints = [
            {"path": "/api/v1", "sunset": future_date}
        ]

        await api_deprecation_agent.run_feature_tests()

        results = api_deprecation_agent.report.test_results
        sunset_test = next((r for r in results if "Sunset Policy" in r.name), None)
        assert sunset_test is not None
        assert sunset_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_warning_imminent_sunset(self, api_deprecation_agent):
        """Should warn when sunset date is imminent."""
        imminent_date = (datetime.utcnow() + timedelta(days=15)).strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )

        api_deprecation_agent.deprecated_endpoints = [
            {"path": "/api/v1", "sunset": imminent_date}
        ]

        await api_deprecation_agent.run_feature_tests()

        results = api_deprecation_agent.report.test_results
        sunset_test = next((r for r in results if "Sunset Policy" in r.name), None)
        assert sunset_test is not None
        assert sunset_test.verdict == TestVerdict.WARNING
        assert "15 days" in sunset_test.details

    @respx.mock
    async def test_feature_tests_fail_past_sunset(self, api_deprecation_agent):
        """Should fail when endpoint is past sunset date."""
        past_date = (datetime.utcnow() - timedelta(days=30)).strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )

        api_deprecation_agent.deprecated_endpoints = [
            {"path": "/api/v1", "sunset": past_date}
        ]

        await api_deprecation_agent.run_feature_tests()

        results = api_deprecation_agent.report.test_results
        sunset_test = next((r for r in results if "Sunset Policy" in r.name), None)
        assert sunset_test is not None
        assert sunset_test.verdict == TestVerdict.FAIL
        assert "past sunset date" in sunset_test.details

    @respx.mock
    async def test_feature_tests_invalid_sunset_format(self, api_deprecation_agent):
        """Should warn when sunset header format is invalid."""
        api_deprecation_agent.deprecated_endpoints = [
            {"path": "/api/v1", "sunset": "2024-12-31"}  # Wrong format
        ]

        await api_deprecation_agent.run_feature_tests()

        results = api_deprecation_agent.report.test_results
        format_test = next((r for r in results if "Header Format" in r.name), None)
        assert format_test is not None
        assert format_test.verdict == TestVerdict.WARNING
        assert "Invalid Sunset header format" in format_test.details

    @respx.mock
    async def test_feature_tests_warning_deprecation_no_sunset(
        self, api_deprecation_agent
    ):
        """Should warn when endpoint is deprecated but has no sunset date."""
        api_deprecation_agent.deprecated_endpoints = [
            {"path": "/api/v1", "deprecation": "true", "sunset": None}
        ]

        await api_deprecation_agent.run_feature_tests()

        results = api_deprecation_agent.report.test_results
        deprecation_test = next(
            (r for r in results if "Deprecation Warning" in r.name), None
        )
        assert deprecation_test is not None
        assert deprecation_test.verdict == TestVerdict.WARNING
        assert "no Sunset date provided" in deprecation_test.details

    @respx.mock
    async def test_full_execution_flow(self, api_deprecation_agent):
        """Should execute full agent flow."""
        respx.get("https://example.com/api/v1").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        report = await api_deprecation_agent.execute()

        assert report.agent_name == "api_deprecation"
        assert report.summary["total"] >= 2  # Versioning + deprecated checks
        assert "versioning_scheme" in report.discovery_info
