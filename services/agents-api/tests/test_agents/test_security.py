"""Tests for security agent."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from horns_agents.agents.security import SecurityAgent
from horns_agents.core.base_agent import TestVerdict
from horns_agents.core.config import BrowserConfig, TargetConfig


@pytest.fixture
def security_agent():
    """Create security agent for testing."""
    target_config = TargetConfig.from_url("https://example.com")
    return SecurityAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestSecurityAgent:
    """Tests for SecurityAgent."""

    async def test_initialization(self, security_agent):
        """Should initialize with correct config."""
        assert security_agent.target_url == "https://example.com"
        assert security_agent.agent_name == "security"
        assert security_agent.headers == {}

    async def test_test_https_pass(self, security_agent):
        """Should pass when site uses HTTPS."""
        security_agent.report.discovery_info = {"uses_https": True}
        security_agent._test_https()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS
        assert "HTTPS" in results[0].name

    async def test_test_https_fail(self, security_agent):
        """Should fail when site doesn't use HTTPS."""
        security_agent.report.discovery_info = {"uses_https": False}
        security_agent._test_https()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.FAIL
        assert results[0].metadata.get("severity") == "high"

    async def test_test_security_headers_all_present(self, security_agent):
        """Should pass when all security headers present."""
        security_agent.headers = {
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "X-Content-Type-Options": "nosniff",
        }

        security_agent._test_security_headers()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS
        assert "3/3" in results[0].details

    async def test_test_security_headers_partial(self, security_agent):
        """Should pass when threshold met (2/3)."""
        security_agent.headers = {
            "X-Frame-Options": "SAMEORIGIN",
            "Referrer-Policy": "no-referrer",
            # Missing X-Content-Type-Options
        }

        security_agent._test_security_headers()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS
        assert "2/3" in results[0].details

    async def test_test_security_headers_insufficient(self, security_agent):
        """Should fail when threshold not met."""
        security_agent.headers = {
            "X-Frame-Options": "ALLOWALL",  # Invalid
            # Missing other headers
        }

        security_agent._test_security_headers()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.FAIL
        assert "Missing" in results[0].details

    async def test_test_x_content_type_options_present(self, security_agent):
        """Should pass when X-Content-Type-Options is nosniff."""
        security_agent.headers = {"X-Content-Type-Options": "nosniff"}

        security_agent._test_x_content_type_options()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS

    async def test_test_x_content_type_options_missing(self, security_agent):
        """Should warn when X-Content-Type-Options missing."""
        security_agent.headers = {}

        security_agent._test_x_content_type_options()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING

    async def test_test_csp_with_safe_policy(self, security_agent):
        """Should pass when CSP configured safely."""
        security_agent.headers = {
            "Content-Security-Policy": "default-src 'self'; script-src 'self'"
        }

        security_agent._test_csp()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS

    async def test_test_csp_with_unsafe_directives(self, security_agent):
        """Should warn when CSP contains unsafe directives."""
        security_agent.headers = {
            "Content-Security-Policy": "default-src 'self' 'unsafe-inline'"
        }

        security_agent._test_csp()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert "unsafe" in results[0].details.lower()

    async def test_test_csp_not_configured(self, security_agent):
        """Should skip when CSP not present."""
        security_agent.headers = {}

        security_agent._test_csp()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP

    async def test_test_hsts_present(self, security_agent):
        """Should pass when HSTS configured."""
        security_agent.headers = {
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains"
        }

        security_agent._test_hsts()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS

    async def test_test_hsts_missing(self, security_agent):
        """Should warn when HSTS missing."""
        security_agent.headers = {}

        security_agent._test_hsts()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert "SSL stripping" in results[0].details

    async def test_test_hsts_missing_max_age(self, security_agent):
        """Should warn when HSTS missing max-age."""
        security_agent.headers = {"Strict-Transport-Security": "includeSubDomains"}

        security_agent._test_hsts()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert "max-age" in results[0].details

    async def test_lower_headers(self, security_agent):
        """Should normalize header keys to lowercase."""
        security_agent.headers = {
            "X-Frame-Options": "DENY",
            "Content-Type": "text/html",
        }

        lower = security_agent._lower_headers()

        assert "x-frame-options" in lower
        assert "content-type" in lower
        assert lower["x-frame-options"] == "DENY"

    async def test_remediation_on_https_fail(self, security_agent):
        """Should include structured remediation on HTTPS failure."""
        security_agent.report.discovery_info = {"uses_https": False}
        security_agent._test_https()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.FAIL
        assert results[0].remediation is not None
        assert "HTTPS" in results[0].remediation.description
        assert results[0].remediation.severity.value == "high"
        assert results[0].remediation.cwe_id == "CWE-319"
        assert results[0].remediation.fix_snippet is not None
        assert len(results[0].remediation.references) > 0

    async def test_remediation_on_hsts_warning(self, security_agent):
        """Should include structured remediation on HSTS warning."""
        security_agent.headers = {}
        security_agent._test_hsts()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert results[0].remediation is not None
        assert "HSTS" in results[0].remediation.description
        assert results[0].remediation.severity.value == "medium"
        assert results[0].remediation.cwe_id == "CWE-319"
        assert results[0].remediation.fix_snippet is not None

    async def test_remediation_on_x_content_type_warning(self, security_agent):
        """Should include structured remediation on X-Content-Type-Options warning."""
        security_agent.headers = {}
        security_agent._test_x_content_type_options()

        results = security_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert results[0].remediation is not None
        assert "nosniff" in results[0].remediation.description
        assert results[0].remediation.cwe_id == "CWE-16"
        assert results[0].remediation.fix_snippet is not None
