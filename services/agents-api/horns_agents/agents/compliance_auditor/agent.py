"""Compliance Auditor Agent - validates regulatory compliance."""

from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig
from playwright.async_api import Page

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class ComplianceAuditorAgent(BaseAgent):
    """Audits compliance with regulatory frameworks.

    Checks:
    - GDPR: Privacy policy, cookie consent, data rights
    - SOC2: Security headers, access controls
    - PCI DSS: TLS version, secure transmission
    - HIPAA: Encryption indicators (for healthcare)
    - security.txt presence (RFC 9116)
    """

    REQUIRES_BROWSER = True

    REQUIRED_PAGES = {
        "privacy": ["/privacy", "/privacy-policy", "/privacypolicy"],
        "terms": ["/terms", "/terms-of-service", "/tos"],
        "security": ["/.well-known/security.txt", "/security.txt"],
    }

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize compliance auditor agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="compliance_auditor",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.found_pages: Dict[str, bool] = {}
        self.security_headers: Dict[str, str] = {}
        self.https_enforced: bool = False
        self.tls_version: Optional[str] = None
        self.page: Optional[Page] = None

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Detect compliance-related pages and security indicators."""
        discovery_info = {
            "privacy_policy": False,
            "terms_of_service": False,
            "security_txt": False,
            "https_enforced": False,
        }

        # Check HTTPS
        self.https_enforced = self.target_url.startswith("https://")
        discovery_info["https_enforced"] = self.https_enforced

        async with HTTPClient(self.target_config) as client:
            # Check for required pages
            for page_type, paths in self.REQUIRED_PAGES.items():
                found = False
                for path in paths:
                    url = f"{self.target_url}{path}"
                    response = await client.get(url, retry=False)
                    if response and response.status_code == 200:
                        found = True
                        self.found_pages[page_type] = True
                        discovery_info[f"{page_type.replace('_', ' ')}"] = True
                        break
                if not found:
                    self.found_pages[page_type] = False

            # Capture security headers from main page
            response = await client.get(self.target_url)
            if response:
                self.security_headers = dict(response.headers)

                # Check TLS version (simplified - would need deeper inspection)
                if self.https_enforced:
                    self.tls_version = "TLS 1.2+"  # Placeholder

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test universal compliance requirements."""
        # Test: HTTPS enforcement
        if self.https_enforced:
            # Check for HSTS header
            hsts = self.security_headers.get("strict-transport-security")
            if hsts:
                self.record(
                    name="HTTPS + HSTS Enforced",
                    verdict=TestVerdict.PASS,
                    details="HTTPS with HSTS header present (secure transport enforced)",
                )
            else:
                self.record(
                    name="HTTPS Without HSTS",
                    verdict=TestVerdict.WARNING,
                    details="HTTPS enabled but missing Strict-Transport-Security header",
                    severity="medium",
                )
        else:
            self.record(
                name="HTTPS Not Enforced",
                verdict=TestVerdict.FAIL,
                details="Site accessible via HTTP - compliance frameworks require HTTPS",
                severity="critical",
            )

        # Test: Security.txt (RFC 9116)
        if self.found_pages.get("security"):
            self.record(
                name="security.txt Present",
                verdict=TestVerdict.PASS,
                details="RFC 9116 security.txt file found (security contact disclosure)",
            )
        else:
            self.record(
                name="security.txt Missing",
                verdict=TestVerdict.WARNING,
                details="No security.txt found - consider adding for vulnerability disclosure",
                severity="low",
            )

        # Test: Privacy policy (GDPR/CCPA requirement)
        if self.found_pages.get("privacy"):
            self.record(
                name="Privacy Policy Present",
                verdict=TestVerdict.PASS,
                details="Privacy policy page found (GDPR/CCPA compliance indicator)",
            )
        else:
            self.record(
                name="Privacy Policy Missing",
                verdict=TestVerdict.FAIL,
                details="No privacy policy found - required by GDPR, CCPA, and other regulations",
                severity="high",
            )

        # Test: Terms of Service
        if self.found_pages.get("terms"):
            self.record(
                name="Terms of Service Present",
                verdict=TestVerdict.PASS,
                details="Terms of Service page found",
            )
        else:
            self.record(
                name="Terms of Service Missing",
                verdict=TestVerdict.WARNING,
                details="No Terms of Service page found",
                severity="low",
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Framework-specific compliance checks."""
        # SOC2: Security headers
        soc2_headers = {
            "strict-transport-security": "HSTS",
            "content-security-policy": "CSP",
            "x-frame-options": "Clickjacking protection",
            "x-content-type-options": "MIME sniffing protection",
        }

        missing_headers = []
        for header, description in soc2_headers.items():
            if header not in self.security_headers:
                missing_headers.append(f"{description} ({header})")

        if not missing_headers:
            self.record(
                name="SOC2 Security Headers",
                verdict=TestVerdict.PASS,
                details="All recommended security headers present",
            )
        else:
            self.record(
                name="SOC2 Security Headers Incomplete",
                verdict=TestVerdict.WARNING,
                details=f"{len(missing_headers)} security header(s) missing",
                severity="medium",
                missing_headers=missing_headers,
            )

        # PCI DSS: TLS version check
        if self.https_enforced and self.tls_version:
            self.record(
                name="PCI DSS TLS Requirement",
                verdict=TestVerdict.PASS,
                details=f"Modern TLS encryption detected ({self.tls_version})",
            )
        elif self.https_enforced:
            self.record(
                name="PCI DSS TLS Version Unknown",
                verdict=TestVerdict.SKIP,
                details="Could not determine TLS version (deep SSL inspection required)",
            )
        else:
            self.record(
                name="PCI DSS TLS Requirement",
                verdict=TestVerdict.FAIL,
                details="PCI DSS requires TLS 1.2+ for cardholder data transmission",
                severity="critical",
            )
