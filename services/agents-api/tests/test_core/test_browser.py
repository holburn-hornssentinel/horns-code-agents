"""Tests for browser module."""

import pytest
from horns_agents.core.browser import BrowserManager
from horns_agents.core.config import BrowserConfig


class TestBrowserManager:
    """Tests for BrowserManager."""

    def test_initialization(self):
        """Should initialize with config."""
        config = BrowserConfig(headless=True, timeout=60000)
        manager = BrowserManager(config)

        assert manager.config == config
        assert manager._playwright is None
        assert manager._browser is None
        assert manager._context is None

    @pytest.mark.asyncio
    async def test_raises_when_used_outside_context(self):
        """Should raise error when creating page outside context manager."""
        config = BrowserConfig()
        manager = BrowserManager(config)

        with pytest.raises(RuntimeError, match="outside of context manager"):
            await manager.new_page()

    # Note: Full integration tests with real browser are run in CI
    # These unit tests focus on configuration and error handling
