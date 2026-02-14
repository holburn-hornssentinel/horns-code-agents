"""Tests for AccessibilityAgent."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from horns_agents.agents.accessibility import AccessibilityAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def accessibility_agent(target_config, mock_browser_manager):
    """Create AccessibilityAgent for testing."""
    return AccessibilityAgent(
        target_config=target_config,
        browser_manager=mock_browser_manager,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestAccessibilityAgent:
    """Tests for AccessibilityAgent."""

    async def test_initialization(self, accessibility_agent, target_config):
        """Should initialize with correct config."""
        assert accessibility_agent.agent_name == "accessibility"
        assert accessibility_agent.target_url == target_config.url
        assert accessibility_agent.REQUIRES_BROWSER is True

    async def test_discover_injects_axe_and_scans(
        self, accessibility_agent, mock_browser_manager
    ):
        """Should inject axe-core and scan for issues."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock()

        # First evaluate call: images without alt
        # Second evaluate call: unlabeled buttons
        mock_page.evaluate.side_effect = [2, 1]

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await accessibility_agent.discover()

        assert discovery["axe_injected"] is True
        assert "issues" in discovery
        assert discovery["issues"]["images_without_alt"] == 2
        assert discovery["issues"]["unlabeled_buttons"] == 1
        mock_page.goto.assert_called_once()
        mock_browser_manager.close_page.assert_called_once_with(mock_page)

    async def test_discover_handles_no_browser_manager(self):
        """Should handle missing browser manager gracefully."""
        from horns_agents.core.config import TargetConfig

        config = TargetConfig.from_url("https://example.com")
        agent = AccessibilityAgent(
            target_config=config, browser_manager=None, ai_engine=None
        )

        discovery = await agent.discover()

        assert discovery["axe_injected"] is False

    async def test_images_alt_text_pass(self, accessibility_agent):
        """Should pass when all images have alt text."""
        accessibility_agent.report.discovery_info = {
            "issues": {"images_without_alt": 0, "unlabeled_buttons": 0}
        }

        await accessibility_agent.run_universal_tests()

        alt_test = next(
            (r for r in accessibility_agent.report.test_results if "Alt Text" in r.name),
            None,
        )
        assert alt_test is not None
        assert alt_test.verdict == TestVerdict.PASS
        assert "All images have alt" in alt_test.details

    async def test_images_alt_text_warning(self, accessibility_agent):
        """Should warn when few images missing alt text."""
        accessibility_agent.report.discovery_info = {
            "issues": {"images_without_alt": 2, "unlabeled_buttons": 0}
        }

        await accessibility_agent.run_universal_tests()

        alt_test = next(
            (r for r in accessibility_agent.report.test_results if "Alt Text" in r.name),
            None,
        )
        assert alt_test is not None
        assert alt_test.verdict == TestVerdict.WARNING
        assert "2 images missing" in alt_test.details

    async def test_images_alt_text_fail(self, accessibility_agent):
        """Should fail when many images missing alt text."""
        accessibility_agent.report.discovery_info = {
            "issues": {"images_without_alt": 10, "unlabeled_buttons": 0}
        }

        await accessibility_agent.run_universal_tests()

        alt_test = next(
            (r for r in accessibility_agent.report.test_results if "Alt Text" in r.name),
            None,
        )
        assert alt_test is not None
        assert alt_test.verdict == TestVerdict.FAIL
        assert "10 images missing" in alt_test.details
        assert "WCAG 2.1" in alt_test.details

    async def test_button_labels_pass(self, accessibility_agent):
        """Should pass when all buttons have labels."""
        accessibility_agent.report.discovery_info = {
            "issues": {"images_without_alt": 0, "unlabeled_buttons": 0}
        }

        await accessibility_agent.run_universal_tests()

        button_test = next(
            (
                r
                for r in accessibility_agent.report.test_results
                if "Buttons Have Labels" in r.name
            ),
            None,
        )
        assert button_test is not None
        assert button_test.verdict == TestVerdict.PASS

    async def test_button_labels_fail(self, accessibility_agent):
        """Should fail when buttons missing labels."""
        accessibility_agent.report.discovery_info = {
            "issues": {"images_without_alt": 0, "unlabeled_buttons": 5}
        }

        await accessibility_agent.run_universal_tests()

        button_test = next(
            (
                r
                for r in accessibility_agent.report.test_results
                if "Buttons Have Labels" in r.name
            ),
            None,
        )
        assert button_test is not None
        assert button_test.verdict == TestVerdict.FAIL
        assert "5 buttons missing" in button_test.details
        assert "WCAG 2.1" in button_test.details

    async def test_full_execution_flow(
        self, accessibility_agent, mock_browser_manager
    ):
        """Should execute full agent flow."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(side_effect=[0, 0])  # No issues

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        report = await accessibility_agent.execute()

        assert report.agent_name == "accessibility"
        assert report.summary["total"] >= 2  # Alt text + button labels
        assert "issues" in report.discovery_info

    async def test_page_cleanup_on_exception(
        self, accessibility_agent, mock_browser_manager
    ):
        """Should clean up page even if exception occurs."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=Exception("Navigation failed"))

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        # Should not crash
        discovery = await accessibility_agent.discover()

        # Page should still be closed
        mock_browser_manager.close_page.assert_called_once_with(mock_page)
