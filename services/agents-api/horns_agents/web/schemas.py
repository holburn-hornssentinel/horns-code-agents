"""Pydantic schemas for API v1 responses."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# === Health & System ===

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(default="healthy", description="Service status")
    version: str = Field(description="API version")
    agents_count: int = Field(description="Number of available agents")
    browser_available: bool = Field(description="Playwright browser availability")
    ai_configured: bool = Field(description="AI engine configured")


# === Agent Information ===

class AgentInfo(BaseModel):
    """Agent metadata."""
    name: str = Field(description="Agent identifier")
    display_name: str = Field(description="Human-readable name")
    description: str = Field(description="Agent description")
    tier: int = Field(description="Agent tier (1-4)")
    type: str = Field(description="Agent type: browser, http, or local")
    requires_browser: bool = Field(description="Requires Playwright browser")
    requires_filesystem: bool = Field(default=False, description="Requires filesystem access")
    checks: List[str] = Field(default_factory=list, description="List of checks performed")


class AgentListResponse(BaseModel):
    """List of available agents."""
    agents: List[AgentInfo]


# === Scan Management ===

class ScanCreateRequest(BaseModel):
    """Request to create a new scan."""
    target_url: Optional[str] = Field(default=None, description="Target URL to scan")
    target_path: Optional[str] = Field(default=None, description="Local path to scan")
    agents: List[str] = Field(description="List of agent names to run")
    report_format: str = Field(default="json", description="Report format: json or html")
    fail_on_errors: bool = Field(default=False, description="Fail workflow if scan has errors")
    scan_timeout: int = Field(default=300, description="Maximum scan duration in seconds")
    callback_url: Optional[str] = Field(default=None, description="Webhook URL for completion notification")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom metadata")


class ScanCreateResponse(BaseModel):
    """Response after creating a scan."""
    scan_id: str = Field(description="Unique scan identifier")
    status: str = Field(description="Initial status: queued")
    created_at: datetime = Field(description="Scan creation timestamp")
    estimated_duration_seconds: int = Field(description="Estimated completion time")


class AgentResult(BaseModel):
    """Results from a single agent."""
    passed: int = Field(description="Number of passed checks")
    failed: int = Field(description="Number of failed checks")
    warnings: int = Field(description="Number of warnings")
    error: Optional[str] = Field(default=None, description="Error message if agent failed")


class ScanStatusResponse(BaseModel):
    """Current scan status."""
    scan_id: str
    status: str = Field(description="Status: queued, running, completed, failed")
    target_url: Optional[str] = None
    target_path: Optional[str] = None
    agents: List[str]
    progress: int = Field(description="Progress percentage (0-100)")
    current_agent: Optional[str] = Field(default=None, description="Currently executing agent")
    agent_statuses: Dict[str, str] = Field(default_factory=dict, description="Per-agent status")
    agent_results: Dict[str, AgentResult] = Field(default_factory=dict, description="Per-agent results")
    summary: Optional[Dict[str, int]] = Field(default=None, description="Overall summary")
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class ScanListResponse(BaseModel):
    """Paginated list of scans."""
    scans: List[ScanStatusResponse]
    total: int = Field(description="Total number of scans")
    limit: int = Field(description="Results per page")
    offset: int = Field(description="Offset for pagination")


# === Reports ===

class RemediationInfo(BaseModel):
    """Remediation information for a failed check."""
    description: str
    severity: str
    effort: str
    is_auto_fixable: bool
    cwe_id: Optional[str] = None
    owasp_ref: Optional[str] = None
    fix_snippet: Optional[str] = None
    references: List[str] = Field(default_factory=list)


class TestResultItem(BaseModel):
    """Individual test result."""
    name: str
    verdict: str = Field(description="pass, fail, skip, or warning")
    details: str
    remediation: Optional[RemediationInfo] = None


class AgentReport(BaseModel):
    """Full agent report."""
    agent_name: str
    summary: Dict[str, int]
    test_results: List[TestResultItem]
    discovery_info: Dict[str, Any] = Field(default_factory=dict)
    ai_analysis: Optional[str] = None


class ReportResponse(BaseModel):
    """Complete scan report."""
    scan_id: str
    target_url: Optional[str] = None
    target_path: Optional[str] = None
    agents: List[str]
    status: str
    all_passed: bool
    summary: Dict[str, int]
    agent_reports: List[AgentReport]
    start_time: datetime
    end_time: Optional[datetime] = None
    report_path: Optional[str] = None


# === Error Responses ===

class ErrorResponse(BaseModel):
    """Error response."""
    error: str = Field(description="Error message")
    detail: Optional[str] = Field(default=None, description="Additional error details")
    scan_id: Optional[str] = Field(default=None, description="Related scan ID if applicable")
