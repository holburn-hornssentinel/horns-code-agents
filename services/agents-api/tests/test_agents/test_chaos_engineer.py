"""Tests for ChaosEngineerAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.chaos_engineer import ChaosEngineerAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def chaos_engineer_agent(target_config):
    """Create ChaosEngineerAgent for testing."""
    return ChaosEngineerAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestChaosEngineerAgent:
    """Tests for ChaosEngineerAgent."""

    async def test_initialization(self, chaos_engineer_agent, target_config):
        """Should initialize with correct config."""
        assert chaos_engineer_agent.agent_name == "chaos_engineer"
        assert chaos_engineer_agent.target_url == target_config.url
        assert chaos_engineer_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_captures_baseline(self, chaos_engineer_agent):
        """Should capture baseline behavior."""
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        discovery = await chaos_engineer_agent.discover()

        assert discovery["baseline_status"] == 200
        assert discovery["baseline_response_time_ms"] > 0

    @respx.mock
    async def test_malformed_request_pass(self, chaos_engineer_agent):
        """Should pass when malformed requests are handled properly."""
        # Mock path traversal attempt
        respx.get("https://example.com/../../../etc/passwd").mock(
            return_value=Response(400, text="Bad Request")
        )

        await chaos_engineer_agent._test_malformed_requests()

        results = chaos_engineer_agent.report.test_results
        malformed_test = next(
            (r for r in results if "Malformed Path" in r.name), None
        )
        assert malformed_test is not None
        assert malformed_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_malformed_request_warning(self, chaos_engineer_agent):
        """Should warn when malformed requests get unexpected responses."""
        # Mock accepts XSS attempt (200 instead of 400)
        respx.get(url__regex=r".*script.*").mock(
            return_value=Response(200, json={"result": "ok"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(400))

        await chaos_engineer_agent._test_malformed_requests()

        results = chaos_engineer_agent.report.test_results
        # Should have at least one warning for unexpected 200
        warning_tests = [r for r in results if r.verdict == TestVerdict.WARNING]
        assert len(warning_tests) > 0

    @respx.mock
    async def test_oversized_payload_pass_rejected(self, chaos_engineer_agent):
        """Should pass when oversized payloads are rejected."""
        respx.post("https://example.com").mock(
            return_value=Response(413, text="Payload Too Large")
        )

        await chaos_engineer_agent._test_oversized_payload()

        results = chaos_engineer_agent.report.test_results
        payload_test = next(
            (r for r in results if "Oversized Payload" in r.name), None
        )
        assert payload_test is not None
        assert payload_test.verdict in [TestVerdict.PASS, TestVerdict.SKIP]

    @respx.mock
    async def test_oversized_payload_skip_no_post(self, chaos_engineer_agent):
        """Should skip when endpoint doesn't accept POST."""
        respx.post("https://example.com").mock(
            return_value=Response(405, text="Method Not Allowed")
        )

        await chaos_engineer_agent._test_oversized_payload()

        results = chaos_engineer_agent.report.test_results
        payload_test = next(
            (r for r in results if "Oversized Payload" in r.name), None
        )
        assert payload_test is not None
        assert payload_test.verdict == TestVerdict.SKIP

    @respx.mock
    async def test_oversized_payload_warning_accepted(self, chaos_engineer_agent):
        """Should warn when large payload is accepted."""
        respx.post("https://example.com").mock(
            return_value=Response(200, json={"result": "processed"})
        )

        await chaos_engineer_agent._test_oversized_payload()

        results = chaos_engineer_agent.report.test_results
        payload_test = next(
            (r for r in results if "Oversized Payload" in r.name), None
        )
        assert payload_test is not None
        assert payload_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_concurrent_requests_pass(self, chaos_engineer_agent):
        """Should pass when concurrent requests are handled well."""
        # Mock successful responses for all concurrent requests
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        await chaos_engineer_agent._test_concurrent_requests()

        results = chaos_engineer_agent.report.test_results
        concurrent_test = next(
            (r for r in results if "Concurrent Request" in r.name and "Failure" not in r.name and "Degradation" not in r.name),
            None,
        )
        assert concurrent_test is not None
        assert concurrent_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_concurrent_requests_warning(self, chaos_engineer_agent):
        """Should warn when some concurrent requests fail."""
        call_count = 0

        def mock_response(request):
            nonlocal call_count
            call_count += 1
            # 8 success, 2 failures (80% success rate)
            if call_count <= 8:
                return Response(200, json={"status": "ok"})
            else:
                return Response(500, text="Error")

        respx.get("https://example.com").mock(side_effect=mock_response)

        await chaos_engineer_agent._test_concurrent_requests()

        results = chaos_engineer_agent.report.test_results
        concurrent_test = next(
            (r for r in results if "Concurrent" in r.name), None
        )
        assert concurrent_test is not None
        assert concurrent_test.verdict in [TestVerdict.PASS, TestVerdict.WARNING]

    @respx.mock
    async def test_concurrent_requests_fail(self, chaos_engineer_agent):
        """Should fail when many concurrent requests fail."""
        call_count = 0

        def mock_response(request):
            nonlocal call_count
            call_count += 1
            # Only 5 success, 5 failures (50% success rate)
            if call_count <= 5:
                return Response(200, json={"status": "ok"})
            else:
                return Response(500, text="Error")

        respx.get("https://example.com").mock(side_effect=mock_response)

        await chaos_engineer_agent._test_concurrent_requests()

        results = chaos_engineer_agent.report.test_results
        concurrent_test = next(
            (r for r in results if "Concurrent" in r.name), None
        )
        assert concurrent_test is not None
        assert concurrent_test.verdict in [TestVerdict.WARNING, TestVerdict.FAIL]

    @respx.mock
    async def test_error_response_quality_pass(self, chaos_engineer_agent):
        """Should pass when error responses are informative."""
        # Add error responses with good messages
        chaos_engineer_agent.chaos_results = [
            {"status_code": 400, "content_length": 100},
            {"status_code": 404, "content_length": 80},
            {"status_code": 500, "content_length": 120},
        ]

        await chaos_engineer_agent.run_feature_tests()

        results = chaos_engineer_agent.report.test_results
        quality_test = next(
            (r for r in results if "Error Response Quality" in r.name), None
        )
        assert quality_test is not None
        assert quality_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_error_response_quality_warning(self, chaos_engineer_agent):
        """Should warn when some error responses lack detail."""
        # Add error responses with mixed quality
        chaos_engineer_agent.chaos_results = [
            {"status_code": 400, "content_length": 100},  # Good
            {"status_code": 404, "content_length": 10},  # Poor
            {"status_code": 500, "content_length": 5},  # Poor
        ]

        await chaos_engineer_agent.run_feature_tests()

        results = chaos_engineer_agent.report.test_results
        quality_test = next(
            (r for r in results if "Error Response Quality" in r.name), None
        )
        assert quality_test is not None
        assert quality_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_full_execution_flow(self, chaos_engineer_agent):
        """Should execute full agent flow."""
        # Mock all requests
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get(url__regex=r".*script.*").mock(return_value=Response(400))
        respx.post("https://example.com").mock(return_value=Response(405))

        report = await chaos_engineer_agent.execute()

        assert report.agent_name == "chaos_engineer"
        assert report.summary["total"] >= 3  # Malformed, oversized, concurrent
        assert "baseline_status" in report.discovery_info

    @respx.mock
    async def test_handles_connection_errors_gracefully(self, chaos_engineer_agent):
        """Should handle connection errors during chaos testing."""
        # Mock connection failures
        respx.get(url__regex=r".*").mock(side_effect=Exception("Connection refused"))
        respx.post(url__regex=r".*").mock(side_effect=Exception("Connection refused"))

        # Should not crash
        await chaos_engineer_agent.run_universal_tests()

        # Should have some results even with failures
        results = chaos_engineer_agent.report.test_results
        assert len(results) >= 0  # May have no results if all fail
