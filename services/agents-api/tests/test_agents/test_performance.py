"""Tests for PerformanceAgent."""

import pytest
from unittest.mock import AsyncMock
from horns_agents.agents.performance import PerformanceAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def performance_agent(target_config, mock_browser_manager):
    """Create PerformanceAgent for testing."""
    return PerformanceAgent(
        target_config=target_config,
        browser_manager=mock_browser_manager,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestPerformanceAgent:
    """Tests for PerformanceAgent."""

    async def test_initialization(self, performance_agent, target_config):
        """Should initialize with correct config."""
        assert performance_agent.agent_name == "performance"
        assert performance_agent.target_url == target_config.url
        assert performance_agent.REQUIRES_BROWSER is True

    async def test_discover_measures_metrics(
        self, performance_agent, mock_browser_manager
    ):
        """Should measure performance metrics."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()

        # Mock performance metrics
        mock_page.evaluate.side_effect = [
            {  # Performance metrics
                "ttfb": 150.5,
                "domContentLoaded": 800.2,
                "loadComplete": 1500.3,
            },
            1200.0,  # FCP
        ]

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await performance_agent.discover()

        assert discovery["load_time_ms"] > 0
        assert "metrics" in discovery
        assert discovery["metrics"]["ttfb"] == 150.5
        assert discovery["metrics"]["fcp"] == 1200.0
        mock_page.goto.assert_called_once()
        mock_browser_manager.close_page.assert_called_once_with(mock_page)

    async def test_discover_handles_no_browser_manager(self):
        """Should handle missing browser manager gracefully."""
        from horns_agents.core.config import TargetConfig

        config = TargetConfig.from_url("https://example.com")
        agent = PerformanceAgent(
            target_config=config, browser_manager=None, ai_engine=None
        )

        discovery = await agent.discover()

        assert discovery["load_time_ms"] == 0

    async def test_page_load_time_pass(self, performance_agent):
        """Should pass when page loads quickly."""
        performance_agent.report.discovery_info = {"load_time_ms": 2000}

        await performance_agent.run_universal_tests()

        load_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "Page Load Time" in r.name
            ),
            None,
        )
        assert load_test is not None
        assert load_test.verdict == TestVerdict.PASS
        assert "2000ms" in load_test.details

    async def test_page_load_time_warning(self, performance_agent):
        """Should warn when page loads slowly."""
        performance_agent.report.discovery_info = {"load_time_ms": 4000}

        await performance_agent.run_universal_tests()

        load_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "Page Load Time" in r.name
            ),
            None,
        )
        assert load_test is not None
        assert load_test.verdict == TestVerdict.WARNING
        assert "slow" in load_test.details.lower()

    async def test_page_load_time_fail(self, performance_agent):
        """Should fail when page loads very slowly."""
        performance_agent.report.discovery_info = {"load_time_ms": 6000}

        await performance_agent.run_universal_tests()

        load_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "Page Load Time" in r.name
            ),
            None,
        )
        assert load_test is not None
        assert load_test.verdict == TestVerdict.FAIL
        assert "very slow" in load_test.details.lower()

    async def test_ttfb_pass(self, performance_agent):
        """Should pass when TTFB is good."""
        performance_agent.metrics = {"ttfb": 500}  # Good TTFB

        await performance_agent.run_universal_tests()

        ttfb_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "TTFB" in r.name
            ),
            None,
        )
        assert ttfb_test is not None
        assert ttfb_test.verdict == TestVerdict.PASS
        assert "good" in ttfb_test.details

    async def test_ttfb_warning(self, performance_agent):
        """Should warn when TTFB needs improvement."""
        performance_agent.metrics = {"ttfb": 1200}  # Needs improvement

        await performance_agent.run_universal_tests()

        ttfb_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "TTFB" in r.name
            ),
            None,
        )
        assert ttfb_test is not None
        assert ttfb_test.verdict == TestVerdict.WARNING
        assert "needs improvement" in ttfb_test.details

    async def test_ttfb_fail(self, performance_agent):
        """Should fail when TTFB is poor."""
        performance_agent.metrics = {"ttfb": 2500}  # Poor TTFB

        await performance_agent.run_universal_tests()

        ttfb_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "TTFB" in r.name
            ),
            None,
        )
        assert ttfb_test is not None
        assert ttfb_test.verdict == TestVerdict.FAIL
        assert "poor" in ttfb_test.details

    async def test_ttfb_skip_when_unavailable(self, performance_agent):
        """Should skip TTFB test when metric unavailable."""
        performance_agent.metrics = {}  # No TTFB

        await performance_agent.run_universal_tests()

        ttfb_test = next(
            (
                r
                for r in performance_agent.report.test_results
                if "TTFB" in r.name
            ),
            None,
        )
        assert ttfb_test is not None
        assert ttfb_test.verdict == TestVerdict.SKIP

    async def test_fcp_pass(self, performance_agent):
        """Should pass when FCP is good."""
        performance_agent.metrics = {"fcp": 1500}

        await performance_agent.run_universal_tests()

        fcp_test = next(
            (r for r in performance_agent.report.test_results if "FCP" in r.name), None
        )
        assert fcp_test is not None
        assert fcp_test.verdict == TestVerdict.PASS

    async def test_fcp_warning(self, performance_agent):
        """Should warn when FCP needs improvement."""
        performance_agent.metrics = {"fcp": 2500}

        await performance_agent.run_universal_tests()

        fcp_test = next(
            (r for r in performance_agent.report.test_results if "FCP" in r.name), None
        )
        assert fcp_test is not None
        assert fcp_test.verdict == TestVerdict.WARNING

    async def test_fcp_fail(self, performance_agent):
        """Should fail when FCP is poor."""
        performance_agent.metrics = {"fcp": 4000}

        await performance_agent.run_universal_tests()

        fcp_test = next(
            (r for r in performance_agent.report.test_results if "FCP" in r.name), None
        )
        assert fcp_test is not None
        assert fcp_test.verdict == TestVerdict.FAIL

    async def test_fcp_not_run_when_unavailable(self, performance_agent):
        """Should not test FCP when metric unavailable."""
        performance_agent.metrics = {}  # No FCP
        performance_agent.report.discovery_info = {"load_time_ms": 2000}

        await performance_agent.run_universal_tests()

        fcp_test = next(
            (r for r in performance_agent.report.test_results if "FCP" in r.name), None
        )
        assert fcp_test is None  # FCP test not run

    async def test_full_execution_flow(self, performance_agent, mock_browser_manager):
        """Should execute full agent flow."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate.side_effect = [
            {"ttfb": 500, "domContentLoaded": 1000, "loadComplete": 2000},
            1200.0,  # FCP
        ]

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        report = await performance_agent.execute()

        assert report.agent_name == "performance"
        assert report.summary["total"] >= 2  # Load time + TTFB minimum
        assert "metrics" in report.discovery_info

    async def test_page_cleanup_on_exception(
        self, performance_agent, mock_browser_manager
    ):
        """Should clean up page even if exception occurs."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=Exception("Navigation failed"))

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        # Should not crash
        discovery = await performance_agent.discover()

        # Page should still be closed
        mock_browser_manager.close_page.assert_called_once_with(mock_page)
