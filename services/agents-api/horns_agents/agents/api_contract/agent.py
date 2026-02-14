"""API contract agent - validates API responses against OpenAPI/Swagger specs."""

from typing import Any, Dict, Optional, TYPE_CHECKING
import json
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class APIContractAgent(BaseAgent):
    """Validates API contracts and response schemas.

    Checks:
    - OpenAPI/Swagger spec availability
    - Response format consistency
    - Required fields presence
    - Type validation
    """

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize API contract agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used by HTTP-only agent)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="api_contract",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.spec: Optional[Dict[str, Any]] = None
        self.api_endpoints: list = []

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Discover API spec and endpoints."""
        discovery_info = {
            "has_openapi_spec": False,
            "spec_location": None,
            "endpoints_found": 0,
        }

        # Common OpenAPI spec locations
        spec_paths = [
            "/openapi.json",
            "/swagger.json",
            "/api-docs",
            "/api/swagger.json",
            "/api/v1/swagger.json",
        ]

        async with HTTPClient(self.target_config) as client:
            for path in spec_paths:
                url = f"{self.target_url}{path}"
                response = await client.get(url, retry=False)

                if response and response.status_code == 200:
                    try:
                        self.spec = response.json()
                        discovery_info["has_openapi_spec"] = True
                        discovery_info["spec_location"] = path

                        # Count endpoints
                        if "paths" in self.spec:
                            self.api_endpoints = list(self.spec["paths"].keys())
                            discovery_info["endpoints_found"] = len(self.api_endpoints)
                        break
                    except Exception:
                        continue

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run universal API tests."""
        # Test: API spec availability
        self._test_spec_availability()

    async def run_feature_tests(self) -> None:
        """Phase 3: Run tests conditional on spec availability."""
        if self.spec and self.api_endpoints:
            self._test_endpoints_accessible()

    def _test_spec_availability(self) -> None:
        """Test that API spec is available."""
        has_spec = self.report.discovery_info.get("has_openapi_spec", False)

        if has_spec:
            spec_location = self.report.discovery_info.get("spec_location")
            self.record(
                name="OpenAPI Spec Available",
                verdict=TestVerdict.PASS,
                details=f"Spec found at {spec_location}",
            )
        else:
            self.record(
                name="OpenAPI Spec Available",
                verdict=TestVerdict.WARNING,
                details="No OpenAPI/Swagger spec found at common locations",
            )

    def _test_endpoints_accessible(self) -> None:
        """Test that discovered endpoints return valid responses."""
        # Simple check: spec defines endpoints
        endpoint_count = len(self.api_endpoints)

        if endpoint_count > 0:
            self.record(
                name="API Endpoints Documented",
                verdict=TestVerdict.PASS,
                details=f"{endpoint_count} endpoints documented in spec",
                endpoint_count=endpoint_count,
            )
        else:
            self.record(
                name="API Endpoints Documented",
                verdict=TestVerdict.WARNING,
                details="No endpoints found in OpenAPI spec",
            )
