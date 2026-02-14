"""Incident Responder Agent - monitors service health and degradation."""

import asyncio
from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class IncidentResponderAgent(BaseAgent):
    """Monitors service health and detects incidents.

    Checks:
    - Uptime and availability
    - Response time SLA monitoring
    - Error rate tracking
    - Status page detection
    - Health endpoint validation
    """

    HEALTH_PATHS = [
        "/health",
        "/healthz",
        "/status",
        "/_health",
        "/api/health",
    ]

    STATUS_PAGE_PATHS = [
        "/status",
        "/statuspage",
        "https://status.{domain}",
    ]

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize incident responder agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used - HTTP only)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="incident_responder",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.response_times: List[float] = []
        self.error_count: int = 0
        self.health_endpoint: Optional[str] = None
        self.status_page_found: bool = False

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Detect health endpoints and status pages."""
        discovery_info = {
            "health_endpoint": None,
            "status_page": False,
            "avg_response_time_ms": 0,
        }

        async with HTTPClient(self.target_config) as client:
            # Check for health endpoints
            for path in self.HEALTH_PATHS:
                url = f"{self.target_url}{path}"
                response = await client.get(url, retry=False)
                if response and response.status_code in [200, 204]:
                    self.health_endpoint = url
                    discovery_info["health_endpoint"] = url
                    break

            # Check for status page
            domain = self.target_url.split("://")[1].split("/")[0]
            for path in self.STATUS_PAGE_PATHS:
                if "{domain}" in path:
                    url = path.replace("{domain}", domain)
                else:
                    url = f"{self.target_url}{path}"

                response = await client.get(url, retry=False)
                if response and response.status_code == 200:
                    self.status_page_found = True
                    discovery_info["status_page"] = True
                    break

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test uptime and response times."""
        # Test: Availability check (multiple probes)
        async with HTTPClient(self.target_config) as client:
            probe_count = 5
            successful_probes = 0

            for _ in range(probe_count):
                response = await client.get(self.target_url)
                if response and 200 <= response.status_code < 500:
                    successful_probes += 1
                    self.response_times.append(
                        response.elapsed.total_seconds() * 1000
                    )
                else:
                    self.error_count += 1

                await asyncio.sleep(0.2)  # Brief delay between probes

        uptime_percentage = (successful_probes / probe_count) * 100

        if uptime_percentage == 100:
            self.record(
                name="Availability Check",
                verdict=TestVerdict.PASS,
                details=f"Service available ({probe_count}/{probe_count} probes successful)",
            )
        elif uptime_percentage >= 80:
            self.record(
                name="Intermittent Availability",
                verdict=TestVerdict.WARNING,
                details=f"Service partially degraded ({successful_probes}/{probe_count} probes successful)",
                severity="medium",
                uptime_percentage=round(uptime_percentage, 1),
            )
        else:
            self.record(
                name="Service Degradation",
                verdict=TestVerdict.FAIL,
                details=f"Service experiencing significant issues ({successful_probes}/{probe_count} probes successful)",
                severity="critical",
                uptime_percentage=round(uptime_percentage, 1),
            )

        # Test: Response time SLA
        if self.response_times:
            avg_response_time = sum(self.response_times) / len(self.response_times)
            p95_response_time = sorted(self.response_times)[
                int(len(self.response_times) * 0.95)
            ]

            if p95_response_time < 200:
                self.record(
                    name="Response Time SLA",
                    verdict=TestVerdict.PASS,
                    details=f"Response times within SLA (avg: {avg_response_time:.0f}ms, p95: {p95_response_time:.0f}ms)",
                )
            elif p95_response_time < 1000:
                self.record(
                    name="Response Time Elevated",
                    verdict=TestVerdict.WARNING,
                    details=f"Response times elevated (avg: {avg_response_time:.0f}ms, p95: {p95_response_time:.0f}ms)",
                    severity="low",
                )
            else:
                self.record(
                    name="Response Time SLA Violation",
                    verdict=TestVerdict.FAIL,
                    details=f"Response times exceed SLA (avg: {avg_response_time:.0f}ms, p95: {p95_response_time:.0f}ms)",
                    severity="high",
                )

    async def run_feature_tests(self) -> None:
        """Phase 3: Health endpoint and status page validation."""
        # Test: Health endpoint presence
        if self.health_endpoint:
            self.record(
                name="Health Endpoint",
                verdict=TestVerdict.PASS,
                details=f"Health endpoint found at {self.health_endpoint}",
            )
        else:
            self.record(
                name="Health Endpoint Missing",
                verdict=TestVerdict.WARNING,
                details="No health endpoint detected - consider adding /health or /healthz for monitoring",
                severity="low",
            )

        # Test: Status page presence
        if self.status_page_found:
            self.record(
                name="Status Page",
                verdict=TestVerdict.PASS,
                details="Public status page found (transparency for users during incidents)",
            )
        else:
            self.record(
                name="Status Page Not Found",
                verdict=TestVerdict.WARNING,
                details="No public status page detected - consider adding for incident communication",
                severity="low",
            )
