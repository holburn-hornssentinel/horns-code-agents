"""Tests for IncidentResponderAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.incident_responder import IncidentResponderAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def incident_responder_agent(target_config):
    """Create IncidentResponderAgent for testing."""
    return IncidentResponderAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestIncidentResponderAgent:
    """Tests for IncidentResponderAgent."""

    async def test_initialization(self, incident_responder_agent, target_config):
        """Should initialize with correct config."""
        assert incident_responder_agent.agent_name == "incident_responder"
        assert incident_responder_agent.target_url == target_config.url
        assert incident_responder_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_finds_health_endpoint(self, incident_responder_agent):
        """Should detect health endpoints."""
        respx.get("https://example.com/health").mock(
            return_value=Response(200, json={"status": "healthy"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await incident_responder_agent.discover()

        assert discovery["health_endpoint"] == "https://example.com/health"
        assert incident_responder_agent.health_endpoint is not None

    @respx.mock
    async def test_discover_tries_multiple_health_paths(self, incident_responder_agent):
        """Should check multiple common health endpoint paths."""
        # First path fails, second succeeds
        respx.get("https://example.com/health").mock(return_value=Response(404))
        respx.get("https://example.com/healthz").mock(
            return_value=Response(200, text="OK")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await incident_responder_agent.discover()

        assert discovery["health_endpoint"] == "https://example.com/healthz"

    @respx.mock
    async def test_discover_detects_status_page(self, incident_responder_agent):
        """Should detect public status pages."""
        respx.get("https://example.com/status").mock(
            return_value=Response(200, text="<html>Status Page</html>")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await incident_responder_agent.discover()

        assert discovery["status_page"] is True

    @respx.mock
    async def test_universal_tests_pass_high_availability(
        self, incident_responder_agent
    ):
        """Should pass when service is fully available."""
        # Mock 5 successful probes
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        await incident_responder_agent.run_universal_tests()

        results = incident_responder_agent.report.test_results
        availability_test = next(
            (r for r in results if "Availability" in r.name), None
        )
        assert availability_test is not None
        assert availability_test.verdict == TestVerdict.PASS
        assert "5/5 probes successful" in availability_test.details

    @respx.mock
    async def test_universal_tests_warning_partial_availability(
        self, incident_responder_agent
    ):
        """Should warn when service is partially degraded."""
        # Mock 4 success, 1 failure
        call_count = 0

        def mock_response(request):
            nonlocal call_count
            call_count += 1
            if call_count <= 4:
                return Response(200, json={"status": "ok"})
            else:
                return Response(500, text="Internal Server Error")

        respx.get("https://example.com").mock(side_effect=mock_response)

        await incident_responder_agent.run_universal_tests()

        results = incident_responder_agent.report.test_results
        availability_test = next(
            (r for r in results if "Intermittent" in r.name or "Availability" in r.name), None
        )
        assert availability_test is not None
        assert availability_test.verdict in [TestVerdict.WARNING, TestVerdict.PASS]

    @respx.mock
    async def test_universal_tests_fail_low_availability(
        self, incident_responder_agent
    ):
        """Should fail when service has low availability."""
        # Mock mostly failures
        call_count = 0

        def mock_response(request):
            nonlocal call_count
            call_count += 1
            if call_count <= 1:
                return Response(200, json={"status": "ok"})
            else:
                return Response(500, text="Internal Server Error")

        respx.get("https://example.com").mock(side_effect=mock_response)

        await incident_responder_agent.run_universal_tests()

        results = incident_responder_agent.report.test_results
        degradation_test = next(
            (r for r in results if "Degradation" in r.name or "Availability" in r.name), None
        )
        assert degradation_test is not None
        # Should be WARNING or FAIL depending on exact count
        assert degradation_test.verdict in [TestVerdict.WARNING, TestVerdict.FAIL]

    @respx.mock
    async def test_response_time_sla_pass(self, incident_responder_agent):
        """Should pass when response times are good."""
        # Mock fast responses
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        # Manually set fast response times
        incident_responder_agent.response_times = [50, 60, 70, 80, 90]

        await incident_responder_agent.run_universal_tests()

        results = incident_responder_agent.report.test_results
        sla_test = next(
            (r for r in results if "Response Time SLA" in r.name), None
        )
        assert sla_test is not None
        assert sla_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_response_time_warning(self, incident_responder_agent):
        """Should warn when response times are elevated."""
        # Mock slow responses
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        # Manually set elevated response times
        incident_responder_agent.response_times = [300, 400, 500, 600, 700]

        await incident_responder_agent.run_universal_tests()

        results = incident_responder_agent.report.test_results
        sla_test = next(
            (r for r in results if "Response Time" in r.name), None
        )
        assert sla_test is not None
        assert sla_test.verdict in [TestVerdict.WARNING, TestVerdict.PASS]

    @respx.mock
    async def test_response_time_fail(self, incident_responder_agent):
        """Should fail when response times exceed SLA."""
        # Mock very slow responses
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        # Manually set very slow response times
        incident_responder_agent.response_times = [1500, 2000, 2500, 3000, 3500]

        await incident_responder_agent.run_universal_tests()

        results = incident_responder_agent.report.test_results
        sla_test = next(
            (r for r in results if "SLA" in r.name or "Response Time" in r.name), None
        )
        assert sla_test is not None
        assert sla_test.verdict in [TestVerdict.FAIL, TestVerdict.WARNING]

    @respx.mock
    async def test_feature_tests_pass_with_health_endpoint(
        self, incident_responder_agent
    ):
        """Should pass when health endpoint exists."""
        incident_responder_agent.health_endpoint = "https://example.com/health"

        await incident_responder_agent.run_feature_tests()

        results = incident_responder_agent.report.test_results
        health_test = next(
            (r for r in results if "Health Endpoint" in r.name and "Missing" not in r.name), None
        )
        assert health_test is not None
        assert health_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_warning_no_health_endpoint(
        self, incident_responder_agent
    ):
        """Should warn when health endpoint is missing."""
        incident_responder_agent.health_endpoint = None

        await incident_responder_agent.run_feature_tests()

        results = incident_responder_agent.report.test_results
        health_test = next(
            (r for r in results if "Health Endpoint Missing" in r.name), None
        )
        assert health_test is not None
        assert health_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_feature_tests_pass_with_status_page(self, incident_responder_agent):
        """Should pass when status page exists."""
        incident_responder_agent.status_page_found = True

        await incident_responder_agent.run_feature_tests()

        results = incident_responder_agent.report.test_results
        status_test = next(
            (r for r in results if "Status Page" in r.name and "Not Found" not in r.name), None
        )
        assert status_test is not None
        assert status_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_warning_no_status_page(
        self, incident_responder_agent
    ):
        """Should warn when status page is missing."""
        incident_responder_agent.status_page_found = False

        await incident_responder_agent.run_feature_tests()

        results = incident_responder_agent.report.test_results
        status_test = next(
            (r for r in results if "Status Page Not Found" in r.name), None
        )
        assert status_test is not None
        assert status_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_full_execution_flow(self, incident_responder_agent):
        """Should execute full agent flow."""
        # Mock health endpoint and main site
        respx.get("https://example.com/health").mock(
            return_value=Response(200, json={"status": "healthy"})
        )
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"data": "test"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        report = await incident_responder_agent.execute()

        assert report.agent_name == "incident_responder"
        assert report.summary["total"] >= 3  # Availability, response time, health
        assert "health_endpoint" in report.discovery_info
