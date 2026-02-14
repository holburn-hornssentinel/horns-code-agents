"""Tests for scheduler module."""

import pytest
from horns_agents.core.scheduler import AgentScheduler
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.config import HornsConfig, TargetConfig


# Mock agents for testing
class MockHTTPAgent(BaseAgent):
    """Mock HTTP agent (no browser, no filesystem)."""

    REQUIRES_BROWSER = False
    REQUIRES_FILESYSTEM = False

    def __init__(self, target_config, browser_manager=None, ai_engine=None):
        super().__init__(target_config, "mock_http", browser_manager, ai_engine)

    async def discover(self):
        return {"type": "http"}

    async def run_universal_tests(self):
        self.record("HTTP Test", TestVerdict.PASS)

    async def run_feature_tests(self):
        self.record("HTTP Feature", TestVerdict.PASS)


class MockBrowserAgent(BaseAgent):
    """Mock browser agent (requires browser)."""

    REQUIRES_BROWSER = True
    REQUIRES_FILESYSTEM = False

    def __init__(self, target_config, browser_manager=None, ai_engine=None):
        super().__init__(target_config, "mock_browser", browser_manager, ai_engine)

    async def discover(self):
        return {"type": "browser"}

    async def run_universal_tests(self):
        self.record("Browser Test", TestVerdict.PASS)

    async def run_feature_tests(self):
        self.record("Browser Feature", TestVerdict.PASS)


class MockLocalAgent(BaseAgent):
    """Mock local agent (requires filesystem)."""

    REQUIRES_BROWSER = False
    REQUIRES_FILESYSTEM = True

    def __init__(self, target_config, browser_manager=None, ai_engine=None):
        super().__init__(target_config, "mock_local", browser_manager, ai_engine)

    async def discover(self):
        return {"type": "local"}

    async def run_universal_tests(self):
        self.record("Local Test", TestVerdict.PASS)

    async def run_feature_tests(self):
        self.record("Local Feature", TestVerdict.PASS)


class TestAgentScheduler:
    """Tests for AgentScheduler."""

    def test_initialization_with_url(self):
        """Should initialize with config and URL target."""
        config = HornsConfig()
        scheduler = AgentScheduler(config, target_url="https://example.com")

        assert scheduler.config == config
        assert scheduler.target_url == "https://example.com"
        assert scheduler.target_config is not None
        assert scheduler.browser_config is not None

    def test_initialization_with_path(self):
        """Should initialize with config and path target."""
        config = HornsConfig()
        scheduler = AgentScheduler(config, target_path="/path/to/source")

        assert scheduler.config == config
        assert scheduler.target_path == "/path/to/source"
        assert scheduler.target_config is not None
        assert scheduler.target_config.path == "/path/to/source"

    @pytest.mark.asyncio
    async def test_execute_single_http_agent(self):
        """Should execute single HTTP agent."""
        config = HornsConfig()
        scheduler = AgentScheduler(config, target_url="https://example.com")

        reports = await scheduler.execute_agents([MockHTTPAgent])

        assert len(reports) == 1
        assert reports[0].agent_name == "mock_http"
        assert reports[0].summary["total"] == 2
        assert reports[0].summary["passed"] == 2

    @pytest.mark.asyncio
    async def test_three_bucket_classification(self):
        """Should classify agents into three buckets."""
        config = HornsConfig()
        scheduler = AgentScheduler(config, target_url="https://example.com")

        # Execute mix of agent types
        reports = await scheduler.execute_agents([
            MockHTTPAgent,
            MockBrowserAgent,
            MockLocalAgent,
        ])

        assert len(reports) == 3
        agent_names = [r.agent_name for r in reports]
        assert "mock_http" in agent_names
        assert "mock_browser" in agent_names
        assert "mock_local" in agent_names

    @pytest.mark.asyncio
    async def test_execute_agents_parallel(self):
        """Should execute HTTP agents in parallel."""
        config = HornsConfig()
        scheduler = AgentScheduler(config, target_url="https://example.com")

        reports = await scheduler.execute_agents_parallel([MockHTTPAgent, MockHTTPAgent])

        assert len(reports) == 2
        assert all(r.summary["passed"] == 2 for r in reports)

    @pytest.mark.asyncio
    async def test_local_agents_run_in_parallel(self):
        """Should execute local agents in parallel (no shared resources)."""
        config = HornsConfig()
        scheduler = AgentScheduler(config, target_path="/path/to/source")

        reports = await scheduler.execute_agents([MockLocalAgent, MockLocalAgent])

        assert len(reports) == 2
        assert all(r.agent_name == "mock_local" for r in reports)
