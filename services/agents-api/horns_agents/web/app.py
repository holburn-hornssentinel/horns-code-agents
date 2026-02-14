"""FastAPI web dashboard for Horns Agent Framework with SSE support."""

import asyncio
import html as html_mod
import json
import uuid
from contextlib import AsyncExitStack
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from horns_agents.core.config import HornsConfig
from horns_agents.core.scheduler import AgentScheduler
from horns_agents.core.reporter import Reporter
from horns_agents.agents import AGENT_REGISTRY
from horns_agents.web.api_v1 import router as api_v1_router
from horns_agents.web.middleware import rate_limit_middleware


# Initialize FastAPI app
app = FastAPI(
    title="Horns Agent Framework Dashboard",
    description="Modern web dashboard for comprehensive testing & DevOps automation",
    version="0.2.0",
)

# CORS middleware for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware
app.middleware("http")(rate_limit_middleware)

# Mount API v1 router
app.include_router(api_v1_router)

# Static files and templates
BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Persistent scan storage (JSON file)
SCAN_HISTORY_FILE = Path("./reports/.scan_history.json")
SCAN_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)

# In-memory scan status for active scans
active_scans: Dict[str, Dict[str, Any]] = {}

# Background task tracking to prevent GC and capture exceptions
_background_tasks: set[asyncio.Task] = set()


# === Request/Response Models ===

class ScanRequest(BaseModel):
    """Scan request model supporting both URL and path targets."""
    target_url: Optional[str] = None
    target_path: Optional[str] = None
    agents: List[str]
    format: str = "html"


class ScanResponse(BaseModel):
    """Scan response model."""
    scan_id: str
    status: str
    message: str


# === Utility Functions ===

