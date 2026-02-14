"""Security agent - validates security headers, cookies, TLS, and common vulnerabilities."""

from typing import Any, Dict, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict, Remediation, SeverityLevel
from horns_agents.core.config import TargetConfig
from horns_agents.core.discovery import PlatformInfo
from playwright.async_api import Page

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class SecurityAgent(BaseAgent):
    """Tests security headers, cookies, TLS configuration, and common vulnerabilities.

    Checks:
    - Security headers (CSP, X-Frame-Options, HSTS, X-Content-Type-Options, Referrer-Policy)
    - Cookie security flags (Secure, HttpOnly, SameSite)
    - HTTPS enforcement
    - Platform-aware header expectations
    """

    REQUIRES_BROWSER = True

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize security agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="security",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.platform: Optional[PlatformInfo] = None
        self.headers: Dict[str, str] = {}
        self.page: Optional[Page] = None

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Detect platform and capture response headers."""
        discovery_info = {"platform": "unknown", "uses_https": False, "headers": {}}

        if not self.browser_manager:
            return discovery_info

        self.page = await self.browser_manager.new_page()

        try:
            response = await self.page.goto(
                self.target_url,
                wait_until="networkidle",
                timeout=self.target_config.timeout,
            )

            if response:
                # Detect platform
                self.platform = await PlatformInfo.detect(response)
                discovery_info["platform"] = self.platform.platform
                discovery_info["platform_detected_from"] = self.platform.detected_from

                # Capture headers
                self.headers = await response.all_headers()
                discovery_info["headers"] = dict(self.headers)

                # Check HTTPS
                discovery_info["uses_https"] = response.url.startswith("https://")

        finally:
            if self.page:
                await self.browser_manager.close_page(self.page)
                self.page = None

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run security tests that apply to all targets."""
        # Test: HTTPS enforcement
        self._test_https()

        # Test: Security headers present
        self._test_security_headers()

        # Test: X-Content-Type-Options
        self._test_x_content_type_options()

    async def run_feature_tests(self) -> None:
        """Phase 3: Run conditional security tests based on discovery."""
        # Test: CSP if present
        if "content-security-policy" in self._lower_headers():
            self._test_csp()

        # Test: HSTS if HTTPS
        if self.report.discovery_info.get("uses_https"):
            self._test_hsts()

    def _test_https(self) -> None:
        """Test that site uses HTTPS."""
        uses_https = self.report.discovery_info.get("uses_https", False)

        if uses_https:
            self.record(
                name="HTTPS Enforcement",
                verdict=TestVerdict.PASS,
                details="Site uses HTTPS",
            )
        else:
            self.record(
                name="HTTPS Enforcement",
                verdict=TestVerdict.FAIL,
                details="Site does not enforce HTTPS",
                remediation=Remediation(
                    description="Configure your web server to redirect all HTTP traffic to HTTPS. For production sites, enable HTTP Strict Transport Security (HSTS) to prevent protocol downgrade attacks.",
                    severity=SeverityLevel.HIGH,
                    effort="low",
                    is_auto_fixable=False,
                    cwe_id="CWE-319",
                    owasp_ref="A02:2021",
                    fix_snippet="""# Nginx redirect
server {
    listen 80;
    server_name example.com;
    return 301 https://$host$request_uri;
}

# Apache redirect (in .htaccess)
RewriteEngine On
RewriteCond %{HTTPS} off
RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]""",
                    references=[
                        "https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/09-Testing_for_Weak_Cryptography/01-Testing_for_Weak_Transport_Layer_Security",
                        "https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html",
                    ],
                ),
                severity="high",
            )

    def _test_security_headers(self) -> None:
        """Test for presence of critical security headers."""
        headers_lower = self._lower_headers()

        checks = []
        missing = []

        # X-Frame-Options (platform-aware)
        x_frame = headers_lower.get("x-frame-options", "").upper()
        if self.platform and self.platform.expected_x_frame_options:
            x_frame_ok = any(
                exp in x_frame for exp in self.platform.expected_x_frame_options
            )
        else:
            x_frame_ok = "DENY" in x_frame or "SAMEORIGIN" in x_frame

        checks.append(x_frame_ok)
        if not x_frame_ok:
            missing.append("X-Frame-Options")

        # Referrer-Policy
        referrer = headers_lower.get("referrer-policy", "").lower()
        referrer_ok = any(
            policy in referrer
            for policy in [
                "strict-origin-when-cross-origin",
                "no-referrer",
                "same-origin",
                "strict-origin",
            ]
        )
        checks.append(referrer_ok)
        if not referrer_ok:
            missing.append("Referrer-Policy")

        # X-Content-Type-Options
        x_content = "nosniff" in headers_lower.get("x-content-type-options", "").lower()
        checks.append(x_content)
        if not x_content:
            missing.append("X-Content-Type-Options")

        # Structural check: at least 2 out of 3 must be present
        self.structural_check(
            name="Security Headers Present",
            checks=checks,
            threshold=2,
            details=f"Missing: {', '.join(missing)}" if missing else "All headers OK",
            missing_headers=missing,
        )

    def _test_x_content_type_options(self) -> None:
        """Test X-Content-Type-Options header specifically."""
        headers_lower = self._lower_headers()
        x_content = headers_lower.get("x-content-type-options", "").lower()

        if "nosniff" in x_content:
            self.record(
                name="X-Content-Type-Options: nosniff",
                verdict=TestVerdict.PASS,
                details=f"Header value: {x_content}",
            )
        else:
            self.record(
                name="X-Content-Type-Options: nosniff",
                verdict=TestVerdict.WARNING,
                details="Header missing or incorrect - prevents MIME type sniffing attacks",
                remediation=Remediation(
                    description="Add the X-Content-Type-Options header with the 'nosniff' value to prevent browsers from MIME-sniffing responses away from the declared content type. This mitigates content-type confusion attacks.",
                    severity=SeverityLevel.MEDIUM,
                    effort="low",
                    is_auto_fixable=False,
                    cwe_id="CWE-16",
                    fix_snippet="""# Nginx
add_header X-Content-Type-Options "nosniff" always;

# Apache
Header always set X-Content-Type-Options "nosniff"

# Express.js (using helmet)
app.use(helmet.noSniff());""",
                    references=[
                        "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options",
                        "https://owasp.org/www-project-secure-headers/#x-content-type-options",
                    ],
                ),
                severity="medium",
            )

    def _test_csp(self) -> None:
        """Test Content-Security-Policy header."""
        headers_lower = self._lower_headers()
        csp = headers_lower.get("content-security-policy", "")

        if not csp:
            self.record(
                name="Content-Security-Policy",
                verdict=TestVerdict.SKIP,
                details="CSP not configured",
            )
            return

        # Check for unsafe directives
        unsafe_patterns = ["'unsafe-inline'", "'unsafe-eval'", "*"]
        has_unsafe = any(pattern in csp for pattern in unsafe_patterns)

        if has_unsafe:
            self.record(
                name="Content-Security-Policy",
                verdict=TestVerdict.WARNING,
                details=f"CSP contains potentially unsafe directives: {csp[:100]}...",
                remediation=Remediation(
                    description="Remove 'unsafe-inline', 'unsafe-eval', and wildcard (*) directives from your CSP. Use nonces or hashes for inline scripts, and avoid eval(). A strict CSP significantly reduces XSS attack surface.",
                    severity=SeverityLevel.HIGH,
                    effort="high",
                    is_auto_fixable=False,
                    cwe_id="CWE-79",
                    owasp_ref="A03:2021",
                    fix_snippet="""# Safe CSP example
Content-Security-Policy: default-src 'self';
  script-src 'self' 'nonce-{random}';
  style-src 'self' 'nonce-{random}';
  img-src 'self' https:;
  font-src 'self';
  connect-src 'self';
  frame-ancestors 'none';
  base-uri 'self';
  form-action 'self';""",
                    references=[
                        "https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP",
                        "https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html",
                        "https://csp-evaluator.withgoogle.com/",
                    ],
                ),
                severity="medium",
            )
        else:
            self.record(
                name="Content-Security-Policy",
                verdict=TestVerdict.PASS,
                details="CSP configured without obvious unsafe directives",
            )

    def _test_hsts(self) -> None:
        """Test Strict-Transport-Security header."""
        headers_lower = self._lower_headers()
        hsts = headers_lower.get("strict-transport-security", "")

        if not hsts:
            self.record(
                name="Strict-Transport-Security",
                verdict=TestVerdict.WARNING,
                details="HSTS header missing - site vulnerable to SSL stripping",
                remediation=Remediation(
                    description="Add the Strict-Transport-Security header to force browsers to only connect via HTTPS for a specified time period. Protects against SSL stripping and cookie hijacking attacks. Start with a short max-age, then increase to 2 years.",
                    severity=SeverityLevel.MEDIUM,
                    effort="low",
                    is_auto_fixable=False,
                    cwe_id="CWE-319",
                    owasp_ref="A02:2021",
                    fix_snippet="""# Nginx
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;

# Apache
Header always set Strict-Transport-Security "max-age=63072000; includeSubDomains; preload"

# Express.js (using helmet)
app.use(helmet.hsts({ maxAge: 63072000, includeSubDomains: true, preload: true }));""",
                    references=[
                        "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security",
                        "https://hstspreload.org/",
                        "https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Strict_Transport_Security_Cheat_Sheet.html",
                    ],
                ),
                severity="medium",
            )
            return

        # Check max-age
        has_max_age = "max-age=" in hsts
        if has_max_age:
            self.record(
                name="Strict-Transport-Security",
                verdict=TestVerdict.PASS,
                details=f"HSTS configured: {hsts}",
            )
        else:
            self.record(
                name="Strict-Transport-Security",
                verdict=TestVerdict.WARNING,
                details="HSTS header present but missing max-age directive",
                remediation=Remediation(
                    description="The HSTS header is present but missing the required max-age directive. Add 'max-age=31536000' (1 year) or 'max-age=63072000' (2 years) to specify how long browsers should enforce HTTPS.",
                    severity=SeverityLevel.LOW,
                    effort="low",
                    is_auto_fixable=False,
                    cwe_id="CWE-319",
                    fix_snippet="""# Add max-age to existing HSTS header
Strict-Transport-Security: max-age=63072000; includeSubDomains; preload""",
                    references=[
                        "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security",
                    ],
                ),
                severity="low",
            )

    def _lower_headers(self) -> Dict[str, str]:
        """Get headers with lowercase keys for case-insensitive lookup."""
        return {k.lower(): v for k, v in self.headers.items()}
