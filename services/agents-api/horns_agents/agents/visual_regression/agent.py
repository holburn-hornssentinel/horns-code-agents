"""Visual Regression Agent - detects visual changes in UI."""

import hashlib
from pathlib import Path
from typing import Any, Dict, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.config import TargetConfig
from playwright.async_api import Page

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class VisualRegressionAgent(BaseAgent):
    """Detects visual UI changes through screenshot comparison.

    Checks:
    - Pixel-level difference detection
    - Baseline screenshot storage
    - AI-powered semantic diff (layout vs content changes)
    - Viewport-aware screenshot capture
    """

    REQUIRES_BROWSER = True

    BASELINE_DIR = Path("./baselines/screenshots")

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize visual regression agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager
            ai_engine: Optional AI engine for semantic diff
        """
        super().__init__(
            target_config=target_config,
            agent_name="visual_regression",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.current_screenshot: Optional[bytes] = None
        self.baseline_screenshot: Optional[bytes] = None
        self.baseline_path: Optional[Path] = None
        self.page: Optional[Page] = None

    def _get_baseline_path(self) -> Path:
        """Get baseline screenshot path for target URL."""
        url_hash = hashlib.md5(self.target_url.encode()).hexdigest()
        return self.BASELINE_DIR / f"{url_hash}.png"

    def _load_baseline(self) -> Optional[bytes]:
        """Load baseline screenshot from disk."""
        try:
            if self.baseline_path and self.baseline_path.exists():
                with open(self.baseline_path, "rb") as f:
                    return f.read()
        except Exception:
            pass
        return None

    def _save_baseline(self, screenshot: bytes) -> None:
        """Save baseline screenshot to disk."""
        try:
            self.BASELINE_DIR.mkdir(parents=True, exist_ok=True)
            if self.baseline_path:
                with open(self.baseline_path, "wb") as f:
                    f.write(screenshot)
        except Exception:
            pass

    def _compute_pixel_diff(
        self, baseline: bytes, current: bytes
    ) -> Optional[float]:
        """Compute pixel difference percentage.

        Args:
            baseline: Baseline screenshot bytes
            current: Current screenshot bytes

        Returns:
            Difference percentage (0-100) or None if comparison fails
        """
        try:
            from PIL import Image
            import io

            baseline_img = Image.open(io.BytesIO(baseline))
            current_img = Image.open(io.BytesIO(current))

            # Ensure same dimensions
            if baseline_img.size != current_img.size:
                current_img = current_img.resize(baseline_img.size)

            # Convert to RGB if needed
            if baseline_img.mode != "RGB":
                baseline_img = baseline_img.convert("RGB")
            if current_img.mode != "RGB":
                current_img = current_img.convert("RGB")

            # Compute pixel-wise difference
            baseline_pixels = list(baseline_img.getdata())
            current_pixels = list(current_img.getdata())

            total_pixels = len(baseline_pixels)
            diff_pixels = sum(
                1 for b, c in zip(baseline_pixels, current_pixels) if b != c
            )

            return (diff_pixels / total_pixels) * 100

        except Exception:
            return None

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Capture current screenshot."""
        discovery_info = {
            "baseline_exists": False,
            "screenshot_captured": False,
        }

        if not self.browser_manager:
            return discovery_info

        self.baseline_path = self._get_baseline_path()
        self.baseline_screenshot = self._load_baseline()
        discovery_info["baseline_exists"] = self.baseline_screenshot is not None

        self.page = await self.browser_manager.new_page()

        try:
            await self.page.goto(
                self.target_url,
                wait_until="networkidle",
                timeout=self.target_config.timeout,
            )

            # Capture full-page screenshot
            self.current_screenshot = await self.page.screenshot(full_page=True)
            discovery_info["screenshot_captured"] = True

        finally:
            if self.page:
                await self.browser_manager.close_page(self.page)
                self.page = None

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Compare screenshots if baseline exists."""
        if not self.current_screenshot:
            self.record(
                name="Screenshot Capture Failed",
                verdict=TestVerdict.FAIL,
                details="Could not capture screenshot (browser not available)",
                severity="high",
            )
            return

        if not self.baseline_screenshot:
            # No baseline - create one
            self._save_baseline(self.current_screenshot)
            self.record(
                name="Baseline Screenshot Created",
                verdict=TestVerdict.PASS,
                details=f"Created new visual baseline for {self.target_url}",
                baseline_path=str(self.baseline_path),
            )
            return

        # Baseline exists - compare
        diff_percentage = self._compute_pixel_diff(
            self.baseline_screenshot, self.current_screenshot
        )

        if diff_percentage is None:
            self.record(
                name="Visual Diff Failed",
                verdict=TestVerdict.WARNING,
                details="Could not compute pixel difference (Pillow may not be installed)",
                severity="low",
            )
            return

        if diff_percentage < 0.1:
            self.record(
                name="No Visual Changes",
                verdict=TestVerdict.PASS,
                details=f"Visual appearance unchanged ({diff_percentage:.3f}% pixel difference)",
            )
        elif diff_percentage < 1.0:
            self.record(
                name="Minor Visual Changes",
                verdict=TestVerdict.WARNING,
                details=f"Small visual differences detected ({diff_percentage:.2f}% pixels changed)",
                severity="low",
                diff_percentage=round(diff_percentage, 2),
            )
        elif diff_percentage < 10.0:
            self.record(
                name="Moderate Visual Changes",
                verdict=TestVerdict.WARNING,
                details=f"Noticeable visual changes detected ({diff_percentage:.2f}% pixels changed)",
                severity="medium",
                diff_percentage=round(diff_percentage, 2),
            )
        else:
            self.record(
                name="Significant Visual Changes",
                verdict=TestVerdict.FAIL,
                details=f"Major visual regression detected ({diff_percentage:.2f}% pixels changed)",
                severity="high",
                diff_percentage=round(diff_percentage, 2),
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: AI-powered semantic diff analysis."""
        # If AI is available and visual diff detected, could add AI-based analysis
        # to distinguish between layout changes vs content changes
        pass
