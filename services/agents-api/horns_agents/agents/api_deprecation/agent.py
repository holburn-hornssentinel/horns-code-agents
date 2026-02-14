"""API Deprecation Agent - validates API versioning and sunset headers."""

from typing import Any, Dict, List, Optional, TYPE_CHECKING
from datetime import datetime
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class APIDeprecationAgent(BaseAgent):
    """Scans for deprecated API endpoints and sunset policies.

    Checks:
    - Deprecation and Sunset headers (RFC 8594)
    - API versioning scheme detection
    - Legacy endpoint identification
    - Sunset timeline validation
    """

    # Common API paths to check
    API_PATHS = [
        "/api",
        "/api/v1",
        "/api/v2",
        "/api/v3",
        "/v1",
        "/v2",
        "/v3",
        "/graphql",
        "/rest",
    ]

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize API deprecation agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used - HTTP only)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="api_deprecation",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.api_endpoints: List[Dict[str, Any]] = []
        self.deprecated_endpoints: List[Dict[str, Any]] = []
        self.versioning_scheme: Optional[str] = None

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Discover API endpoints and versioning scheme."""
        discovery_info = {
            "api_endpoints_found": [],
            "versioning_scheme": None,
            "has_openapi": False,
        }

        async with HTTPClient(self.target_config) as client:
            # Check for OpenAPI/Swagger spec
            openapi_paths = ["/openapi.json", "/swagger.json", "/api-docs"]
            for path in openapi_paths:
                url = f"{self.target_url}{path}"
                response = await client.get(url, retry=False)
                if response and response.status_code == 200:
                    discovery_info["has_openapi"] = True
                    break

            # Probe common API paths
            for path in self.API_PATHS:
                url = f"{self.target_url}{path}"
                response = await client.get(url, retry=False)

                if response and response.status_code in [200, 401, 403]:
                    endpoint_info = {
                        "path": path,
                        "status_code": response.status_code,
                        "deprecation": response.headers.get("Deprecation"),
                        "sunset": response.headers.get("Sunset"),
                        "api_version": response.headers.get("API-Version"),
                    }

                    self.api_endpoints.append(endpoint_info)
                    discovery_info["api_endpoints_found"].append(path)

                    # Detect versioning scheme
                    if "/v1" in path or "/v2" in path or "/v3" in path:
                        self.versioning_scheme = "path"
                        discovery_info["versioning_scheme"] = "path"
                    elif endpoint_info["api_version"]:
                        self.versioning_scheme = "header"
                        discovery_info["versioning_scheme"] = "header"

                    # Track deprecated endpoints
                    if endpoint_info["deprecation"] or endpoint_info["sunset"]:
                        self.deprecated_endpoints.append(endpoint_info)

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test API versioning and deprecation headers."""
        # Test: API versioning scheme
        if not self.api_endpoints:
            self.record(
                name="API Endpoints Not Found",
                verdict=TestVerdict.SKIP,
                details="No API endpoints detected at common paths",
            )
            return

        if self.versioning_scheme:
            self.record(
                name="API Versioning Scheme",
                verdict=TestVerdict.PASS,
                details=f"API versioning detected: {self.versioning_scheme}-based versioning",
                versioning_scheme=self.versioning_scheme,
            )
        else:
            self.record(
                name="API Versioning Scheme",
                verdict=TestVerdict.WARNING,
                details="No clear API versioning scheme detected - may complicate deprecation management",
                severity="low",
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Validate deprecation headers and sunset timelines."""
        if not self.deprecated_endpoints:
            self.record(
                name="Deprecated API Endpoints",
                verdict=TestVerdict.PASS,
                details="No deprecated endpoints detected (no Deprecation or Sunset headers found)",
            )
            return

        # Test: Sunset header validation
        for endpoint in self.deprecated_endpoints:
            sunset_date = endpoint.get("sunset")

            if sunset_date:
                try:
                    # Parse Sunset header (RFC 8594 - HTTP date format)
                    sunset_dt = datetime.strptime(
                        sunset_date, "%a, %d %b %Y %H:%M:%S GMT"
                    )
                    days_until_sunset = (sunset_dt - datetime.utcnow()).days

                    if days_until_sunset < 0:
                        verdict = TestVerdict.FAIL
                        severity = "high"
                        details = f"Endpoint {endpoint['path']} is past sunset date ({sunset_date})"
                    elif days_until_sunset < 30:
                        verdict = TestVerdict.WARNING
                        severity = "medium"
                        details = f"Endpoint {endpoint['path']} sunsets in {days_until_sunset} days ({sunset_date})"
                    else:
                        verdict = TestVerdict.PASS
                        severity = None
                        details = f"Endpoint {endpoint['path']} has proper sunset timeline ({days_until_sunset} days remaining)"

                    self.record(
                        name=f"Sunset Policy - {endpoint['path']}",
                        verdict=verdict,
                        details=details,
                        severity=severity,
                        sunset_date=sunset_date,
                        days_remaining=days_until_sunset,
                    )
                except ValueError:
                    self.record(
                        name=f"Sunset Header Format - {endpoint['path']}",
                        verdict=TestVerdict.WARNING,
                        details=f"Invalid Sunset header format: {sunset_date} (should be RFC 1123 HTTP date)",
                        severity="low",
                    )
            elif endpoint.get("deprecation"):
                self.record(
                    name=f"Deprecation Warning - {endpoint['path']}",
                    verdict=TestVerdict.WARNING,
                    details=f"Endpoint marked as deprecated but no Sunset date provided",
                    severity="medium",
                )