def load_scan_history() -> List[Dict[str, Any]]:
    """Load scan history from JSON file."""
    if not SCAN_HISTORY_FILE.exists():
        return []
    try:
        with open(SCAN_HISTORY_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return []


def save_scan_history(history: List[Dict[str, Any]]) -> None:
    """Save scan history to JSON file."""
    with open(SCAN_HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def add_scan_to_history(scan_data: Dict[str, Any]) -> None:
    """Add a scan to history."""
    history = load_scan_history()
    history.insert(0, scan_data)  # Most recent first
    history = history[:100]  # Keep only last 100 scans
    save_scan_history(history)


# === Health Endpoint (No Auth) ===

@app.get("/health")
async def root_health():
    """Root health check endpoint (redirects to v1)."""
    from horns_agents.web.api_v1 import health_check
    return await health_check()


# === Template Routes ===

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Dashboard home page."""
    history = load_scan_history()
    total_scans = len(history)
    passed_scans = sum(1 for s in history if s.get("status") == "completed" and s.get("all_passed"))
    pass_rate = int((passed_scans / total_scans * 100)) if total_scans > 0 else 0

    stats = {
        "total_scans": total_scans,
        "pass_rate": pass_rate,
        "active_scans": len(active_scans),
        "agents_count": len(AGENT_REGISTRY),
    }

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "stats": stats,
        "version": app.version,
    })


@app.get("/scan", response_class=HTMLResponse)
async def scan_page(request: Request):
    """New scan page."""
    return templates.TemplateResponse("scan.html", {
        "request": request,
        "version": app.version,
    })


@app.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request):
    """Reports listing page."""
    return templates.TemplateResponse("reports.html", {
        "request": request,
        "version": app.version,
    })


@app.get("/reports/{scan_id}", response_class=HTMLResponse)
async def report_detail_page(request: Request, scan_id: str):
    """Report detail page."""
    history = load_scan_history()
    scan = next((s for s in history if s.get("scan_id") == scan_id), None)

    if not scan:
        raise HTTPException(status_code=404, detail="Report not found")

    return templates.TemplateResponse("report_detail.html", {
        "request": request,
        "report": scan,
        "version": app.version,
    })


@app.get("/agents", response_class=HTMLResponse)
async def agents_page(request: Request):
    """Agents catalog page."""
    return templates.TemplateResponse("agents.html", {
        "request": request,
        "version": app.version,
    })


# === API Routes ===

@app.get("/api/stats")
async def get_stats():
    """Get dashboard statistics."""
    history = load_scan_history()
    total_scans = len(history)
    passed_scans = sum(1 for s in history if s.get("status") == "completed" and s.get("all_passed"))
    pass_rate = int((passed_scans / total_scans * 100)) if total_scans > 0 else 0

    return {
        "total_scans": total_scans,
        "pass_rate": pass_rate,
        "active_scans": len(active_scans),
        "agents_count": len(AGENT_REGISTRY),
    }


@app.get("/api/stats-html")
async def get_stats_html():
    """Get dashboard statistics as HTML for HTMX."""
    history = load_scan_history()
    total_scans = len(history)
    passed_scans = sum(1 for s in history if s.get("status") == "completed" and s.get("all_passed"))
    pass_rate = int((passed_scans / total_scans * 100)) if total_scans > 0 else 0

    html = f'''
        <div class="stat bg-base-200 rounded-lg shadow border border-base-300">
            <div class="stat-title">Total Scans</div>
            <div class="stat-value">{total_scans}</div>
            <div class="stat-desc">All time</div>
        </div>

        <div class="stat bg-base-200 rounded-lg shadow border border-base-300">
            <div class="stat-title">Pass Rate</div>
            <div class="stat-value text-success">{pass_rate}%</div>
            <div class="stat-desc">Last 30 days</div>
        </div>

        <div class="stat bg-base-200 rounded-lg shadow border border-base-300">
            <div class="stat-title">Active Scans</div>
            <div class="stat-value text-warning">{len(active_scans)}</div>
            <div class="stat-desc">Running now</div>
        </div>

        <div class="stat bg-base-200 rounded-lg shadow border border-base-300">
            <div class="stat-title">Agents Available</div>
            <div class="stat-value text-info">{len(AGENT_REGISTRY)}</div>
            <div class="stat-desc">Ready to run</div>
        </div>
    '''

    return HTMLResponse(content=html)


@app.get("/api/agents")
async def list_agents():
    """List available agents."""
    # Agent descriptions
    agent_info = {
        "security": {"desc": "Security headers, TLS, cookies, vulnerabilities", "tier": 1, "type": "browser"},
        "api_contract": {"desc": "OpenAPI/Swagger validation, schema checks", "tier": 1, "type": "http"},
        "accessibility": {"desc": "WCAG 2.1 compliance, alt text, ARIA", "tier": 1, "type": "browser"},
        "performance": {"desc": "Core Web Vitals, LCP, FCP, TTFB", "tier": 2, "type": "browser"},
        "data_validation": {"desc": "PII detection, schema validation", "tier": 2, "type": "http"},
        "dependency_risk": {"desc": "Exposed manifests, OSV vulnerability lookup", "tier": 3, "type": "http"},
        "privacy_scanner": {"desc": "Cookie security, GDPR compliance, tracking", "tier": 3, "type": "browser"},
        "api_deprecation": {"desc": "Sunset headers, API versioning", "tier": 3, "type": "http"},
        "drift_detector": {"desc": "Baseline comparison, configuration drift", "tier": 3, "type": "http"},
        "cost_optimizer": {"desc": "Caching, compression, CDN analysis", "tier": 3, "type": "http"},
        "visual_regression": {"desc": "Screenshot diff, pixel comparison", "tier": 4, "type": "browser"},
        "compliance_auditor": {"desc": "GDPR/SOC2/PCI, security.txt", "tier": 4, "type": "http"},
        "incident_responder": {"desc": "Health monitoring, SLA validation", "tier": 4, "type": "http"},
        "chaos_engineer": {"desc": "Resilience testing, error handling", "tier": 4, "type": "http"},
        "ai_validator": {"desc": "AI features, prompt injection testing", "tier": 4, "type": "browser"},
    }

    # Get unique agent names from registry (filter out aliases)
    unique_agents = {}
    for name, agent_class in AGENT_REGISTRY.items():
        if name not in unique_agents:
            unique_agents[name] = agent_class

    agents = []
    for name in agent_info.keys():
        if name in unique_agents:
            agents.append({
                "name": name,
                "description": agent_info[name]["desc"],
                "tier": agent_info[name]["tier"],
                "type": agent_info[name]["type"],
            })

    return {"agents": agents}


@app.get("/api/recent-scans")
async def get_recent_scans():
    """Get recent scans for dashboard."""
    history = load_scan_history()
    recent = history[:10]  # Last 10 scans

    html = ""
    if not recent:
        html = '<div class="text-center py-8 text-base-content/50">No scans yet. Start your first scan!</div>'
    else:
        html = '<div class="overflow-x-auto"><table class="table table-zebra"><thead><tr><th>Time</th><th>Target</th><th>Agents</th><th>Status</th><th>Actions</th></tr></thead><tbody>'
        for scan in recent:
            # Escape user-provided values to prevent XSS
            target_url_escaped = html_mod.escape(scan.get("target_url", "Unknown"))
            start_time_escaped = html_mod.escape(scan.get("start_time", "N/A")[:19])
            scan_id_escaped = html_mod.escape(scan.get("scan_id", ""))
            agents_escaped = ", ".join(html_mod.escape(a) for a in scan.get("agents", []))

            # Server-generated values are safe
            status_class = "badge-success" if scan.get("all_passed") else "badge-error"
            status_text = "Passed" if scan.get("all_passed") else "Failed"

            html += f'''
                <tr>
                    <td class="font-mono text-sm">{start_time_escaped}</td>
                    <td><a href="{target_url_escaped}" target="_blank" class="link link-primary">{target_url_escaped[:50]}</a></td>
                    <td><div class="badge badge-sm">{agents_escaped}</div></td>
                    <td><div class="badge {status_class}">{status_text}</div></td>
                    <td><a href="/reports/{scan_id_escaped}" class="btn btn-xs btn-ghost">View</a></td>
                </tr>
            '''
        html += '</tbody></table></div>'

    return HTMLResponse(content=html)


@app.get("/api/agent-health")
async def get_agent_health():
    """Get agent health status."""
    # All unique agents
    agents = [
        "security", "api_contract", "accessibility", "performance", "data_validation",
        "dependency_risk", "privacy_scanner", "api_deprecation", "drift_detector", "cost_optimizer",
        "visual_regression", "compliance_auditor", "incident_responder", "chaos_engineer", "ai_validator"
    ]

    html = ""

    for agent in agents:
        html += f'''
            <div class="card bg-base-300 shadow border border-base-300">
                <div class="card-body p-4">
                    <h3 class="card-title text-sm">{agent.replace("_", " ").title()}</h3>
                    <div class="flex items-center gap-2">
                        <div class="badge badge-success badge-sm">Active</div>
                        <span class="text-xs opacity-60">Ready</span>
                    </div>
                </div>
            </div>
        '''

    return HTMLResponse(content=html)


@app.post("/api/scan", response_model=ScanResponse)
async def trigger_scan(request: ScanRequest):
    """Trigger a new scan."""
    scan_id = str(uuid.uuid4())

    # Validate agents
    invalid = [a for a in request.agents if a not in AGENT_REGISTRY]
    if invalid:
        raise HTTPException(status_code=400, detail=f"Invalid agents: {', '.join(invalid)}")

    # Initialize scan state
    active_scans[scan_id] = {
        "scan_id": scan_id,
        "status": "running",
        "target_url": request.target_url,
        "agents": request.agents,
        "format": request.format,
        "start_time": datetime.now().isoformat(),
        "progress": 0,
    }

    # Start scan in background (tracked to prevent GC and capture exceptions)
    task = asyncio.create_task(
        _run_scan_background(scan_id, request),
        name=f"scan-{scan_id}",
    )
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return ScanResponse(
        scan_id=scan_id,
        status="started",
        message=f"Scan started with {len(request.agents)} agent(s)",
    )


@app.get("/api/scan/{scan_id}")
async def get_scan_status(scan_id: str):
    """Get status of a scan."""
    if scan_id in active_scans:
        return active_scans[scan_id]

    # Check history
    history = load_scan_history()
    scan = next((s for s in history if s.get("scan_id") == scan_id), None)
    if scan:
        return scan

    raise HTTPException(status_code=404, detail="Scan not found")


@app.get("/api/scan/{scan_id}/stream")
async def scan_stream(scan_id: str):
    """SSE endpoint for live scan progress."""
    async def event_generator():
        """Generate SSE events for scan progress."""
        try:
            # Initial check: if not in active_scans, check history immediately
            if scan_id not in active_scans:
                history = load_scan_history()
                completed_scan = next((s for s in history if s.get("scan_id") == scan_id), None)

                if completed_scan:
                    # Scan already completed, send final events immediately
                    yield {
                        "event": "progress",
                        "data": json.dumps(completed_scan),
                    }
                    yield {
                        "event": "scan_done",
                        "data": json.dumps({
                            "scan_id": scan_id,
                            "report_url": f"/reports/{scan_id}",
                            "error": completed_scan.get("error"),
                        }),
                    }
                    return
                else:
                    # Scan not found at all
                    yield {
                        "event": "scan_error",
                        "data": json.dumps({"error": "Scan not found"}),
                    }
                    return

            # Stream live progress for active scans with race condition handling
            while scan_id in active_scans:
                scan_data = active_scans[scan_id]

                # Send progress update
                yield {
                    "event": "progress",
                    "data": json.dumps(scan_data),
                }

                # Check if scan is complete or failed
                if scan_data.get("status") in ("completed", "failed"):
                    yield {
                        "event": "scan_done",
                        "data": json.dumps({
                            "scan_id": scan_id,
                            "report_url": f"/reports/{scan_id}",
                            "error": scan_data.get("error"),
                        }),
                    }
                    break

                await asyncio.sleep(0.5)  # Poll every 500ms
            else:
                # while...else: fires when condition becomes false (race condition)
                # Scan was removed between loop iterations, check history as fallback
                history = load_scan_history()
                completed_scan = next((s for s in history if s.get("scan_id") == scan_id), None)

                if completed_scan:
                    # Found in history, send final events
                    yield {
                        "event": "progress",
                        "data": json.dumps(completed_scan),
                    }
                    yield {
                        "event": "scan_done",
                        "data": json.dumps({
                            "scan_id": scan_id,
                            "report_url": f"/reports/{scan_id}",
                            "error": completed_scan.get("error"),
                        }),
                    }
                else:
                    # Something went wrong, send error
                    yield {
                        "event": "scan_error",
                        "data": json.dumps({"error": "Scan disappeared unexpectedly"}),
                    }

        except asyncio.CancelledError:
            pass  # Client disconnected

    return EventSourceResponse(event_generator())


@app.get("/api/reports")
async def list_reports():
    """List all reports."""
    history = load_scan_history()

    html = ""
    if not history:
        html = '<div class="text-center py-12 text-base-content/50">No reports yet. Run your first scan!</div>'
    else:
        html = '<div class="overflow-x-auto"><table class="table table-zebra"><thead><tr><th>Time</th><th>Target</th><th>Agents</th><th>Status</th><th>Results</th><th>Actions</th></tr></thead><tbody>'
        for scan in history:
            # Escape user-provided values to prevent XSS
            target_url_escaped = html_mod.escape(scan.get("target_url", "Unknown"))
            start_time_escaped = html_mod.escape(scan.get("start_time", "N/A")[:19])
            scan_id_escaped = html_mod.escape(scan.get("scan_id", ""))
            agents_count = len(scan.get("agents", []))

            # Server-generated values are safe
            status_class = "badge-success" if scan.get("all_passed") else "badge-error"
            status_text = "✓ Passed" if scan.get("all_passed") else "✗ Failed"
            summary = scan.get("summary", {})
            passed = summary.get("passed", 0)
            failed = summary.get("failed", 0)
            warnings = summary.get("warnings", 0)

            html += f'''
                <tr>
                    <td class="font-mono text-sm">{start_time_escaped}</td>
                    <td><a href="{target_url_escaped}" target="_blank" class="link link-primary">{target_url_escaped[:40]}</a></td>
                    <td><div class="badge badge-sm">{agents_count} agents</div></td>
                    <td><div class="badge {status_class}">{status_text}</div></td>
                    <td class="text-sm">
                        <span class="text-success">{passed} passed</span> /
                        <span class="text-error">{failed} failed</span> /
                        <span class="text-warning">{warnings} warnings</span>
                    </td>
                    <td>
                        <a href="/reports/{scan_id_escaped}" class="btn btn-xs btn-primary">View</a>
                    </td>
                </tr>
            '''
        html += '</tbody></table></div>'

    return HTMLResponse(content=html)


# === Background Tasks ===

async def _run_scan_background(scan_id: str, request: ScanRequest):
    """Run scan in background with SSE updates."""
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine

    exit_stack = AsyncExitStack()
    try:
        config = HornsConfig()

        # Create appropriate target config based on request type
        if request.target_path:
            target_config = config.get_path_config(request.target_path)
        elif request.target_url:
            target_config = config.get_target_config(request.target_url)
        else:
            raise ValueError("Either target_url or target_path must be provided")

        browser_config = config.get_browser_config()
        ai_config = config.get_ai_config()

        # Initialize shared resources
        browser_manager = None
        ai_engine = None

        # Check if any agent needs browser
        agent_classes = [AGENT_REGISTRY[name] for name in request.agents]
        needs_browser = any(getattr(cls, "REQUIRES_BROWSER", False) for cls in agent_classes)

        # Use AsyncExitStack + enter_async_context instead of start()/stop()
        if needs_browser:
            browser_manager = await exit_stack.enter_async_context(
                BrowserManager(browser_config)
            )

        # Initialize AI engine if configured
        if ai_config.is_configured:
            ai_engine = GeminiEngine(ai_config)

        # Initialize agent_statuses and agent_results
        active_scans[scan_id]["agent_statuses"] = {name: "pending" for name in request.agents}
        active_scans[scan_id]["agent_results"] = {}

        reports = []

        # Execute agents one at a time
        for i, agent_name in enumerate(request.agents):
            agent_class = AGENT_REGISTRY[agent_name]

            # Mark agent as running
            active_scans[scan_id]["current_agent"] = agent_name
            active_scans[scan_id]["agent_statuses"][agent_name] = "running"
            active_scans[scan_id]["progress"] = int((i / len(request.agents)) * 100)

            try:
                # Instantiate agent
                agent = agent_class(
                    target_config=target_config,
                    browser_manager=browser_manager,
                    ai_engine=ai_engine,
                )

                # Execute agent
                report = await agent.execute()
                reports.append(report)

                # Mark agent complete
                active_scans[scan_id]["agent_statuses"][agent_name] = "completed"
                active_scans[scan_id]["agent_results"][agent_name] = {
                    "passed": report.summary.get("passed", 0),
                    "failed": report.summary.get("failed", 0),
                    "warnings": report.summary.get("warnings", 0),
                }

            except Exception as agent_error:
                # Mark agent as failed but continue with other agents
                active_scans[scan_id]["agent_statuses"][agent_name] = "failed"
                active_scans[scan_id]["agent_results"][agent_name] = {
                    "error": str(agent_error),
                }

            # Update progress
            active_scans[scan_id]["progress"] = int(((i + 1) / len(request.agents)) * 100)

        # Generate report
        reporter = Reporter()
        report_path = reporter.generate(reports, format=request.format, filename=f"scan-{scan_id}")

        # Compute summary
        total_passed = sum(r.summary.get("passed", 0) for r in reports)
        total_failed = sum(r.summary.get("failed", 0) for r in reports)
        total_warnings = sum(r.summary.get("warnings", 0) for r in reports)
        all_passed = total_failed == 0

        # Update scan state
        scan_data = {
            "scan_id": scan_id,
            "status": "completed",
            "target_url": request.target_url,
            "agents": request.agents,
            "start_time": active_scans[scan_id]["start_time"],
            "end_time": datetime.now().isoformat(),
            "report_path": str(report_path),
            "all_passed": all_passed,
            "summary": {
                "passed": total_passed,
                "failed": total_failed,
                "warnings": total_warnings,
                "total": total_passed + total_failed + total_warnings,
            },
            "agent_statuses": active_scans[scan_id]["agent_statuses"],
            "agent_results": active_scans[scan_id]["agent_results"],
            "agent_reports": [
                {
                    "agent_name": r.agent_name,
                    "summary": r.summary,
                    "test_results": [
                        {
                            "name": tr.name,
                            "verdict": tr.verdict,
                            "details": tr.details,
                            "remediation": (
                                {
                                    "description": tr.remediation.description,
                                    "severity": tr.remediation.severity.value,
                                    "effort": tr.remediation.effort,
                                    "is_auto_fixable": tr.remediation.is_auto_fixable,
                                    "cwe_id": tr.remediation.cwe_id,
                                    "owasp_ref": tr.remediation.owasp_ref,
                                    "fix_snippet": tr.remediation.fix_snippet,
                                    "references": tr.remediation.references,
                                }
                                if tr.remediation
                                else None
                            ),
                        }
                        for tr in r.test_results
                    ],
                    "discovery_info": r.discovery_info,
                    "ai_analysis": r.ai_analysis,
                }
                for r in reports
            ],
        }

        active_scans[scan_id] = scan_data
        add_scan_to_history(scan_data)

        # Keep in active_scans for a bit so SSE can deliver final event
        await asyncio.sleep(5)
        if scan_id in active_scans:
            del active_scans[scan_id]

    except Exception as e:
        # Guard against KeyError if scan already removed (A4)
        if scan_id in active_scans:
            active_scans[scan_id]["status"] = "failed"
            active_scans[scan_id]["error"] = str(e)
            # Save failed scans to history (A3)
            add_scan_to_history(active_scans[scan_id])
            await asyncio.sleep(5)
            # Cleanup from active_scans (A3)
            if scan_id in active_scans:
                del active_scans[scan_id]
    finally:
        # Always cleanup browser via AsyncExitStack (A1)
        try:
            await exit_stack.aclose()
        except Exception:
            pass  # Suppress cleanup errors


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8476)
