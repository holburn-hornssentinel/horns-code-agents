"""Drift Detector Agent - detects changes from baseline responses."""

import json
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class DriftDetectorAgent(BaseAgent):
    """Detects configuration and response drift from baseline.

    Checks:
    - Response structure changes (headers, body shape)
    - Status code drift
    - Performance degradation
    - Security header changes
    """

    BASELINE_DIR = Path("./baselines")

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize drift detector agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used - HTTP only)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="drift_detector",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.current_snapshot: Dict[str, Any] = {}
        self.baseline_snapshot: Optional[Dict[str, Any]] = None
        self.baseline_path: Optional[Path] = None

    def _get_baseline_path(self) -> Path:
        """Get baseline file path for target URL."""
        url_hash = hashlib.md5(self.target_url.encode()).hexdigest()
        return self.BASELINE_DIR / f"{url_hash}.json"

    def _load_baseline(self) -> Optional[Dict[str, Any]]:
        """Load baseline snapshot from disk."""
        try:
            if self.baseline_path and self.baseline_path.exists():
                with open(self.baseline_path, "r") as f:
                    return json.load(f)
        except Exception:
            pass
        return None

    def _save_baseline(self, snapshot: Dict[str, Any]) -> None:
        """Save baseline snapshot to disk."""
        try:
            self.BASELINE_DIR.mkdir(parents=True, exist_ok=True)
            if self.baseline_path:
                with open(self.baseline_path, "w") as f:
                    json.dump(snapshot, f, indent=2)
        except Exception:
            pass

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Capture current response snapshot."""
        discovery_info = {
            "baseline_exists": False,
            "status_code": None,
            "response_time_ms": None,
        }

        self.baseline_path = self._get_baseline_path()
        self.baseline_snapshot = self._load_baseline()
        discovery_info["baseline_exists"] = self.baseline_snapshot is not None

        async with HTTPClient(self.target_config) as client:
            response = await client.get(self.target_url)

            if response:
                # Capture current snapshot
                self.current_snapshot = {
                    "url": self.target_url,
                    "status_code": response.status_code,
                    "response_time_ms": int(response.elapsed.total_seconds() * 1000),
                    "headers": dict(response.headers),
                    "content_length": len(response.content),
                    "content_type": response.headers.get("content-type"),
                }

                discovery_info["status_code"] = response.status_code
                discovery_info["response_time_ms"] = self.current_snapshot[
                    "response_time_ms"
                ]

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Compare against baseline if exists."""
        if not self.baseline_snapshot:
            # No baseline - create one
            self._save_baseline(self.current_snapshot)
            self.record(
                name="Baseline Created",
                verdict=TestVerdict.PASS,
                details=f"Created new baseline for {self.target_url}",
                baseline_path=str(self.baseline_path),
            )
            return

        # Baseline exists - compare
        drifts: List[str] = []

        # Status code drift
        if self.current_snapshot["status_code"] != self.baseline_snapshot["status_code"]:
            drifts.append(
                f"Status code changed: {self.baseline_snapshot['status_code']} → {self.current_snapshot['status_code']}"
            )

        # Content type drift
        if self.current_snapshot["content_type"] != self.baseline_snapshot.get(
            "content_type"
        ):
            drifts.append(
                f"Content-Type changed: {self.baseline_snapshot.get('content_type')} → {self.current_snapshot['content_type']}"
            )

        # Response time drift (> 50% increase)
        baseline_time = self.baseline_snapshot.get("response_time_ms", 0)
        current_time = self.current_snapshot["response_time_ms"]
        if baseline_time > 0 and current_time > baseline_time * 1.5:
            drifts.append(
                f"Response time degraded: {baseline_time}ms → {current_time}ms (+{int((current_time/baseline_time - 1) * 100)}%)"
            )

        # Security headers drift
        baseline_headers = set(self.baseline_snapshot.get("headers", {}).keys())
        current_headers = set(self.current_snapshot["headers"].keys())

        security_headers = {
            "strict-transport-security",
            "content-security-policy",
            "x-frame-options",
            "x-content-type-options",
        }

        removed_security_headers = (baseline_headers & security_headers) - (
            current_headers & security_headers
        )
        if removed_security_headers:
            drifts.append(
                f"Security headers removed: {', '.join(removed_security_headers)}"
            )

        # Record drift results
        if not drifts:
            self.record(
                name="No Drift Detected",
                verdict=TestVerdict.PASS,
                details="Response matches baseline (no significant changes)",
            )
        else:
            severity = "high" if len(drifts) >= 3 else "medium"
            self.record(
                name="Configuration Drift Detected",
                verdict=TestVerdict.WARNING if len(drifts) <= 2 else TestVerdict.FAIL,
                details=f"{len(drifts)} drift(s) detected from baseline",
                severity=severity,
                drifts=drifts[:5],  # Limit to 5 examples
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Optional drift severity scoring."""
        # If AI is available and drift detected, could add AI-based drift analysis here
        pass
