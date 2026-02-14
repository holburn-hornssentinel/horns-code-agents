"""Tests for ComplianceAuditorAgent."""

import pytest
import respx
from httpx import Response
from unittest.mock import AsyncMock
from horns_agents.agents.compliance_auditor import ComplianceAuditorAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def compliance_auditor_agent(target_config, mock_browser_manager):
    """Create ComplianceAuditorAgent for testing."""
    return ComplianceAuditorAgent(
        target_config=target_config,
        browser_manager=mock_browser_manager,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestComplianceAuditorAgent:
    """Tests for ComplianceAuditorAgent."""

    async def test_initialization(self, compliance_auditor_agent, target_config):
        """Should initialize with correct config."""
        assert compliance_auditor_agent.agent_name == "compliance_auditor"
        assert compliance_auditor_agent.target_url == target_config.url
        assert compliance_auditor_agent.REQUIRES_BROWSER is True

    @respx.mock
    async def test_discover_detects_https(self, compliance_auditor_agent):
        """Should detect HTTPS usage."""
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await compliance_auditor_agent.discover()

        assert discovery["https_enforced"] is True

    @respx.mock
    async def test_discover_finds_privacy_policy(self, compliance_auditor_agent):
        """Should detect privacy policy page."""
        respx.get("https://example.com/privacy").mock(
            return_value=Response(200, text="<html>Privacy Policy</html>")
        )
        respx.get("https://example.com").mock(return_value=Response(200))
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await compliance_auditor_agent.discover()

        assert discovery["privacy"] is True

    @respx.mock
    async def test_discover_tries_multiple_privacy_paths(
        self, compliance_auditor_agent
    ):
        """Should check multiple privacy policy paths."""
        respx.get("https://example.com/privacy").mock(return_value=Response(404))
        respx.get("https://example.com/privacy-policy").mock(
            return_value=Response(200, text="Privacy Policy")
        )
        respx.get("https://example.com").mock(return_value=Response(200))
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await compliance_auditor_agent.discover()

        assert discovery["privacy"] is True

    @respx.mock
    async def test_discover_finds_terms_of_service(self, compliance_auditor_agent):
        """Should detect terms of service page."""
        respx.get("https://example.com/terms").mock(
            return_value=Response(200, text="Terms of Service")
        )
        respx.get("https://example.com").mock(return_value=Response(200))
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await compliance_auditor_agent.discover()

        assert discovery["terms"] is True

    @respx.mock
    async def test_discover_finds_security_txt(self, compliance_auditor_agent):
        """Should detect security.txt file."""
        respx.get("https://example.com/.well-known/security.txt").mock(
            return_value=Response(200, text="Contact: security@example.com")
        )
        respx.get("https://example.com").mock(return_value=Response(200))
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await compliance_auditor_agent.discover()

        assert discovery["security"] is True

    @respx.mock
    async def test_universal_tests_pass_https_with_hsts(
        self, compliance_auditor_agent
    ):
        """Should pass when HTTPS is enforced with HSTS."""
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000"
        }

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        https_test = next(
            (r for r in results if "HTTPS + HSTS" in r.name), None
        )
        assert https_test is not None
        assert https_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_universal_tests_warning_https_no_hsts(
        self, compliance_auditor_agent
    ):
        """Should warn when HTTPS is enabled but HSTS is missing."""
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {}

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        https_test = next(
            (r for r in results if "HTTPS Without HSTS" in r.name), None
        )
        assert https_test is not None
        assert https_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_universal_tests_fail_no_https(self, compliance_auditor_agent):
        """Should fail when HTTPS is not enforced."""
        compliance_auditor_agent.https_enforced = False

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        https_test = next(
            (r for r in results if "HTTPS Not Enforced" in r.name), None
        )
        assert https_test is not None
        assert https_test.verdict == TestVerdict.FAIL

    @respx.mock
    async def test_universal_tests_pass_security_txt(self, compliance_auditor_agent):
        """Should pass when security.txt is present."""
        compliance_auditor_agent.found_pages = {"security": True}
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000"
        }

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        security_txt_test = next(
            (r for r in results if "security.txt Present" in r.name), None
        )
        assert security_txt_test is not None
        assert security_txt_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_universal_tests_warning_no_security_txt(
        self, compliance_auditor_agent
    ):
        """Should warn when security.txt is missing."""
        compliance_auditor_agent.found_pages = {"security": False}
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000"
        }

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        security_txt_test = next(
            (r for r in results if "security.txt Missing" in r.name), None
        )
        assert security_txt_test is not None
        assert security_txt_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_universal_tests_pass_privacy_policy(self, compliance_auditor_agent):
        """Should pass when privacy policy is present."""
        compliance_auditor_agent.found_pages = {"privacy": True}
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000"
        }

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        privacy_test = next(
            (r for r in results if "Privacy Policy Present" in r.name), None
        )
        assert privacy_test is not None
        assert privacy_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_universal_tests_fail_no_privacy_policy(
        self, compliance_auditor_agent
    ):
        """Should fail when privacy policy is missing."""
        compliance_auditor_agent.found_pages = {"privacy": False}
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000"
        }

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        privacy_test = next(
            (r for r in results if "Privacy Policy Missing" in r.name), None
        )
        assert privacy_test is not None
        assert privacy_test.verdict == TestVerdict.FAIL

    @respx.mock
    async def test_universal_tests_pass_terms_of_service(
        self, compliance_auditor_agent
    ):
        """Should pass when terms of service is present."""
        compliance_auditor_agent.found_pages = {"terms": True}
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000"
        }

        await compliance_auditor_agent.run_universal_tests()

        results = compliance_auditor_agent.report.test_results
        terms_test = next(
            (r for r in results if "Terms of Service Present" in r.name), None
        )
        assert terms_test is not None
        assert terms_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_pass_all_security_headers(
        self, compliance_auditor_agent
    ):
        """Should pass when all SOC2 security headers are present."""
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000",
            "content-security-policy": "default-src 'self'",
            "x-frame-options": "DENY",
            "x-content-type-options": "nosniff",
        }

        await compliance_auditor_agent.run_feature_tests()

        results = compliance_auditor_agent.report.test_results
        soc2_test = next(
            (r for r in results if "SOC2 Security Headers" in r.name and "Incomplete" not in r.name),
            None,
        )
        assert soc2_test is not None
        assert soc2_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_warning_missing_security_headers(
        self, compliance_auditor_agent
    ):
        """Should warn when some SOC2 security headers are missing."""
        compliance_auditor_agent.security_headers = {
            "strict-transport-security": "max-age=31536000",
            # Missing CSP, X-Frame-Options, X-Content-Type-Options
        }

        await compliance_auditor_agent.run_feature_tests()

        results = compliance_auditor_agent.report.test_results
        soc2_test = next(
            (r for r in results if "SOC2 Security Headers Incomplete" in r.name), None
        )
        assert soc2_test is not None
        assert soc2_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_feature_tests_pass_pci_dss_tls(self, compliance_auditor_agent):
        """Should pass PCI DSS TLS check when HTTPS is enforced."""
        compliance_auditor_agent.https_enforced = True
        compliance_auditor_agent.tls_version = "TLS 1.2+"
        compliance_auditor_agent.security_headers = {}

        await compliance_auditor_agent.run_feature_tests()

        results = compliance_auditor_agent.report.test_results
        pci_test = next(
            (r for r in results if "PCI DSS TLS Requirement" in r.name and "Unknown" not in r.name and "fail" not in r.verdict.value),
            None,
        )
        assert pci_test is not None
        assert pci_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_feature_tests_fail_pci_dss_no_https(self, compliance_auditor_agent):
        """Should fail PCI DSS check when HTTPS is not enforced."""
        compliance_auditor_agent.https_enforced = False
        compliance_auditor_agent.security_headers = {}

        await compliance_auditor_agent.run_feature_tests()

        results = compliance_auditor_agent.report.test_results
        pci_test = next(
            (r for r in results if "PCI DSS TLS Requirement" in r.name and "fail" in r.verdict.value),
            None,
        )
        assert pci_test is not None
        assert pci_test.verdict == TestVerdict.FAIL

    @respx.mock
    async def test_full_execution_flow(self, compliance_auditor_agent):
        """Should execute full agent flow."""
        # Mock responses
        respx.get("https://example.com/privacy").mock(
            return_value=Response(200, text="Privacy Policy")
        )
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                json={"status": "ok"},
                headers={"strict-transport-security": "max-age=31536000"},
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        report = await compliance_auditor_agent.execute()

        assert report.agent_name == "compliance_auditor"
        assert report.summary["total"] >= 4  # HTTPS, privacy, terms, security.txt
        assert "https_enforced" in report.discovery_info
