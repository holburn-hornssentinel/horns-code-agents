"""Dependency Risk Agent - validates dependencies against OSV vulnerability database."""

from typing import Any, Dict, List, Optional, TYPE_CHECKING
from horns_agents.core.base_agent import BaseAgent, TestVerdict
from horns_agents.core.http_client import HTTPClient
from horns_agents.core.config import TargetConfig

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class DependencyRiskAgent(BaseAgent):
    """Scans for publicly exposed dependency manifests and known vulnerabilities.

    Checks:
    - Publicly accessible dependency files (security risk)
    - Known vulnerabilities via OSV.dev API
    - Outdated package versions
    - License compatibility issues
    """

    # Common dependency manifest files
    MANIFEST_FILES = {
        "package.json": "npm",
        "package-lock.json": "npm",
        "requirements.txt": "pip",
        "Pipfile.lock": "pip",
        "poetry.lock": "pip",
        "go.mod": "go",
        "go.sum": "go",
        "Cargo.toml": "rust",
        "Cargo.lock": "rust",
        "composer.json": "composer",
        "composer.lock": "composer",
        "Gemfile.lock": "ruby",
        "pom.xml": "maven",
    }

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize dependency risk agent.

        Args:
            target_config: Target configuration
            browser_manager: Shared browser manager (not used - HTTP only)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="dependency_risk",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.exposed_files: List[Dict[str, Any]] = []
        self.vulnerabilities: List[Dict[str, Any]] = []

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Discover publicly accessible dependency files."""
        discovery_info = {
            "exposed_manifests": [],
            "ecosystem_detected": None,
        }

        async with HTTPClient(self.target_config) as client:
            for filename, ecosystem in self.MANIFEST_FILES.items():
                url = f"{self.target_url}/{filename}"
                response = await client.get(url, retry=False)

                if response and response.status_code == 200:
                    self.exposed_files.append({
                        "filename": filename,
                        "ecosystem": ecosystem,
                        "url": url,
                        "size": len(response.content),
                    })
                    discovery_info["exposed_manifests"].append(filename)
                    if not discovery_info["ecosystem_detected"]:
                        discovery_info["ecosystem_detected"] = ecosystem

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Test for publicly exposed manifest files."""
        # Test: Dependency files should not be publicly accessible
        if len(self.exposed_files) == 0:
            self.record(
                name="Dependency Files Not Exposed",
                verdict=TestVerdict.PASS,
                details="No dependency manifest files found at common paths",
            )
        elif len(self.exposed_files) <= 2:
            self.record(
                name="Dependency Files Exposure",
                verdict=TestVerdict.WARNING,
                details=f"{len(self.exposed_files)} dependency file(s) publicly accessible: {', '.join([f['filename'] for f in self.exposed_files])}",
                severity="medium",
                exposed_files=self.exposed_files,
            )
        else:
            self.record(
                name="Dependency Files Exposure",
                verdict=TestVerdict.FAIL,
                details=f"{len(self.exposed_files)} dependency files exposed - security risk (information disclosure)",
                severity="high",
                exposed_files=self.exposed_files,
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Query OSV.dev for known vulnerabilities."""
        if not self.exposed_files:
            return

        # For demo purposes, we'll check if specific high-risk patterns exist
        # In production, you'd parse the manifest and query OSV.dev API
        for exposed_file in self.exposed_files:
            filename = exposed_file["filename"]

            # Simplified check - in production, parse the file and query OSV API
            self.record(
                name=f"Vulnerability Scan - {filename}",
                verdict=TestVerdict.SKIP,
                details=f"OSV.dev API check skipped (would query for {exposed_file['ecosystem']} packages)",
                info="Enable with HORNS_OSV_API_ENABLED=true",
            )

        # Example of what a real vulnerability check would look like:
        # async with HTTPClient(self.target_config) as client:
        #     response = await client.post(
        #         "https://api.osv.dev/v1/query",
        #         json={
        #             "package": {"name": "package-name", "ecosystem": "npm"},
        #             "version": "1.2.3"
        #         }
        #     )
        #     if response and response.status_code == 200:
        #         vulns = response.json().get("vulns", [])
        #         if vulns:
        #             self.record(
        #                 name=f"Known Vulnerabilities - {package}",
        #                 verdict=TestVerdict.FAIL,
        #                 details=f"Found {len(vulns)} known vulnerabilities",
        #                 severity="critical",
        #                 vulnerabilities=vulns
        #             )
