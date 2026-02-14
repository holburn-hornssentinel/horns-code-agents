"""Tests for AIValidatorAgent."""

import pytest
from unittest.mock import AsyncMock
from horns_agents.agents.ai_validator import AIValidatorAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def ai_validator_agent(target_config, mock_browser_manager):
    """Create AIValidatorAgent for testing."""
    return AIValidatorAgent(
        target_config=target_config,
        browser_manager=mock_browser_manager,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestAIValidatorAgent:
    """Tests for AIValidatorAgent."""

    async def test_initialization(self, ai_validator_agent, target_config):
        """Should initialize with correct config."""
        assert ai_validator_agent.agent_name == "ai_validator"
        assert ai_validator_agent.target_url == target_config.url
        assert ai_validator_agent.REQUIRES_BROWSER is True

    async def test_discover_detects_ai_features(
        self, ai_validator_agent, mock_browser_manager
    ):
        """Should detect AI features in page content."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(
            return_value="this page has a chatbot powered by ai and gpt recommendations"
        )
        mock_page.query_selector = AsyncMock(return_value=None)

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await ai_validator_agent.discover()

        assert len(discovery["ai_features"]) > 0
        assert "chatbot" in discovery["ai_features"]
        assert "gpt" in discovery["ai_features"]
        assert discovery["has_chatbot"] is True
        assert discovery["has_recommendations"] is True
        mock_browser_manager.close_page.assert_called_once_with(mock_page)

    async def test_discover_detects_chatbot_ui(
        self, ai_validator_agent, mock_browser_manager
    ):
        """Should detect chatbot UI elements."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value="normal page content")

        # Mock chatbot element found
        mock_element = AsyncMock()
        mock_page.query_selector = AsyncMock(return_value=mock_element)

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await ai_validator_agent.discover()

        assert discovery["has_chatbot"] is True
        assert "chatbot_ui" in discovery["ai_features"]

    async def test_discover_finds_no_ai_features(
        self, ai_validator_agent, mock_browser_manager
    ):
        """Should detect when no AI features are present."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(
            return_value="this is a normal static website"
        )
        mock_page.query_selector = AsyncMock(return_value=None)

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await ai_validator_agent.discover()

        assert len(discovery["ai_features"]) == 0
        assert discovery["has_chatbot"] is False
        assert discovery["has_recommendations"] is False

    async def test_discover_handles_no_browser_manager(self):
        """Should handle missing browser manager gracefully."""
        from horns_agents.core.config import TargetConfig

        config = TargetConfig.from_url("https://example.com")
        agent = AIValidatorAgent(
            target_config=config, browser_manager=None, ai_engine=None
        )

        discovery = await agent.discover()

        assert len(discovery["ai_features"]) == 0

    async def test_universal_tests_skip_no_ai_features(self, ai_validator_agent):
        """Should skip when no AI features detected."""
        ai_validator_agent.ai_features_found = []

        await ai_validator_agent.run_universal_tests()

        results = ai_validator_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP
        assert "No AI-powered features detected" in results[0].details

    async def test_universal_tests_pass_with_ai_features(self, ai_validator_agent):
        """Should pass when AI features are detected."""
        ai_validator_agent.ai_features_found = ["chatbot", "gpt", "recommendation"]

        await ai_validator_agent.run_universal_tests()

        results = ai_validator_agent.report.test_results
        detection_test = next(
            (r for r in results if "AI Features Detected" in r.name), None
        )
        assert detection_test is not None
        assert detection_test.verdict == TestVerdict.PASS
        assert "3 AI feature indicator(s)" in detection_test.details

    async def test_feature_tests_skip_prompt_injection(self, ai_validator_agent):
        """Should skip prompt injection testing (requires manual setup)."""
        ai_validator_agent.ai_features_found = ["chatbot"]

        await ai_validator_agent.run_feature_tests()

        results = ai_validator_agent.report.test_results
        injection_test = next(
            (r for r in results if "Prompt Injection" in r.name), None
        )
        assert injection_test is not None
        assert injection_test.verdict == TestVerdict.SKIP

    async def test_feature_tests_skip_no_ai_features(self, ai_validator_agent):
        """Should skip feature tests when no AI features found."""
        ai_validator_agent.ai_features_found = []

        await ai_validator_agent.run_feature_tests()

        # Should not add any results
        results = ai_validator_agent.report.test_results
        assert len(results) == 0

    async def test_feature_tests_with_ai_engine(self, ai_validator_agent):
        """Should skip AI quality analysis (placeholder)."""
        from unittest.mock import MagicMock

        ai_validator_agent.ai_features_found = ["chatbot"]
        ai_validator_agent.ai_engine = MagicMock()

        await ai_validator_agent.run_feature_tests()

        results = ai_validator_agent.report.test_results
        quality_test = next(
            (r for r in results if "AI Output Quality" in r.name), None
        )
        assert quality_test is not None
        assert quality_test.verdict == TestVerdict.SKIP

    async def test_full_execution_flow(self, ai_validator_agent, mock_browser_manager):
        """Should execute full agent flow."""
        # Mock page with AI features
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(
            return_value="powered by claude ai chatbot"
        )
        mock_page.query_selector = AsyncMock(return_value=None)

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        report = await ai_validator_agent.execute()

        assert report.agent_name == "ai_validator"
        assert report.summary["total"] >= 1  # At least detection test
        assert "ai_features" in report.discovery_info

    async def test_full_execution_flow_no_ai(
        self, ai_validator_agent, mock_browser_manager
    ):
        """Should execute full flow when no AI features found."""
        # Mock page without AI features
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value="regular website content")
        mock_page.query_selector = AsyncMock(return_value=None)

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        report = await ai_validator_agent.execute()

        assert report.agent_name == "ai_validator"
        assert report.summary["total"] >= 1
        # Should have skip test for no AI features
        skip_test = next(
            (r for r in report.test_results if r.verdict == TestVerdict.SKIP), None
        )
        assert skip_test is not None

    async def test_page_cleanup_on_exception(
        self, ai_validator_agent, mock_browser_manager
    ):
        """Should clean up page even if exception occurs."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=Exception("Navigation failed"))

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        # Should not crash
        discovery = await ai_validator_agent.discover()

        # Page should still be closed
        mock_browser_manager.close_page.assert_called_once_with(mock_page)

    async def test_detects_multiple_ai_indicators(
        self, ai_validator_agent, mock_browser_manager
    ):
        """Should detect multiple different AI indicators."""
        # Mock page with various AI terms
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(
            return_value="our assistant uses gemini and claude llm with ai-powered recommendations"
        )
        mock_page.query_selector = AsyncMock(return_value=None)

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await ai_validator_agent.discover()

        # Should detect multiple indicators
        assert len(discovery["ai_features"]) >= 4
        assert "assistant" in discovery["ai_features"]
        assert "gemini" in discovery["ai_features"]
        assert "claude" in discovery["ai_features"]
        assert "ai-powered" in discovery["ai_features"]
