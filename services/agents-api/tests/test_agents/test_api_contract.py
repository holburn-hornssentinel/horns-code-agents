"""Tests for APIContractAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.api_contract import APIContractAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def api_contract_agent(target_config):
    """Create APIContractAgent for testing."""
    return APIContractAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestAPIContractAgent:
    """Tests for APIContractAgent."""

    async def test_initialization(self, api_contract_agent, target_config):
        """Should initialize with correct config."""
        assert api_contract_agent.agent_name == "api_contract"
        assert api_contract_agent.target_url == target_config.url
        assert api_contract_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_finds_openapi_spec(self, api_contract_agent):
        """Should discover OpenAPI spec at common locations."""
        # Mock OpenAPI spec response
        openapi_spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0.0"},
            "paths": {
                "/api/users": {"get": {"summary": "Get users"}},
                "/api/posts": {"get": {"summary": "Get posts"}},
            },
        }

        respx.get("https://example.com/openapi.json").mock(
            return_value=Response(200, json=openapi_spec)
        )

        discovery = await api_contract_agent.discover()

        assert discovery["has_openapi_spec"] is True
        assert discovery["spec_location"] == "/openapi.json"
        assert discovery["endpoints_found"] == 2
        assert api_contract_agent.spec is not None

    @respx.mock
    async def test_discover_tries_multiple_locations(self, api_contract_agent):
        """Should check multiple common spec locations."""
        # First two fail, third succeeds
        respx.get("https://example.com/openapi.json").mock(
            return_value=Response(404)
        )
        respx.get("https://example.com/swagger.json").mock(
            return_value=Response(404)
        )
        respx.get("https://example.com/api-docs").mock(
            return_value=Response(
                200,
                json={
                    "openapi": "3.0.0",
                    "info": {"title": "API", "version": "1.0"},
                    "paths": {},
                },
            )
        )

        discovery = await api_contract_agent.discover()

        assert discovery["has_openapi_spec"] is True
        assert discovery["spec_location"] == "/api-docs"

    @respx.mock
    async def test_discover_handles_no_spec_found(self, api_contract_agent):
        """Should handle case where no spec is found."""
        # Mock all spec locations as 404
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_contract_agent.discover()

        assert discovery["has_openapi_spec"] is False
        assert discovery["spec_location"] is None
        assert discovery["endpoints_found"] == 0

    @respx.mock
    async def test_discover_handles_invalid_json(self, api_contract_agent):
        """Should handle invalid JSON in spec response."""
        respx.get("https://example.com/openapi.json").mock(
            return_value=Response(200, text="not valid json")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await api_contract_agent.discover()

        assert discovery["has_openapi_spec"] is False

    @respx.mock
    async def test_universal_tests_with_spec(self, api_contract_agent):
        """Should pass when OpenAPI spec is available."""
        # Setup discovery
        api_contract_agent.report.discovery_info = {
            "has_openapi_spec": True,
            "spec_location": "/openapi.json",
            "endpoints_found": 5,
        }

        await api_contract_agent.run_universal_tests()

        results = api_contract_agent.report.test_results
        assert len(results) == 1
        assert results[0].name == "OpenAPI Spec Available"
        assert results[0].verdict == TestVerdict.PASS
        assert "/openapi.json" in results[0].details

    @respx.mock
    async def test_universal_tests_without_spec(self, api_contract_agent):
        """Should warn when OpenAPI spec is not available."""
        # Setup discovery
        api_contract_agent.report.discovery_info = {
            "has_openapi_spec": False,
            "spec_location": None,
            "endpoints_found": 0,
        }

        await api_contract_agent.run_universal_tests()

        results = api_contract_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert "No OpenAPI/Swagger spec found" in results[0].details

    @respx.mock
    async def test_feature_tests_with_endpoints(self, api_contract_agent):
        """Should test endpoints when spec is available."""
        # Setup discovery and spec
        api_contract_agent.spec = {
            "paths": {
                "/api/users": {},
                "/api/posts": {},
                "/api/comments": {},
            }
        }
        api_contract_agent.api_endpoints = ["/api/users", "/api/posts", "/api/comments"]
        api_contract_agent.report.discovery_info = {"endpoints_found": 3}

        await api_contract_agent.run_feature_tests()

        results = api_contract_agent.report.test_results
        endpoint_test = next(
            (r for r in results if r.name == "API Endpoints Documented"), None
        )
        assert endpoint_test is not None
        assert endpoint_test.verdict == TestVerdict.PASS
        assert "3 endpoints" in endpoint_test.details

    @respx.mock
    async def test_feature_tests_skipped_without_spec(self, api_contract_agent):
        """Should skip feature tests when no spec available."""
        # No spec
        api_contract_agent.spec = None
        api_contract_agent.api_endpoints = []

        await api_contract_agent.run_feature_tests()

        # Should not add any test results
        results = api_contract_agent.report.test_results
        assert len(results) == 0

    @respx.mock
    async def test_full_execution_flow(self, api_contract_agent):
        """Should execute full agent flow."""
        # Mock OpenAPI spec
        respx.get("https://example.com/openapi.json").mock(
            return_value=Response(
                200,
                json={
                    "openapi": "3.0.0",
                    "info": {"title": "API", "version": "1.0"},
                    "paths": {"/api/test": {}},
                },
            )
        )

        report = await api_contract_agent.execute()

        assert report.agent_name == "api_contract"
        assert report.summary["total"] >= 2  # At least spec + endpoints tests
        assert "has_openapi_spec" in report.discovery_info
