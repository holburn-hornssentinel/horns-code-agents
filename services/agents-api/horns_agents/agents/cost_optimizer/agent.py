"""Cost Optimizer Agent - analyzes resource efficiency and cost optimization."""

from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class CostOptimizerAgent(BaseAgent):
    """Analyzes resource efficiency and cost optimization opportunities.

    Checks:
    - Cache-Control headers and caching strategy
    - Compression (gzip, brotli)
    - CDN usage indicators
    - Resource size optimization
    - Redundant requests
    """

    # Known CDN providers by header signatures
    CDN_INDICATORS = {
        "cf-ray": "Cloudflare",
        "x-amz-cf-id": "Amazon CloudFront",
        "x-cdn": "Generic CDN",
        "x-cache": "CDN/Proxy",
        "server": ["cloudflare", "cloudfront"],
    }

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize cost optimizer agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used - HTTP only)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="cost_optimizer",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.response_data: Dict[str, Any] = {}
        self.cdn_detected: Optional[str] = None
        self.optimization_opportunities: List[str] = []

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Analyze response for optimization indicators."""
        discovery_info = {
            "cdn_detected": None,
            "compression": None,
            "cache_control": None,
            "response_size_bytes": 0,
        }

        async with HTTPClient(self.target_config) as client:
            response = await client.get(self.target_url)

            if response:
                headers = response.headers

                # Detect CDN
                for header, cdn_name in self.CDN_INDICATORS.items():
                    if header in headers:
                        if isinstance(cdn_name, list):
                            for name in cdn_name:
                                if name in headers[header].lower():
                                    self.cdn_detected = name.title()
                                    break
                        else:
                            self.cdn_detected = cdn_name
                        if self.cdn_detected:
                            break

                discovery_info["cdn_detected"] = self.cdn_detected

                # Detect compression
                content_encoding = headers.get("content-encoding", "").lower()
                if "br" in content_encoding:
                    discovery_info["compression"] = "brotli"
                elif "gzip" in content_encoding:
                    discovery_info["compression"] = "gzip"
                else:
                    discovery_info["compression"] = "none"

                # Cache control
                cache_control = headers.get("cache-control")
                discovery_info["cache_control"] = cache_control

                # Response size
                discovery_info["response_size_bytes"] = len(response.content)

                self.response_data = {
                    "headers": dict(headers),
                    "size_bytes": len(response.content),
                    "compression": discovery_info["compression"],
                    "cdn": self.cdn_detected,
                    "cache_control": cache_control,
                }

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test caching, compression, and CDN configuration."""
        # Test: Compression
        compression = self.response_data.get("compression")
        if compression == "brotli":
            self.record(
                name="Compression - Brotli",
                verdict=TestVerdict.PASS,
                details="Optimal compression enabled (Brotli is more efficient than gzip)",
            )
        elif compression == "gzip":
            self.record(
                name="Compression - Gzip",
                verdict=TestVerdict.PASS,
                details="Compression enabled (consider upgrading to Brotli for better efficiency)",
            )
        else:
            size_kb = self.response_data.get("size_bytes", 0) / 1024
            if size_kb > 5:
                self.record(
                    name="Compression Not Enabled",
                    verdict=TestVerdict.WARNING,
                    details=f"No compression detected for {size_kb:.1f}KB response - enabling gzip/brotli could reduce bandwidth costs",
                    severity="medium",
                )
                self.optimization_opportunities.append(
                    f"Enable compression (could save ~{size_kb * 0.7:.1f}KB per request)"
                )
            else:
                self.record(
                    name="Compression",
                    verdict=TestVerdict.PASS,
                    details=f"Response too small ({size_kb:.1f}KB) to benefit from compression",
                )

        # Test: Cache-Control
        cache_control = self.response_data.get("cache_control")
        if cache_control:
            if "no-cache" in cache_control or "no-store" in cache_control:
                self.record(
                    name="Cache-Control - Disabled",
                    verdict=TestVerdict.WARNING,
                    details=f"Caching disabled ({cache_control}) - may increase server load and costs",
                    severity="low",
                )
                self.optimization_opportunities.append(
                    "Enable caching for static resources to reduce origin requests"
                )
            elif "max-age" in cache_control or "s-maxage" in cache_control:
                self.record(
                    name="Cache-Control - Configured",
                    verdict=TestVerdict.PASS,
                    details=f"Caching policy configured: {cache_control}",
                )
            else:
                self.record(
                    name="Cache-Control - Present",
                    verdict=TestVerdict.PASS,
                    details=f"Cache-Control header present: {cache_control}",
                )
        else:
            self.record(
                name="Cache-Control Missing",
                verdict=TestVerdict.WARNING,
                details="No Cache-Control header - browser/CDN caching may not be optimized",
                severity="low",
            )
            self.optimization_opportunities.append(
                "Add Cache-Control headers to reduce repeated requests"
            )

        # Test: CDN usage
        if self.cdn_detected:
            self.record(
                name="CDN Detection",
                verdict=TestVerdict.PASS,
                details=f"CDN detected: {self.cdn_detected} - reduces latency and origin costs",
                cdn_provider=self.cdn_detected,
            )
        else:
            self.record(
                name="CDN Not Detected",
                verdict=TestVerdict.WARNING,
                details="No CDN indicators found - consider using a CDN to reduce bandwidth costs and improve global performance",
                severity="low",
            )
            self.optimization_opportunities.append(
                "Consider using a CDN (Cloudflare, CloudFront, Fastly)"
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Generate optimization recommendations."""
        if self.optimization_opportunities:
            self.record(
                name="Cost Optimization Opportunities",
                verdict=TestVerdict.WARNING,
                details=f"{len(self.optimization_opportunities)} optimization(s) identified",
                severity="low",
                opportunities=self.optimization_opportunities,
            )
        else:
            self.record(
                name="Cost Optimization",
                verdict=TestVerdict.PASS,
                details="Resource delivery is well-optimized",
            )
