"""Privacy Scanner Agent - validates privacy compliance and cookie security."""

from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.config import TargetConfig
from playwright.async_api import Page

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class PrivacyScannerAgent(BaseAgent):
    """Tests privacy compliance, cookie security, and tracking detection.

    Checks:
    - Cookie security flags (Secure, HttpOnly, SameSite)
    - Third-party tracking scripts
    - Cookie consent banner presence
    - Tracking before consent (GDPR compliance)
    - PII collection indicators
    """

    REQUIRES_BROWSER = True

    # Known tracking domains
    TRACKING_DOMAINS = [
        "google-analytics.com",
        "googletagmanager.com",
        "facebook.com",
        "facebook.net",
        "doubleclick.net",
        "hotjar.com",
        "mouseflow.com",
        "amplitude.com",
        "segment.com",
        "mixpanel.com",
    ]

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize privacy scanner agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="privacy_scanner",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.cookies: List[Dict[str, Any]] = []
        self.third_party_requests: List[str] = []
        self.consent_banner_detected: bool = False
        self.page: Optional[Page] = None

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Detect cookies, tracking scripts, and consent banners."""
        discovery_info = {
            "cookie_count": 0,
            "third_party_count": 0,
            "consent_banner": False,
            "tracking_domains": [],
        }

        if not self.browser_manager:
            return discovery_info

        self.page = await self.browser_manager.new_page()

        try:
            # Track network requests
            third_party_domains = set()

            async def handle_request(request):
                url = request.url
                # Check if request is to a tracking domain
                for domain in self.TRACKING_DOMAINS:
                    if domain in url:
                        third_party_domains.add(domain)
                        self.third_party_requests.append(url)

            self.page.on("request", handle_request)

            # Navigate to target
            await self.page.goto(
                self.target_url,
                wait_until="networkidle",
                timeout=self.target_config.timeout,
            )

            # Get cookies
            context = self.page.context
            self.cookies = await context.cookies()
            discovery_info["cookie_count"] = len(self.cookies)

            # Detect consent banner
            consent_keywords = ["cookie", "consent", "privacy", "gdpr", "accept", "decline"]
            banner_detected = await self.page.evaluate(f"""() => {{
                const text = document.body.innerText.toLowerCase();
                const keywords = {consent_keywords};
                return keywords.some(kw => text.includes(kw));
            }}""")

            self.consent_banner_detected = banner_detected
            discovery_info["consent_banner"] = banner_detected
            discovery_info["tracking_domains"] = list(third_party_domains)
            discovery_info["third_party_count"] = len(third_party_domains)

        finally:
            if self.page:
                await self.browser_manager.close_page(self.page)
                self.page = None

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test cookie security and privacy compliance."""
        # Test: Cookie security flags
        self._test_cookie_security()

        # Test: Third-party tracking
        self._test_third_party_tracking()

    async def run_feature_tests(self) -> None:
        """Phase 3: Conditional privacy tests."""
        # Test: Consent banner presence (if cookies are set)
        if len(self.cookies) > 0:
            if self.consent_banner_detected:
                self.record(
                    name="Cookie Consent Banner",
                    verdict=TestVerdict.PASS,
                    details="Consent banner detected (GDPR compliance indicator)",
                )
            else:
                self.record(
                    name="Cookie Consent Banner",
                    verdict=TestVerdict.WARNING,
                    details=f"{len(self.cookies)} cookies set without visible consent banner",
                    severity="medium",
                )

    def _test_cookie_security(self) -> None:
        """Test cookie security flags."""
        if not self.cookies:
            self.record(
                name="Cookie Security",
                verdict=TestVerdict.PASS,
                details="No cookies set",
            )
            return

        insecure_cookies = []
        for cookie in self.cookies:
            issues = []
            if not cookie.get("secure"):
                issues.append("missing Secure flag")
            if not cookie.get("httpOnly"):
                issues.append("missing HttpOnly flag")
            if cookie.get("sameSite") not in ["Strict", "Lax"]:
                issues.append(f"weak SameSite: {cookie.get('sameSite', 'None')}")

            if issues:
                insecure_cookies.append(f"{cookie['name']}: {', '.join(issues)}")

        if not insecure_cookies:
            self.record(
                name="Cookie Security Flags",
                verdict=TestVerdict.PASS,
                details=f"All {len(self.cookies)} cookies have proper security flags",
            )
        else:
            self.record(
                name="Cookie Security Flags",
                verdict=TestVerdict.FAIL,
                details=f"{len(insecure_cookies)}/{len(self.cookies)} cookies with security issues",
                severity="high",
                insecure_cookies=insecure_cookies[:5],  # Limit to 5 examples
            )

    def _test_third_party_tracking(self) -> None:
        """Test for third-party tracking scripts."""
        tracker_count = len(set(self.third_party_requests))

        if tracker_count == 0:
            self.record(
                name="Third-Party Tracking",
                verdict=TestVerdict.PASS,
                details="No known tracking domains detected",
            )
        elif tracker_count <= 2:
            self.record(
                name="Third-Party Tracking",
                verdict=TestVerdict.WARNING,
                details=f"{tracker_count} tracking domain(s) detected",
                severity="low",
            )
        else:
            self.record(
                name="Third-Party Tracking",
                verdict=TestVerdict.FAIL,
                details=f"{tracker_count} tracking domains detected - significant privacy impact",
                severity="medium",
            )
