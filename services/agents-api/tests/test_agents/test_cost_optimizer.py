"""Tests for CostOptimizerAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.cost_optimizer import CostOptimizerAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def cost_optimizer_agent(target_config):
    """Create CostOptimizerAgent for testing."""
    return CostOptimizerAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestCostOptimizerAgent:
    """Tests for CostOptimizerAgent."""

    async def test_initialization(self, cost_optimizer_agent, target_config):
        """Should initialize with correct config."""
        assert cost_optimizer_agent.agent_name == "cost_optimizer"
        assert cost_optimizer_agent.target_url == target_config.url
        assert cost_optimizer_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_detects_cloudflare_cdn(self, cost_optimizer_agent):
        """Should detect Cloudflare CDN."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                json={"status": "ok"},
                headers={"cf-ray": "12345-ORD"},
            )
        )

        discovery = await cost_optimizer_agent.discover()

        assert discovery["cdn_detected"] == "Cloudflare"
        assert cost_optimizer_agent.cdn_detected == "Cloudflare"

    @respx.mock
    async def test_discover_detects_cloudfront_cdn(self, cost_optimizer_agent):
        """Should detect CloudFront CDN."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                json={"status": "ok"},
                headers={"x-amz-cf-id": "abc123"},
            )
        )

        discovery = await cost_optimizer_agent.discover()

        assert discovery["cdn_detected"] == "Amazon CloudFront"

    @respx.mock
    async def test_discover_detects_brotli_compression(self, cost_optimizer_agent):
        """Should detect Brotli compression."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                content=b"compressed",
                headers={"content-encoding": "br"},
            )
        )

        discovery = await cost_optimizer_agent.discover()

        assert discovery["compression"] == "brotli"

    @respx.mock
    async def test_discover_detects_gzip_compression(self, cost_optimizer_agent):
        """Should detect Gzip compression."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                content=b"compressed",
                headers={"content-encoding": "gzip"},
            )
        )

        discovery = await cost_optimizer_agent.discover()

        assert discovery["compression"] == "gzip"

    @respx.mock
    async def test_discover_detects_no_compression(self, cost_optimizer_agent):
        """Should detect absence of compression."""
        respx.get("https://example.com").mock(
            return_value=Response(200, content=b"x" * 10000)
        )

        discovery = await cost_optimizer_agent.discover()

        assert discovery["compression"] == "none"

    @respx.mock
    async def test_discover_detects_cache_control(self, cost_optimizer_agent):
        """Should detect Cache-Control headers."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                json={"data": "test"},
                headers={"cache-control": "max-age=3600"},
            )
        )

        discovery = await cost_optimizer_agent.discover()

        assert discovery["cache_control"] == "max-age=3600"

    @respx.mock
    async def test_compression_pass_brotli(self, cost_optimizer_agent):
        """Should pass when Brotli compression is enabled."""
        cost_optimizer_agent.response_data = {
            "compression": "brotli",
            "size_bytes": 10000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        compression_test = next(
            (r for r in results if "Brotli" in r.name), None
        )
        assert compression_test is not None
        assert compression_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_compression_pass_gzip(self, cost_optimizer_agent):
        """Should pass when Gzip compression is enabled."""
        cost_optimizer_agent.response_data = {
            "compression": "gzip",
            "size_bytes": 10000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        compression_test = next(
            (r for r in results if "Gzip" in r.name), None
        )
        assert compression_test is not None
        assert compression_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_compression_warning_large_uncompressed(self, cost_optimizer_agent):
        """Should warn when large response is uncompressed."""
        cost_optimizer_agent.response_data = {
            "compression": "none",
            "size_bytes": 10000,  # 10KB, above 5KB threshold
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        compression_test = next(
            (r for r in results if "Compression Not Enabled" in r.name), None
        )
        assert compression_test is not None
        assert compression_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_compression_pass_small_uncompressed(self, cost_optimizer_agent):
        """Should pass when small response is uncompressed."""
        cost_optimizer_agent.response_data = {
            "compression": "none",
            "size_bytes": 2000,  # 2KB, below threshold
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        compression_test = next(
            (r for r in results if "Compression" in r.name), None
        )
        assert compression_test is not None
        assert compression_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_cache_control_pass_with_max_age(self, cost_optimizer_agent):
        """Should pass when Cache-Control has max-age."""
        cost_optimizer_agent.response_data = {
            "cache_control": "max-age=3600",
            "compression": "gzip",
            "size_bytes": 1000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        cache_test = next(
            (r for r in results if "Cache-Control - Configured" in r.name), None
        )
        assert cache_test is not None
        assert cache_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_cache_control_warning_no_cache(self, cost_optimizer_agent):
        """Should warn when caching is disabled."""
        cost_optimizer_agent.response_data = {
            "cache_control": "no-cache, no-store",
            "compression": "gzip",
            "size_bytes": 1000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        cache_test = next(
            (r for r in results if "Cache-Control - Disabled" in r.name), None
        )
        assert cache_test is not None
        assert cache_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_cache_control_warning_missing(self, cost_optimizer_agent):
        """Should warn when Cache-Control header is missing."""
        cost_optimizer_agent.response_data = {
            "cache_control": None,
            "compression": "gzip",
            "size_bytes": 1000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        cache_test = next(
            (r for r in results if "Cache-Control Missing" in r.name), None
        )
        assert cache_test is not None
        assert cache_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_cdn_detection_pass(self, cost_optimizer_agent):
        """Should pass when CDN is detected."""
        cost_optimizer_agent.cdn_detected = "Cloudflare"
        cost_optimizer_agent.response_data = {
            "cdn": "Cloudflare",
            "compression": "gzip",
            "size_bytes": 1000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        cdn_test = next(
            (r for r in results if "CDN Detection" in r.name), None
        )
        assert cdn_test is not None
        assert cdn_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_cdn_detection_warning(self, cost_optimizer_agent):
        """Should warn when no CDN is detected."""
        cost_optimizer_agent.cdn_detected = None
        cost_optimizer_agent.response_data = {
            "cdn": None,
            "compression": "gzip",
            "size_bytes": 1000,
        }

        await cost_optimizer_agent.run_universal_tests()

        results = cost_optimizer_agent.report.test_results
        cdn_test = next(
            (r for r in results if "CDN Not Detected" in r.name), None
        )
        assert cdn_test is not None
        assert cdn_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_feature_tests_pass_no_opportunities(self, cost_optimizer_agent):
        """Should pass when no optimization opportunities found."""
        cost_optimizer_agent.optimization_opportunities = []

        await cost_optimizer_agent.run_feature_tests()

        results = cost_optimizer_agent.report.test_results
        oppty_test = next(
            (r for r in results if "Cost Optimization" in r.name), None
        )
        assert oppty_test is not None
        assert oppty_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_warning_with_opportunities(self, cost_optimizer_agent):
        """Should warn when optimization opportunities exist."""
        cost_optimizer_agent.optimization_opportunities = [
            "Enable compression",
            "Add Cache-Control headers",
            "Consider using a CDN",
        ]

        await cost_optimizer_agent.run_feature_tests()

        results = cost_optimizer_agent.report.test_results
        oppty_test = next(
            (r for r in results if "Optimization Opportunities" in r.name), None
        )
        assert oppty_test is not None
        assert oppty_test.verdict == TestVerdict.WARNING
        assert "3 optimization(s) identified" in oppty_test.details

    @respx.mock
    async def test_full_execution_flow(self, cost_optimizer_agent):
        """Should execute full agent flow."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                json={"status": "ok"},
                headers={
                    "cf-ray": "12345",
                    "content-encoding": "br",
                    "cache-control": "max-age=3600",
                },
            )
        )

        report = await cost_optimizer_agent.execute()

        assert report.agent_name == "cost_optimizer"
        assert report.summary["total"] >= 3  # Compression, cache, CDN
        assert "cdn_detected" in report.discovery_info
