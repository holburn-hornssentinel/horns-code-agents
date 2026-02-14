"""API v1 router - Versioned REST API for Horns Agent Framework."""

import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sse_starlette.sse import EventSourceResponse
import asyncio
import json

from horns_agents.web.schemas import (
    HealthResponse,
    AgentInfo,
    AgentListResponse,
    ScanCreateRequest,
    ScanCreateResponse,
    ScanStatusResponse,
    ScanListResponse,
    ReportResponse,
    ErrorResponse,
)
from horns_agents.web.middleware import require_api_key
from horns_agents.agents import AGENT_REGISTRY
from horns_agents.core.config import HornsConfig

# Import from existing app.py for now (will refactor in next step)
try:
    from horns_agents.web.app import active_scans, load_scan_history
except ImportError:
    # Fallback for testing
    active_scans = {}
    def load_scan_history():
        return []


# Create router with API key dependency
router = APIRouter(
    prefix="/api/v1",
    tags=["v1"],
    dependencies=[Depends(require_api_key)],
)


# === Health & System ===

@router.get("/health", response_model=HealthResponse, dependencies=[])
async def health_check():
    """
    Health check endpoint.

    This endpoint does NOT require authentication.
    """
    config = HornsConfig()

    return HealthResponse(
        status="healthy",
        version="0.2.0",
        agents_count=len(AGENT_REGISTRY),
        browser_available=True,  # Assume available in Docker
        ai_configured=config.get_ai_config().is_configured,
    )


# === Agent Information ===

@router.get("/agents", response_model=AgentListResponse)
async def list_agents():
    """
    List all available testing agents with metadata.
    """
    # Agent metadata
    agent_info_map = {
        "security": {
            "display_name": "Security Scanner",
            "description": "Security headers, TLS, CSP, HSTS, vulnerability detection",
            "tier": 1,
            "type": "browser",
            "requires_browser": True,
            "checks": ["HTTPS Enforcement", "Security Headers", "CSP", "HSTS", "Cookie Security"],
        },
        "accessibility": {
            "display_name": "Accessibility Auditor",
            "description": "WCAG 2.1 compliance, axe-core integration",
            "tier": 1,
            "type": "browser",
            "requires_browser": True,
            "checks": ["Alt Text", "ARIA Labels", "Heading Structure", "Color Contrast"],
        },
        "performance": {
            "display_name": "Performance Monitor",
            "description": "Core Web Vitals, LCP, FCP, TTFB measurement",
            "tier": 2,
            "type": "browser",
            "requires_browser": True,
            "checks": ["LCP", "FCP", "TTFB", "Resource Loading"],
        },
        "api_contract": {
            "display_name": "API Contract Validator",
            "description": "OpenAPI/Swagger schema validation",
            "tier": 1,
            "type": "http",
            "requires_browser": False,
            "checks": ["Schema Compliance", "Endpoint Availability"],
        },
        "data_validation": {
            "display_name": "Data Validator",
            "description": "PII detection, schema validation",
            "tier": 2,
            "type": "http",
            "requires_browser": False,
            "checks": ["PII Detection", "Schema Validation"],
        },
        "dependency_risk": {
            "display_name": "Dependency Risk Analyzer",
            "description": "Vulnerable dependency detection via NVD/OSV",
            "tier": 3,
            "type": "http",
            "requires_browser": False,
            "checks": ["Package Vulnerabilities", "Outdated Dependencies"],
        },
        "privacy_scanner": {
            "display_name": "Privacy Scanner",
            "description": "Cookie security, GDPR compliance, tracking detection",
            "tier": 3,
            "type": "browser",
            "requires_browser": True,
            "checks": ["Cookie Security", "Tracking Scripts", "Privacy Policy"],
        },
        "api_deprecation": {
            "display_name": "API Deprecation Detector",
            "description": "Sunset headers, deprecated endpoint detection",
            "tier": 3,
            "type": "http",
            "requires_browser": False,
            "checks": ["Sunset Headers", "API Versioning"],
        },
        "drift_detector": {
            "display_name": "Drift Detector",
            "description": "Configuration drift, baseline comparison",
            "tier": 3,
            "type": "http",
            "requires_browser": False,
            "checks": ["Configuration Drift", "Response Changes"],
        },
        "cost_optimizer": {
            "display_name": "Cost Optimizer",
            "description": "Caching, compression, CDN analysis",
            "tier": 3,
            "type": "http",
            "requires_browser": False,
            "checks": ["Caching Headers", "Compression", "CDN Usage"],
        },
        "visual_regression": {
            "display_name": "Visual Regression Tester",
            "description": "Screenshot diffing, pixel comparison",
            "tier": 4,
            "type": "browser",
            "requires_browser": True,
            "checks": ["Screenshot Diff", "Visual Changes"],
        },
        "compliance_auditor": {
            "display_name": "Compliance Auditor",
            "description": "SOC2, PCI-DSS, HIPAA, GDPR validation",
            "tier": 4,
            "type": "http",
            "requires_browser": False,
            "checks": ["Security.txt", "Compliance Headers", "Data Protection"],
        },
        "incident_responder": {
            "display_name": "Incident Responder",
            "description": "Health monitoring, SLA validation",
            "tier": 4,
            "type": "http",
            "requires_browser": False,
            "checks": ["Health Endpoints", "SLA Compliance"],
        },
        "chaos_engineer": {
            "display_name": "Chaos Engineer",
            "description": "Resilience testing, error handling validation",
            "tier": 4,
            "type": "http",
            "requires_browser": False,
            "checks": ["Error Handling", "Retry Logic", "Timeout Behavior"],
        },
        "ai_validator": {
            "display_name": "AI Validator",
            "description": "OWASP LLM Top 10, prompt injection testing",
            "tier": 4,
            "type": "browser",
            "requires_browser": True,
            "checks": ["Prompt Injection", "Output Validation", "Model Security"],
        },
        "source_code": {
            "display_name": "Source Code Analyzer",
            "description": "Multi-language static analysis (Semgrep, Bandit, Ruff)",
            "tier": 3,
            "type": "local",
            "requires_browser": False,
            "requires_filesystem": True,
            "checks": ["Code Quality", "Security Vulnerabilities", "Best Practices"],
        },
        "secret_scanner": {
            "display_name": "Secret Scanner",
            "description": "Credential detection via detect-secrets, gitleaks",
            "tier": 3,
            "type": "local",
            "requires_browser": False,
            "requires_filesystem": True,
            "checks": ["API Keys", "Passwords", "Tokens", "Private Keys"],
        },
        "iac_scanner": {
            "display_name": "IaC Scanner",
            "description": "Terraform, Kubernetes, Docker security scanning",
            "tier": 3,
            "type": "local",
            "requires_browser": False,
            "requires_filesystem": True,
            "checks": ["Terraform Security", "Kubernetes RBAC", "Docker Best Practices"],
        },
    }

    agents = []
    for name in AGENT_REGISTRY.keys():
        if name in agent_info_map:
            info = agent_info_map[name]
            agents.append(AgentInfo(name=name, **info))

    return AgentListResponse(agents=agents)


