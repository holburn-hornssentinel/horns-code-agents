"""Tests for configuration module."""

import pytest
from horns_agents.core.config import (
    TargetConfig,
    TargetType,
    AIConfig,
    BrowserConfig,
    ReportConfig,
    HornsConfig,
)


class TestTargetConfig:
    """Tests for TargetConfig."""

    def test_from_url_detects_local(self):
        """Should detect localhost as local target."""
        config = TargetConfig.from_url("http://localhost:3000")
        assert config.is_remote is False
        assert config.timeout == 10000  # Default timeout for local

    def test_from_url_detects_remote(self):
        """Should detect remote URL and adjust timeout."""
        config = TargetConfig.from_url("https://example.com")
        assert config.is_remote is True
        assert config.timeout == 20000  # Increased timeout for remote

    def test_from_url_127_0_0_1_is_local(self):
        """Should detect 127.0.0.1 as local."""
        config = TargetConfig.from_url("http://127.0.0.1:8080")
        assert config.is_remote is False

    def test_from_url_private_network_is_local(self):
        """Should detect private network IPs as local."""
        configs = [
            TargetConfig.from_url("http://192.168.1.100"),
            TargetConfig.from_url("http://10.0.0.50"),
            TargetConfig.from_url("http://172.16.0.10"),
        ]
        for config in configs:
            assert config.is_remote is False

    def test_explicit_is_remote_overrides_detection(self):
        """Should allow explicit is_remote override."""
        config = TargetConfig.from_url("http://localhost:3000", is_remote=True)
        assert config.is_remote is True

    def test_max_retries_validation(self):
        """Should validate max_retries is in valid range."""
        config = TargetConfig.from_url("http://localhost:3000", max_retries=5)
        assert config.max_retries == 5

        with pytest.raises(ValueError):
            TargetConfig.from_url("http://localhost:3000", max_retries=11)

        with pytest.raises(ValueError):
            TargetConfig.from_url("http://localhost:3000", max_retries=-1)

    def test_from_path_creates_path_config(self):
        """Should create path-based config with from_path()."""
        config = TargetConfig.from_path("/path/to/source")
        assert config.target_type == TargetType.PATH
        assert config.path == "/path/to/source"
        assert config.is_remote is False
        assert config.url == ""

    def test_from_path_sets_is_remote_false(self):
        """Should always set is_remote to False for path targets."""
        config = TargetConfig.from_path("/path/to/source")
        assert config.is_remote is False

    def test_target_property_returns_url_for_url_type(self):
        """Should return URL when target_type is URL."""
        config = TargetConfig.from_url("https://example.com")
        assert config.target == "https://example.com"
        assert config.target_type == TargetType.URL

    def test_target_property_returns_path_for_path_type(self):
        """Should return path when target_type is PATH."""
        config = TargetConfig.from_path("/path/to/source")
        assert config.target == "/path/to/source"
        assert config.target_type == TargetType.PATH

    def test_path_config_with_timeout_override(self):
        """Should accept custom timeout for path targets."""
        config = TargetConfig.from_path("/path/to/source", timeout=5000)
        assert config.timeout == 5000


class TestAIConfig:
    """Tests for AIConfig."""

    def test_default_values(self):
        """Should have sensible defaults."""
        config = AIConfig()
        assert config.enabled is True
        assert config.model == "gemini-2.0-flash-exp"
        assert config.cache_enabled is True
        assert config.temperature == 0.1

    def test_is_configured_with_valid_key(self):
        """Should return True when properly configured."""
        config = AIConfig(api_key="valid_api_key_123")
        assert config.is_configured is True

    def test_is_configured_without_key(self):
        """Should return False when no API key provided."""
        config = AIConfig(api_key=None)
        assert config.is_configured is False

    def test_is_configured_with_placeholder_key(self):
        """Should return False for placeholder API key."""
        config = AIConfig(api_key="your_api_key_here")
        assert config.is_configured is False

    def test_is_configured_when_disabled(self):
        """Should return False when AI is disabled."""
        config = AIConfig(enabled=False, api_key="valid_key")
        assert config.is_configured is False


class TestBrowserConfig:
    """Tests for BrowserConfig."""

    def test_default_values(self):
        """Should have sensible defaults."""
        config = BrowserConfig()
        assert config.headless is True
        assert config.timeout == 30000
        assert config.viewport_width == 1920
        assert config.viewport_height == 1080

    def test_viewport_validation(self):
        """Should validate viewport dimensions."""
        config = BrowserConfig(viewport_width=1024, viewport_height=768)
        assert config.viewport_width == 1024
        assert config.viewport_height == 768

        with pytest.raises(ValueError):
            BrowserConfig(viewport_width=700)  # Too small

        with pytest.raises(ValueError):
            BrowserConfig(viewport_height=4000)  # Too large


class TestReportConfig:
    """Tests for ReportConfig."""

    def test_default_values(self):
        """Should have sensible defaults."""
        config = ReportConfig()
        assert config.format == "json"
        assert config.output_dir == "./reports"
        assert config.include_screenshots is True

    def test_format_validation(self):
        """Should only accept valid formats."""
        config = ReportConfig(format="html")
        assert config.format == "html"

        with pytest.raises(ValueError):
            ReportConfig(format="xml")  # Invalid format


class TestHornsConfig:
    """Tests for HornsConfig (environment-based)."""

    def test_default_values(self):
        """Should have sensible defaults when no env vars set."""
        config = HornsConfig()
        assert config.ai_enabled is True
        assert config.browser_headless is True
        assert config.target_timeout == 10000

    def test_get_ai_config(self):
        """Should build AIConfig from settings."""
        config = HornsConfig(gemini_api_key="test_key", ai_enabled=True)
        ai_config = config.get_ai_config()
        assert isinstance(ai_config, AIConfig)
        assert ai_config.api_key == "test_key"
        assert ai_config.enabled is True

    def test_get_browser_config(self):
        """Should build BrowserConfig from settings."""
        config = HornsConfig(browser_headless=False, browser_timeout=60000)
        browser_config = config.get_browser_config()
        assert isinstance(browser_config, BrowserConfig)
        assert browser_config.headless is False
        assert browser_config.timeout == 60000

    def test_get_target_config(self):
        """Should build TargetConfig for URL."""
        config = HornsConfig(target_timeout=15000, target_max_retries=5)
        target_config = config.get_target_config("https://example.com")
        assert isinstance(target_config, TargetConfig)
        assert target_config.url == "https://example.com"
        assert target_config.is_remote is True
        assert target_config.max_retries == 5

    def test_get_report_config(self):
        """Should build ReportConfig from settings."""
        config = HornsConfig(report_format="html", report_output_dir="/tmp/reports")
        report_config = config.get_report_config()
        assert isinstance(report_config, ReportConfig)
        assert report_config.format == "html"
        assert report_config.output_dir == "/tmp/reports"

    def test_gemini_api_key_alias(self):
        """Should accept GEMINI_API_KEY without HORNS_ prefix."""
        # This tests the alias functionality
        config = HornsConfig(gemini_api_key="test_key")
        assert config.gemini_api_key == "test_key"

    def test_get_path_config(self):
        """Should build TargetConfig for path."""
        config = HornsConfig(target_timeout=15000, target_max_retries=5)
        target_config = config.get_path_config("/path/to/source")
        assert isinstance(target_config, TargetConfig)
        assert target_config.path == "/path/to/source"
        assert target_config.target_type == TargetType.PATH
        assert target_config.is_remote is False
        assert target_config.max_retries == 5
