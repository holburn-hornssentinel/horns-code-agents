"""Tests for AI engine module."""

import pytest
from horns_agents.core.ai_engine import GeminiEngine
from horns_agents.core.config import AIConfig


class TestGeminiEngine:
    """Tests for GeminiEngine."""

    def test_initialization_without_api_key(self):
        """Should initialize even without API key."""
        config = AIConfig(api_key=None, enabled=True)
        engine = GeminiEngine(config)

        assert engine.is_available is False
        assert engine.total_cost == 0.0
        assert engine.cache == {}

    def test_initialization_with_api_key(self):
        """Should initialize with API key."""
        config = AIConfig(api_key="test_key", enabled=True)
        engine = GeminiEngine(config)

        # Note: Without real API, model might not be fully functional
        # But we can test initialization
        assert engine.config == config

    @pytest.mark.asyncio
    async def test_analyze_without_api_returns_none(self):
        """Should return None when AI not available."""
        config = AIConfig(api_key=None, enabled=False)
        engine = GeminiEngine(config)

        result = await engine.analyze("Test prompt")

        assert result is None

    def test_cache_key_generation(self):
        """Should generate consistent cache keys."""
        config = AIConfig(api_key="test")
        engine = GeminiEngine(config)

        key1 = engine._compute_cache_key("test content")
        key2 = engine._compute_cache_key("test content")
        key3 = engine._compute_cache_key("different content")

        assert key1 == key2
        assert key1 != key3
        assert len(key1) == 64  # SHA256 hex length

    def test_get_cost_summary(self):
        """Should return cost summary."""
        config = AIConfig(api_key="test")
        engine = GeminiEngine(config)
        engine.total_input_tokens = 1000
        engine.total_output_tokens = 500

        engine._update_cost()
        summary = engine.get_cost_summary()

        assert "total_cost" in summary
        assert "input_tokens" in summary
        assert "output_tokens" in summary
        assert summary["input_tokens"] == 1000
        assert summary["output_tokens"] == 500
        assert summary["total_cost"] > 0