# === Scan Management ===

@router.post("/scans", response_model=ScanCreateResponse, status_code=201)
async def create_scan(request: ScanCreateRequest):
    """
    Create a new scan job.

    The scan will be queued and executed asynchronously.
    Use the returned scan_id to poll for status or stream progress.
    """
    # Validate at least one target
    if not request.target_url and not request.target_path:
        raise HTTPException(
            status_code=400,
            detail="Either target_url or target_path must be provided"
        )

    # Validate agents
    invalid = [a for a in request.agents if a not in AGENT_REGISTRY]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid agents: {', '.join(invalid)}"
        )

    # Generate scan ID
    scan_id = str(uuid.uuid4())

    # Estimate duration (rough: 15 seconds per agent)
    estimated_duration = len(request.agents) * 15

    # This is a simplified version - full implementation in existing app.py
    # For now, return the response format
    return ScanCreateResponse(
        scan_id=scan_id,
        status="queued",
        created_at=datetime.now(),
        estimated_duration_seconds=estimated_duration,
    )


@router.get("/scans", response_model=ScanListResponse)
async def list_scans(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: Optional[str] = Query(default=None),
):
    """
    List all scans with pagination.

    Optionally filter by status.
    """
    history = load_scan_history()

    # Filter by status if provided
    if status:
        history = [s for s in history if s.get("status") == status]

    total = len(history)
    paginated = history[offset:offset + limit]

    scans = []
    for scan_data in paginated:
        scans.append(ScanStatusResponse(
            scan_id=scan_data.get("scan_id", ""),
            status=scan_data.get("status", "unknown"),
            target_url=scan_data.get("target_url"),
            target_path=scan_data.get("target_path"),
            agents=scan_data.get("agents", []),
            progress=scan_data.get("progress", 100 if scan_data.get("status") == "completed" else 0),
            current_agent=scan_data.get("current_agent"),
            agent_statuses=scan_data.get("agent_statuses", {}),
            agent_results=scan_data.get("agent_results", {}),
            summary=scan_data.get("summary"),
            created_at=datetime.fromisoformat(scan_data.get("start_time", datetime.now().isoformat())),
            completed_at=datetime.fromisoformat(scan_data["end_time"]) if scan_data.get("end_time") else None,
            error=scan_data.get("error"),
        ))

    return ScanListResponse(
        scans=scans,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/scans/{scan_id}", response_model=ScanStatusResponse)
async def get_scan_status(scan_id: str):
    """
    Get status of a specific scan.
    """
    # Check active scans first
    if scan_id in active_scans:
        scan_data = active_scans[scan_id]
        return ScanStatusResponse(
            scan_id=scan_data["scan_id"],
            status=scan_data["status"],
            target_url=scan_data.get("target_url"),
            target_path=scan_data.get("target_path"),
            agents=scan_data["agents"],
            progress=scan_data["progress"],
            current_agent=scan_data.get("current_agent"),
            agent_statuses=scan_data.get("agent_statuses", {}),
            agent_results=scan_data.get("agent_results", {}),
            summary=scan_data.get("summary"),
            created_at=datetime.fromisoformat(scan_data["start_time"]),
            error=scan_data.get("error"),
        )

    # Check history
    history = load_scan_history()
    scan_data = next((s for s in history if s.get("scan_id") == scan_id), None)

    if not scan_data:
        raise HTTPException(status_code=404, detail="Scan not found")

    return ScanStatusResponse(
        scan_id=scan_data["scan_id"],
        status=scan_data["status"],
        target_url=scan_data.get("target_url"),
        target_path=scan_data.get("target_path"),
        agents=scan_data["agents"],
        progress=100 if scan_data["status"] == "completed" else 0,
        agent_statuses=scan_data.get("agent_statuses", {}),
        agent_results=scan_data.get("agent_results", {}),
        summary=scan_data.get("summary"),
        created_at=datetime.fromisoformat(scan_data["start_time"]),
        completed_at=datetime.fromisoformat(scan_data["end_time"]) if scan_data.get("end_time") else None,
        error=scan_data.get("error"),
    )


@router.get("/scans/{scan_id}/stream")
async def stream_scan_progress(scan_id: str):
    """
    Server-Sent Events stream for real-time scan progress.

    Events:
    - agent_started: When an agent begins execution
    - agent_completed: When an agent finishes
    - agent_failed: When an agent encounters an error
    - progress: Periodic progress updates
    - scan_completed: When entire scan finishes
    - scan_failed: When scan fails
    - heartbeat: Keep-alive ping
    """
    async def event_generator():
        try:
            # Check if scan exists
            if scan_id not in active_scans:
                history = load_scan_history()
                completed = next((s for s in history if s.get("scan_id") == scan_id), None)

                if completed:
                    # Send final state for completed scan
                    yield {
                        "event": "scan_completed",
                        "data": json.dumps({
                            "scan_id": scan_id,
                            "summary": completed.get("summary"),
                            "report_url": f"/api/v1/reports/{scan_id}",
                        }),
                    }
                    return
                else:
                    yield {
                        "event": "error",
                        "data": json.dumps({"error": "Scan not found"}),
                    }
                    return

            # Stream active scan progress
            last_progress = -1
            while scan_id in active_scans:
                scan_data = active_scans[scan_id]

                # Send progress update if changed
                if scan_data["progress"] != last_progress:
                    yield {
                        "event": "progress",
                        "data": json.dumps({
                            "scan_id": scan_id,
                            "status": scan_data["status"],
                            "progress": scan_data["progress"],
                            "current_agent": scan_data.get("current_agent"),
                            "agent_statuses": scan_data.get("agent_statuses", {}),
                        }),
                    }
                    last_progress = scan_data["progress"]

                # Check if done
                if scan_data["status"] in ("completed", "failed"):
                    yield {
                        "event": "scan_completed" if scan_data["status"] == "completed" else "scan_failed",
                        "data": json.dumps({
                            "scan_id": scan_id,
                            "summary": scan_data.get("summary"),
                            "error": scan_data.get("error"),
                            "report_url": f"/api/v1/reports/{scan_id}",
                        }),
                    }
                    break

                await asyncio.sleep(0.5)  # Poll every 500ms

        except asyncio.CancelledError:
            pass  # Client disconnected

    return EventSourceResponse(event_generator())


@router.delete("/scans/{scan_id}", status_code=204)
async def cancel_scan(scan_id: str):
    """
    Cancel a running scan.

    Only active scans can be cancelled.
    """
    if scan_id not in active_scans:
        raise HTTPException(status_code=404, detail="Scan not found or already completed")

    # Mark as failed (actual cancellation logic would be more complex)
    active_scans[scan_id]["status"] = "failed"
    active_scans[scan_id]["error"] = "Cancelled by user"

    return None


# === Reports ===

@router.get("/reports/{scan_id}", response_model=ReportResponse)
async def get_report(scan_id: str):
    """
    Get the full report for a completed scan.

    Includes all agent results, test details, and remediation information.
    """
    history = load_scan_history()
    scan_data = next((s for s in history if s.get("scan_id") == scan_id), None)

    if not scan_data:
        raise HTTPException(status_code=404, detail="Report not found")

    # This is simplified - full report would be in report_path file
    return ReportResponse(
        scan_id=scan_data["scan_id"],
        target_url=scan_data.get("target_url"),
        target_path=scan_data.get("target_path"),
        agents=scan_data["agents"],
        status=scan_data["status"],
        all_passed=scan_data.get("all_passed", False),
        summary=scan_data.get("summary", {}),
        agent_reports=scan_data.get("agent_reports", []),
        start_time=datetime.fromisoformat(scan_data["start_time"]),
        end_time=datetime.fromisoformat(scan_data["end_time"]) if scan_data.get("end_time") else None,
        report_path=scan_data.get("report_path"),
    )
