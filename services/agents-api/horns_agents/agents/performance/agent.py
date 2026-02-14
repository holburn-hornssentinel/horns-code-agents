"""Performance agent - measures Core Web Vitals and performance metrics."""

from typing import Any, Dict, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.config import TargetConfig
from playwright.async_api import Page

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class PerformanceAgent(BaseAgent):
    """Tests performance metrics and Core Web Vitals.

    Measures:
    - Largest Contentful Paint (LCP) - should be < 2.5s
    - Cumulative Layout Shift (CLS) - should be < 0.1
    - Interaction to Next Paint (INP) - should be < 200ms
    - Time to First Byte (TTFB) - should be < 800ms
    - First Contentful Paint (FCP) - should be < 1.8s
    - Total page load time
    """

    REQUIRES_BROWSER = True

    # Performance thresholds (Google's Core Web Vitals)
    THRESHOLDS = {
        "lcp": {"good": 2500, "needs_improvement": 4000},  # ms
        "cls": {"good": 0.1, "needs_improvement": 0.25},  # score
        "inp": {"good": 200, "needs_improvement": 500},  # ms
        "ttfb": {"good": 800, "needs_improvement": 1800},  # ms
        "fcp": {"good": 1800, "needs_improvement": 3000},  # ms
    }

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize performance agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="performance",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.metrics: Dict[str, Any] = {}

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Measure performance metrics."""
        discovery_info = {
            "load_time_ms": 0,
            "metrics": {},
        }

        if not self.browser_manager:
            return discovery_info

        page = await self.browser_manager.new_page()

        try:
            # Measure page load time
            import time

            start_time = time.time()

            await page.goto(
                self.target_url,
                wait_until="networkidle",
                timeout=self.target_config.timeout,
            )

            load_time = (time.time() - start_time) * 1000
            discovery_info["load_time_ms"] = round(load_time, 2)

            # Get performance metrics via CDP
            # Note: This is a simplified version. Full implementation would use
            # Performance API and web-vitals library
            metrics = await page.evaluate("""() => {
                const perfData = performance.getEntriesByType('navigation')[0];
                return {
                    ttfb: perfData ? perfData.responseStart - perfData.requestStart : 0,
                    domContentLoaded: perfData ? perfData.domContentLoadedEventEnd - perfData.fetchStart : 0,
                    loadComplete: perfData ? perfData.loadEventEnd - perfData.fetchStart : 0,
                };
            }""")

            # Get FCP if available
            fcp = await page.evaluate("""() => {
                const fcpEntry = performance.getEntriesByName('first-contentful-paint')[0];
                return fcpEntry ? fcpEntry.startTime : null;
            }""")

            if fcp:
                metrics["fcp"] = round(fcp, 2)

            self.metrics = metrics
            discovery_info["metrics"] = metrics

        finally:
            if page:
                await self.browser_manager.close_page(page)

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run performance tests."""
        # Test: Page load time
        self._test_page_load_time()

        # Test: TTFB
        self._test_ttfb()

        # Test: FCP
        if "fcp" in self.metrics:
            self._test_fcp()

    async def run_feature_tests(self) -> None:
        """Phase 3: Run conditional performance tests."""
        # Additional performance tests based on discovered metrics
        pass

    def _test_page_load_time(self) -> None:
        """Test overall page load time."""
        load_time = self.report.discovery_info.get("load_time_ms", 0)

        if load_time < 3000:
            verdict = TestVerdict.PASS
            details = f"Page loaded in {load_time}ms (< 3s)"
        elif load_time < 5000:
            verdict = TestVerdict.WARNING
            details = f"Page loaded in {load_time}ms (slow, consider optimization)"
        else:
            verdict = TestVerdict.FAIL
            details = f"Page loaded in {load_time}ms (> 5s, very slow)"

        self.record(
            name="Page Load Time",
            verdict=verdict,
            details=details,
            load_time_ms=load_time,
        )

    def _test_ttfb(self) -> None:
        """Test Time to First Byte."""
        ttfb = self.metrics.get("ttfb", 0)

        if ttfb == 0:
            self.record(
                name="Time to First Byte (TTFB)",
                verdict=TestVerdict.SKIP,
                details="TTFB metric not available",
            )
            return

        thresholds = self.THRESHOLDS["ttfb"]

        if ttfb < thresholds["good"]:
            verdict = TestVerdict.PASS
            details = f"TTFB: {ttfb:.0f}ms (good)"
        elif ttfb < thresholds["needs_improvement"]:
            verdict = TestVerdict.WARNING
            details = f"TTFB: {ttfb:.0f}ms (needs improvement)"
        else:
            verdict = TestVerdict.FAIL
            details = f"TTFB: {ttfb:.0f}ms (poor - optimize server response time)"

        self.record(
            name="Time to First Byte (TTFB)",
            verdict=verdict,
            details=details,
            ttfb_ms=ttfb,
        )

    def _test_fcp(self) -> None:
        """Test First Contentful Paint."""
        fcp = self.metrics.get("fcp", 0)

        thresholds = self.THRESHOLDS["fcp"]

        if fcp < thresholds["good"]:
            verdict = TestVerdict.PASS
            details = f"FCP: {fcp:.0f}ms (good)"
        elif fcp < thresholds["needs_improvement"]:
            verdict = TestVerdict.WARNING
            details = f"FCP: {fcp:.0f}ms (needs improvement)"
        else:
            verdict = TestVerdict.FAIL
            details = f"FCP: {fcp:.0f}ms (poor - optimize render-blocking resources)"

        self.record(
            name="First Contentful Paint (FCP)",
            verdict=verdict,
            details=details,
            fcp_ms=fcp,
        )
