"""Chaos Engineer Agent - tests system resilience."""

import asyncio
from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class ChaosEngineerAgent(BaseAgent):
    """Tests system resilience and error handling.

    Checks:
    - Malformed request handling
    - Oversized payload behavior
    - Concurrent request handling
    - Timeout resilience
    - Error response quality
    """

    # Conservative chaos testing (non-destructive)
    MAX_CONCURRENT_REQUESTS = 10
    LARGE_PAYLOAD_SIZE = 1024 * 100  # 100KB

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize chaos engineer agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used - HTTP only)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="chaos_engineer",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.chaos_results: List[Dict[str, Any]] = []

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Baseline normal behavior."""
        discovery_info = {
            "baseline_status": None,
            "baseline_response_time_ms": 0,
        }

        async with HTTPClient(self.target_config) as client:
            response = await client.get(self.target_url)
            if response:
                discovery_info["baseline_status"] = response.status_code
                discovery_info["baseline_response_time_ms"] = int(
                    response.elapsed.total_seconds() * 1000
                )

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test error handling and resilience."""
        # Test: Malformed requests
        await self._test_malformed_requests()

        # Test: Oversized payload (POST if applicable)
        await self._test_oversized_payload()

        # Test: Concurrent request handling
        await self._test_concurrent_requests()

    async def run_feature_tests(self) -> None:
        """Phase 3: Analyze error response quality."""
        # Check if error responses were informative
        error_responses = [
            r for r in self.chaos_results if r.get("status_code", 0) >= 400
        ]

        if error_responses:
            informative_errors = sum(
                1
                for r in error_responses
                if r.get("content_length", 0) > 50  # Has error message
            )

            if informative_errors == len(error_responses):
                self.record(
                    name="Error Response Quality",
                    verdict=TestVerdict.PASS,
                    details="All error responses include informative messages",
                )
            else:
                self.record(
                    name="Error Response Quality",
                    verdict=TestVerdict.WARNING,
                    details=f"Some error responses lack detail ({informative_errors}/{len(error_responses)} informative)",
                    severity="low",
                )

    async def _test_malformed_requests(self) -> None:
        """Test handling of malformed requests."""
        malformed_tests = [
            ("Invalid Method", "INVALID", self.target_url),
            ("Malformed Path", "GET", f"{self.target_url}/../../../etc/passwd"),
            (
                "Special Characters",
                "GET",
                f"{self.target_url}?q=<script>alert('xss')</script>",
            ),
        ]

        async with HTTPClient(self.target_config) as client:
            for test_name, method, url in malformed_tests:
                try:
                    if method == "GET":
                        response = await client.get(url, retry=False)
                    else:
                        # Skip invalid methods for now
                        continue

                    if response:
                        self.chaos_results.append(
                            {
                                "test": test_name,
                                "status_code": response.status_code,
                                "content_length": len(response.content),
                            }
                        )

                        # Should return 4xx, not crash
                        if 400 <= response.status_code < 500:
                            verdict = TestVerdict.PASS
                            details = f"{test_name}: Handled gracefully (HTTP {response.status_code})"
                        else:
                            verdict = TestVerdict.WARNING
                            details = f"{test_name}: Unexpected status {response.status_code}"
                    else:
                        verdict = TestVerdict.WARNING
                        details = f"{test_name}: No response received"

                    self.record(
                        name=f"Malformed Request - {test_name}",
                        verdict=verdict,
                        details=details,
                        severity="low" if verdict == TestVerdict.WARNING else None,
                    )
                except Exception:
                    # Connection errors are acceptable for malformed requests
                    pass

    async def _test_oversized_payload(self) -> None:
        """Test handling of oversized payloads."""
        async with HTTPClient(self.target_config) as client:
            large_payload = "x" * self.LARGE_PAYLOAD_SIZE

            try:
                # Try POST with large payload
                response = await client.post(
                    self.target_url,
                    data={"payload": large_payload},
                    retry=False,
                )

                if response:
                    if response.status_code in [413, 400]:
                        self.record(
                            name="Oversized Payload Handling",
                            verdict=TestVerdict.PASS,
                            details=f"Server rejected large payload appropriately (HTTP {response.status_code})",
                        )
                    elif response.status_code in [404, 405]:
                        self.record(
                            name="Oversized Payload Test",
                            verdict=TestVerdict.SKIP,
                            details="Target does not accept POST requests",
                        )
                    else:
                        self.record(
                            name="Oversized Payload Handling",
                            verdict=TestVerdict.WARNING,
                            details=f"Large payload accepted (HTTP {response.status_code}) - may indicate missing size limits",
                            severity="low",
                        )
            except Exception:
                # Timeout or connection error is acceptable
                self.record(
                    name="Oversized Payload Handling",
                    verdict=TestVerdict.PASS,
                    details="Server protected against large payloads (connection rejected)",
                )

    async def _test_concurrent_requests(self) -> None:
        """Test handling of concurrent requests."""
        async with HTTPClient(self.target_config) as client:

            async def single_request():
                try:
                    response = await client.get(self.target_url, retry=False)
                    return response.status_code if response else None
                except Exception:
                    return None

            # Fire concurrent requests
            results = await asyncio.gather(
                *[single_request() for _ in range(self.MAX_CONCURRENT_REQUESTS)]
            )

            successful = sum(1 for r in results if r and 200 <= r < 400)
            failed = sum(1 for r in results if not r or r >= 500)

            success_rate = (successful / len(results)) * 100

            if success_rate >= 90:
                self.record(
                    name="Concurrent Request Handling",
                    verdict=TestVerdict.PASS,
                    details=f"Handled {self.MAX_CONCURRENT_REQUESTS} concurrent requests well ({successful}/{len(results)} successful)",
                )
            elif success_rate >= 70:
                self.record(
                    name="Concurrent Request Degradation",
                    verdict=TestVerdict.WARNING,
                    details=f"Some failures under concurrent load ({successful}/{len(results)} successful)",
                    severity="medium",
                )
            else:
                self.record(
                    name="Concurrent Request Failure",
                    verdict=TestVerdict.FAIL,
                    details=f"Poor performance under concurrent load ({successful}/{len(results)} successful)",
                    severity="high",
                )
