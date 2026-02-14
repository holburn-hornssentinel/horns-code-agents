"""Tests for PrivacyScannerAgent."""

import pytest
from unittest.mock import AsyncMock
from horns_agents.agents.privacy_scanner import PrivacyScannerAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def privacy_scanner_agent(target_config, mock_browser_manager):
    """Create PrivacyScannerAgent for testing."""
    return PrivacyScannerAgent(
        target_config=target_config,
        browser_manager=mock_browser_manager,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestPrivacyScannerAgent:
    """Tests for PrivacyScannerAgent."""

    async def test_initialization(self, privacy_scanner_agent, target_config):
        """Should initialize with correct config."""
        assert privacy_scanner_agent.agent_name == "privacy_scanner"
        assert privacy_scanner_agent.target_url == target_config.url
        assert privacy_scanner_agent.REQUIRES_BROWSER is True

    async def test_discover_detects_cookies_and_tracking(
        self, privacy_scanner_agent, mock_browser_manager
    ):
        """Should detect cookies and tracking scripts."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value=True)  # Consent banner detected
        mock_page.on = lambda event, handler: None  # Mock event handler

        # Mock cookies
        mock_context = AsyncMock()
        mock_context.cookies = AsyncMock(
            return_value=[
                {
                    "name": "_ga",
                    "value": "xxx",
                    "secure": True,
                    "httpOnly": False,
                    "sameSite": "Lax",
                },
                {
                    "name": "session",
                    "value": "yyy",
                    "secure": True,
                    "httpOnly": True,
                    "sameSite": "Strict",
                },
            ]
        )
        mock_page.context = mock_context

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await privacy_scanner_agent.discover()

        assert discovery["cookie_count"] == 2
        assert discovery["consent_banner"] is True
        mock_browser_manager.close_page.assert_called_once_with(mock_page)

    async def test_discover_handles_no_browser_manager(self):
        """Should handle missing browser manager gracefully."""
        from horns_agents.core.config import TargetConfig

        config = TargetConfig.from_url("https://example.com")
        agent = PrivacyScannerAgent(
            target_config=config, browser_manager=None, ai_engine=None
        )

        discovery = await agent.discover()

        assert discovery["cookie_count"] == 0
        assert discovery["consent_banner"] is False

    async def test_cookie_security_pass_no_cookies(self, privacy_scanner_agent):
        """Should pass when no cookies are set."""
        privacy_scanner_agent.cookies = []

        await privacy_scanner_agent.run_universal_tests()

        cookie_test = next(
            (r for r in privacy_scanner_agent.report.test_results if "Cookie" in r.name),
            None,
        )
        assert cookie_test is not None
        assert cookie_test.verdict == TestVerdict.PASS
        assert "No cookies set" in cookie_test.details

    async def test_cookie_security_pass_secure_cookies(self, privacy_scanner_agent):
        """Should pass when all cookies are secure."""
        privacy_scanner_agent.cookies = [
            {
                "name": "session",
                "secure": True,
                "httpOnly": True,
                "sameSite": "Strict",
            },
            {"name": "csrf", "secure": True, "httpOnly": True, "sameSite": "Lax"},
        ]

        await privacy_scanner_agent.run_universal_tests()

        cookie_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Cookie Security Flags" in r.name
            ),
            None,
        )
        assert cookie_test is not None
        assert cookie_test.verdict == TestVerdict.PASS
        assert "All 2 cookies have proper security flags" in cookie_test.details

    async def test_cookie_security_fail_insecure_cookies(self, privacy_scanner_agent):
        """Should fail when cookies have security issues."""
        privacy_scanner_agent.cookies = [
            {
                "name": "tracking",
                "secure": False,  # Missing Secure
                "httpOnly": False,  # Missing HttpOnly
                "sameSite": None,  # Weak SameSite
            },
            {
                "name": "session",
                "secure": True,
                "httpOnly": False,  # Missing HttpOnly
                "sameSite": "None",  # Weak SameSite
            },
        ]

        await privacy_scanner_agent.run_universal_tests()

        cookie_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Cookie Security Flags" in r.name
            ),
            None,
        )
        assert cookie_test is not None
        assert cookie_test.verdict == TestVerdict.FAIL
        assert "2/2 cookies with security issues" in cookie_test.details
        assert cookie_test.metadata.get("severity") == "high"

    async def test_third_party_tracking_pass(self, privacy_scanner_agent):
        """Should pass when no tracking detected."""
        privacy_scanner_agent.third_party_requests = []

        await privacy_scanner_agent.run_universal_tests()

        tracking_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Third-Party Tracking" in r.name
            ),
            None,
        )
        assert tracking_test is not None
        assert tracking_test.verdict == TestVerdict.PASS

    async def test_third_party_tracking_warning(self, privacy_scanner_agent):
        """Should warn when few trackers detected."""
        privacy_scanner_agent.third_party_requests = [
            "https://google-analytics.com/ga.js",
            "https://google-analytics.com/collect",
        ]

        await privacy_scanner_agent.run_universal_tests()

        tracking_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Third-Party Tracking" in r.name
            ),
            None,
        )
        assert tracking_test is not None
        assert tracking_test.verdict == TestVerdict.WARNING

    async def test_third_party_tracking_fail(self, privacy_scanner_agent):
        """Should fail when many trackers detected."""
        privacy_scanner_agent.third_party_requests = [
            "https://google-analytics.com/ga.js",
            "https://facebook.com/pixel",
            "https://doubleclick.net/ad",
            "https://hotjar.com/track",
            "https://mixpanel.com/event",
        ]

        await privacy_scanner_agent.run_universal_tests()

        tracking_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Third-Party Tracking" in r.name
            ),
            None,
        )
        assert tracking_test is not None
        assert tracking_test.verdict == TestVerdict.FAIL
        assert "significant privacy impact" in tracking_test.details

    async def test_consent_banner_pass(self, privacy_scanner_agent):
        """Should pass when consent banner is present."""
        privacy_scanner_agent.cookies = [{"name": "session"}]
        privacy_scanner_agent.consent_banner_detected = True

        await privacy_scanner_agent.run_feature_tests()

        consent_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Consent Banner" in r.name
            ),
            None,
        )
        assert consent_test is not None
        assert consent_test.verdict == TestVerdict.PASS

    async def test_consent_banner_warning(self, privacy_scanner_agent):
        """Should warn when cookies are set without consent banner."""
        privacy_scanner_agent.cookies = [{"name": "tracking"}, {"name": "_ga"}]
        privacy_scanner_agent.consent_banner_detected = False

        await privacy_scanner_agent.run_feature_tests()

        consent_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Consent Banner" in r.name
            ),
            None,
        )
        assert consent_test is not None
        assert consent_test.verdict == TestVerdict.WARNING
        assert "2 cookies set without visible consent banner" in consent_test.details

    async def test_consent_banner_not_tested_without_cookies(
        self, privacy_scanner_agent
    ):
        """Should not test consent banner when no cookies are set."""
        privacy_scanner_agent.cookies = []
        privacy_scanner_agent.consent_banner_detected = False

        await privacy_scanner_agent.run_feature_tests()

        consent_test = next(
            (
                r
                for r in privacy_scanner_agent.report.test_results
                if "Consent Banner" in r.name
            ),
            None,
        )
        assert consent_test is None  # Test not run

    async def test_full_execution_flow(
        self, privacy_scanner_agent, mock_browser_manager
    ):
        """Should execute full agent flow."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value=True)
        mock_page.on = lambda event, handler: None

        mock_context = AsyncMock()
        mock_context.cookies = AsyncMock(
            return_value=[
                {
                    "name": "session",
                    "secure": True,
                    "httpOnly": True,
                    "sameSite": "Strict",
                }
            ]
        )
        mock_page.context = mock_context

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        report = await privacy_scanner_agent.execute()

        assert report.agent_name == "privacy_scanner"
        assert report.summary["total"] >= 3  # Cookie + tracking + consent
        assert "cookie_count" in report.discovery_info

    async def test_page_cleanup_on_exception(
        self, privacy_scanner_agent, mock_browser_manager
    ):
        """Should clean up page even if exception occurs."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=Exception("Navigation failed"))
        mock_page.on = lambda event, handler: None

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        # Should not crash
        discovery = await privacy_scanner_agent.discover()

        # Page should still be closed
        mock_browser_manager.close_page.assert_called_once_with(mock_page)
