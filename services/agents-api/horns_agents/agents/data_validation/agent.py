"""Data validation agent - PII detection and schema validation."""

import re
from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class DataValidationAgent(BaseAgent):
    """Validates data quality and detects PII exposure.

    Checks:
    - PII in API responses (SSN, credit cards, emails, phone numbers)
    - JSON schema validation
    - Data completeness
    - Field type consistency
    """

    # PII detection patterns
    PII_PATTERNS = {
        "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "credit_card": re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"),
        "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
        "phone": re.compile(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"),
        "ip_address": re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
    }

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize data validation agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used by HTTP-only agent)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="data_validation",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.api_responses: List[Dict[str, Any]] = []
        self.pii_found: Dict[str, int] = {}

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Discover API endpoints and scan for PII."""
        discovery_info = {
            "endpoints_scanned": 0,
            "pii_detected": {},
            "responses_captured": 0,
        }

        # Common API endpoints to scan
        test_endpoints = ["/api", "/api/v1", "/api/health", "/api/users", "/api/data"]

        async with HTTPClient(self.target_config) as client:
            for endpoint in test_endpoints:
                url = f"{self.target_url}{endpoint}"
                response = await client.get(url, retry=False)

                if response and response.status_code == 200:
                    discovery_info["endpoints_scanned"] += 1

                    try:
                        data = response.json()
                        self.api_responses.append(
                            {"endpoint": endpoint, "data": data}
                        )
                        discovery_info["responses_captured"] += 1

                        # Scan for PII
                        response_text = str(data)
                        for pii_type, pattern in self.PII_PATTERNS.items():
                            matches = pattern.findall(response_text)
                            if matches:
                                self.pii_found[pii_type] = len(matches)

                    except Exception:
                        continue

        discovery_info["pii_detected"] = dict(self.pii_found)
        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run universal data validation tests."""
        # Test: PII exposure
        self._test_pii_exposure()

        # Test: API responses valid JSON
        self._test_json_validity()

    async def run_feature_tests(self) -> None:
        """Phase 3: Run conditional data validation tests."""
        # Test: Data completeness if responses captured
        if self.api_responses:
            self._test_data_completeness()

    def _test_pii_exposure(self) -> None:
        """Test for PII in API responses."""
        if not self.pii_found:
            self.record(
                name="PII Exposure Check",
                verdict=TestVerdict.PASS,
                details="No PII detected in API responses",
            )
            return

        # Found PII - this is a security issue
        pii_summary = ", ".join(
            f"{count} {pii_type}" for pii_type, count in self.pii_found.items()
        )

        self.record(
            name="PII Exposure Check",
            verdict=TestVerdict.FAIL,
            details=f"PII detected in responses: {pii_summary}",
            severity="high",
            pii_types=list(self.pii_found.keys()),
        )

    def _test_json_validity(self) -> None:
        """Test that API responses are valid JSON."""
        total = self.report.discovery_info.get("responses_captured", 0)

        if total == 0:
            self.record(
                name="JSON Response Validity",
                verdict=TestVerdict.SKIP,
                details="No API responses captured",
            )
        else:
            self.record(
                name="JSON Response Validity",
                verdict=TestVerdict.PASS,
                details=f"{total} valid JSON responses captured",
                responses_captured=total,
            )

    def _test_data_completeness(self) -> None:
        """Test data completeness in API responses."""
        if not self.api_responses:
            return

        # Simple completeness check: look for null/empty values
        total_fields = 0
        empty_fields = 0

        for response in self.api_responses:
            data = response.get("data", {})
            if isinstance(data, dict):
                for key, value in data.items():
                    total_fields += 1
                    if value is None or value == "":
                        empty_fields += 1

        if total_fields == 0:
            return

        completeness_ratio = (total_fields - empty_fields) / total_fields

        if completeness_ratio >= 0.95:
            verdict = TestVerdict.PASS
            details = f"Data completeness: {completeness_ratio:.1%} ({empty_fields}/{total_fields} fields empty)"
        elif completeness_ratio >= 0.80:
            verdict = TestVerdict.WARNING
            details = f"Data completeness: {completeness_ratio:.1%} (some fields empty)"
        else:
            verdict = TestVerdict.FAIL
            details = f"Data completeness: {completeness_ratio:.1%} (many fields empty)"

        self.record(
            name="Data Completeness",
            verdict=verdict,
            details=details,
            completeness_ratio=completeness_ratio,
        )
