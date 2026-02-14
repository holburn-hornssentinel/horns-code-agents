"""Configuration module for Horns Agent Framework.

Uses Pydantic Settings for environment variable loading and validation.
"""

from enum import Enum
from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class TargetType(str, Enum):
    """Type of target being scanned."""

    URL = "url"
    PATH = "path"


class TargetConfig(BaseModel):
    """Target configuration supporting both URL and path targets."""

    url: str = ""
    path: Optional[str] = None
    target_type: TargetType = TargetType.URL
    is_remote: Optional[bool] = None
    timeout: int = Field(default=10000, description="Request timeout in milliseconds")
    max_retries: int = Field(default=3, ge=0, le=10)

    @model_validator(mode="after")
    def detect_and_adjust(self) -> "TargetConfig":
        """Auto-detect remote and adjust timeout if needed."""
        # For URL targets, auto-detect is_remote if not explicitly set
        if self.target_type == TargetType.URL and self.is_remote is None:
            local_hosts = ["localhost", "127.0.0.1", "192.168", "10.0", "172.16"]
            self.is_remote = not any(host in self.url for host in local_hosts)

        # For path targets, always local
        if self.target_type == TargetType.PATH:
            self.is_remote = False

        # Adjust timeout for remote targets
        if self.is_remote and self.timeout < 20000:
            self.timeout = 20000

        return self

    @classmethod
    def from_url(cls, url: str, **kwargs) -> "TargetConfig":
        """Create config from URL with auto-detection."""
        return cls(url=url, target_type=TargetType.URL, **kwargs)

    @classmethod
    def from_path(cls, path: str, **kwargs) -> "TargetConfig":
        """Create config from local file path."""
        return cls(path=path, target_type=TargetType.PATH, is_remote=False, **kwargs)

    @property
    def target(self) -> str:
        """Effective target string (URL or path)."""
        return self.path if self.target_type == TargetType.PATH else self.url


class AIConfig(BaseModel):
    """AI engine configuration (supports Gemini 2.0/3.0 models)."""

    enabled: bool = Field(default=True, description="Enable AI-powered analysis")
    api_key: Optional[str] = Field(default=None, description="Gemini API key")
    model: str = Field(
        default="gemini-2.0-flash-exp",
        description="Gemini model ID (gemini-3-flash, gemini-3-pro, etc.)",
    )
    cache_enabled: bool = Field(default=True, description="Enable content-hash caching")
    max_batch_size: int = Field(default=10, ge=1, le=100)
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)

    @property
    def is_configured(self) -> bool:
        """Check if AI is properly configured."""
        return (
            self.enabled
            and self.api_key is not None
            and not self.api_key.startswith("your_")
        )


class BrowserConfig(BaseModel):
    """Browser automation configuration."""

    headless: bool = Field(default=True, description="Run browser in headless mode")
    timeout: int = Field(default=30000, description="Browser operation timeout (ms)")
    navigation_timeout: int = Field(
        default=30000, description="Page navigation timeout (ms)"
    )
    viewport_width: int = Field(default=1920, ge=800, le=3840)
    viewport_height: int = Field(default=1080, ge=600, le=2160)
    user_agent: Optional[str] = Field(
        default=None, description="Custom user agent string"
    )


class ReportConfig(BaseModel):
    """Report generation configuration."""

    format: Literal["json", "markdown", "html"] = Field(default="json")
    output_dir: str = Field(default="./reports")
    include_screenshots: bool = Field(default=True)
    include_ai_analysis: bool = Field(default=True)


class HornsConfig(BaseSettings):
    """Root configuration loaded from environment variables.

    All settings can be overridden via HORNS_* environment variables.
    Example: HORNS_BROWSER_HEADLESS=false
    """

    model_config = SettingsConfigDict(
        env_prefix="HORNS_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="allow",  # Allow extra fields for testing
    )

    # AI configuration
    gemini_api_key: Optional[str] = Field(default=None)
    ai_enabled: bool = Field(default=True)
    ai_model: str = Field(default="gemini-2.0-flash-exp")
    ai_cache_enabled: bool = Field(default=True)

    # Browser configuration
    browser_headless: bool = Field(default=True)
    browser_timeout: int = Field(default=30000)
    browser_viewport_width: int = Field(default=1920)
    browser_viewport_height: int = Field(default=1080)

    # Target configuration
    target_timeout: int = Field(default=10000)
    target_max_retries: int = Field(default=3)

    # Report configuration
    report_format: Literal["json", "markdown", "html"] = Field(default="json")
    report_output_dir: str = Field(default="./reports")

    # Integration tokens (optional)
    github_token: Optional[str] = Field(default=None)
    slack_webhook_url: Optional[str] = Field(default=None)

    def get_ai_config(self) -> AIConfig:
        """Build AIConfig from settings."""
        return AIConfig(
            enabled=self.ai_enabled,
            api_key=self.gemini_api_key,
            model=self.ai_model,
            cache_enabled=self.ai_cache_enabled,
        )

    def get_browser_config(self) -> BrowserConfig:
        """Build BrowserConfig from settings."""
        return BrowserConfig(
            headless=self.browser_headless,
            timeout=self.browser_timeout,
            viewport_width=self.browser_viewport_width,
            viewport_height=self.browser_viewport_height,
        )

    def get_target_config(self, url: str) -> TargetConfig:
        """Build TargetConfig for a specific URL."""
        return TargetConfig.from_url(
            url=url,
            timeout=self.target_timeout,
            max_retries=self.target_max_retries,
        )

    def get_path_config(self, path: str) -> TargetConfig:
        """Build TargetConfig for a local path."""
        return TargetConfig.from_path(
            path=path,
            timeout=self.target_timeout,
            max_retries=self.target_max_retries,
        )

    def get_report_config(self) -> ReportConfig:
        """Build ReportConfig from settings."""
        return ReportConfig(
            format=self.report_format,
            output_dir=self.report_output_dir,
        )
