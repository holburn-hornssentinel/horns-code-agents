"""Infrastructure as Code scanner using Checkov.

Scans IaC files for misconfigurations, security issues, and compliance violations.
Supports Terraform, CloudFormation, Kubernetes, Docker, ARM templates, and more.
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from horns_agents.core.base_agent import BaseAgent, TestVerdict, Remediation, SeverityLevel
from horns_agents.core.config import TargetConfig
from horns_agents.core.tool_runner import check_tool_available, run_tool

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class IaCScannerAgent(BaseAgent):
    """Scans Infrastructure as Code for security and compliance issues.

    Tools:
    - Checkov: Multi-framework IaC scanner (optional)

    Frameworks detected:
    - Terraform (.tf files)
    - Docker (Dockerfile, docker-compose.yml)
    - Kubernetes (.yaml, .yml manifests)
    - CloudFormation (.yaml, .json templates)
    - Helm charts
    - ARM templates

    Checks for:
    - Security misconfigurations
    - Compliance violations (CIS, PCI-DSS, HIPAA, etc.)
    - Best practices
    - Hard-coded credentials
    - Overly permissive access
    """

    REQUIRES_FILESYSTEM = True

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize IaC scanner agent.

        Args:
            target_config: Target configuration with path
            browser_manager: Not used (filesystem agent)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="iac_scanner",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.target_path = target_config.path or "."
        self.frameworks: Dict[str, List[str]] = {}
        self.tools_available: Dict[str, bool] = {}

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Detect IaC frameworks and check tool availability."""
        discovery_info = {
            "frameworks": {},
            "tools_available": {},
            "iac_file_count": 0,
            "target_path": self.target_path,
        }

        # Check if path exists
        if not os.path.exists(self.target_path):
            discovery_info["error"] = f"Path not found: {self.target_path}"
            return discovery_info

        # Detect IaC files
        iac_patterns = {
            "terraform": ["*.tf", "*.tfvars"],
            "docker": ["Dockerfile", "Dockerfile.*", "docker-compose.yml", "docker-compose.yaml"],
            "kubernetes": ["*.yaml", "*.yml"],  # Heuristic: yamls in k8s-like dirs
            "cloudformation": ["*.template", "*.json"],
            "helm": ["Chart.yaml", "values.yaml"],
        }

        frameworks = {}

        for root, dirs, files in os.walk(self.target_path):
            # Skip common ignore directories
            dirs[:] = [d for d in dirs if d not in [".git", "node_modules", "__pycache__", ".terraform", ".venv", "venv"]]

            for file in files:
                file_path = os.path.join(root, file)
                file_lower = file.lower()

                # Terraform
                if file.endswith(".tf") or file.endswith(".tfvars"):
                    frameworks.setdefault("terraform", []).append(file_path)

                # Docker
                elif "dockerfile" in file_lower or file in ["docker-compose.yml", "docker-compose.yaml"]:
                    frameworks.setdefault("docker", []).append(file_path)

                # Helm
                elif file in ["Chart.yaml", "values.yaml"]:
                    frameworks.setdefault("helm", []).append(file_path)

                # Kubernetes (heuristic: yaml in k8s-related dirs)
                elif (file.endswith(".yaml") or file.endswith(".yml")) and any(
                    k8s_dir in root for k8s_dir in ["kubernetes", "k8s", "manifests", "deployments"]
                ):
                    frameworks.setdefault("kubernetes", []).append(file_path)

                # CloudFormation (heuristic: .template or large JSON with Resources)
                elif file.endswith(".template"):
                    frameworks.setdefault("cloudformation", []).append(file_path)

        self.frameworks = frameworks
        discovery_info["frameworks"] = {k: len(v) for k, v in frameworks.items()}
        discovery_info["iac_file_count"] = sum(len(v) for v in frameworks.values())

        # Check tool availability
        self.tools_available = {
            "checkov": await check_tool_available("checkov"),
        }
        discovery_info["tools_available"] = self.tools_available

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run Checkov if available."""
        if not self.tools_available.get("checkov"):
            self.record(
                name="Checkov IaC Scan",
                verdict=TestVerdict.SKIP,
                details="Checkov not installed. Install with: pip install checkov",
            )
            return

        if not self.frameworks:
            self.record(
                name="Checkov IaC Scan",
                verdict=TestVerdict.SKIP,
                details="No IaC files detected (Terraform, Docker, Kubernetes, etc.)",
            )
            return

        # Run Checkov on the directory
        result = await run_tool(
            "checkov",
            ["-d", self.target_path, "-o", "json", "--quiet"],
            timeout=300,  # 5 minutes
            parse_json=True,
        )

        if result.timed_out:
            self.record(
                name="Checkov IaC Scan",
                verdict=TestVerdict.WARNING,
                details="Checkov timed out after 5 minutes (large infrastructure)",
            )
            return

        if not result.parsed_json:
            # Checkov might still output to stderr
            if result.exit_code == 0:
                self.record(
                    name="Checkov IaC Scan",
                    verdict=TestVerdict.PASS,
                    details="Checkov scan completed with no issues",
                )
            else:
                self.record(
                    name="Checkov IaC Scan",
                    verdict=TestVerdict.WARNING,
                    details=f"Checkov exited with code {result.exit_code}",
                )
            return

        # Parse Checkov results
        summary = result.parsed_json.get("summary", {})
        passed = summary.get("passed", 0)
        failed = summary.get("failed", 0)
        skipped = summary.get("skipped", 0)

        if failed == 0:
            self.record(
                name="Checkov IaC Scan",
                verdict=TestVerdict.PASS,
                details=f"All {passed} checks passed",
            )
            return

        # Get failed check types
        failed_checks = result.parsed_json.get("results", {}).get("failed_checks", [])
        check_types = set(c.get("check_id", "unknown") for c in failed_checks[:10])

        # Categorize severity
        high_severity = sum(1 for c in failed_checks if c.get("severity") == "HIGH")
        medium_severity = sum(1 for c in failed_checks if c.get("severity") == "MEDIUM")
        low_severity = sum(1 for c in failed_checks if c.get("severity") == "LOW")

        verdict = TestVerdict.FAIL if high_severity > 0 else TestVerdict.WARNING

        # Extract guideline references
        guidelines = set()
        for check in failed_checks[:5]:
            if "guideline" in check:
                guidelines.add(check["guideline"])

        self.record(
            name="Checkov IaC Scan",
            verdict=verdict,
            details=f"Found {failed} issues: {high_severity} high, {medium_severity} medium, {low_severity} low severity",
            remediation=Remediation(
                description=f"Checkov detected {failed} infrastructure misconfigurations across your IaC files. High-severity issues ({high_severity}) include exposed services, weak encryption, overly permissive access, and hardcoded credentials. Review each finding in Checkov output and apply recommended fixes. Common fixes: enable encryption, restrict CIDR blocks, use secrets managers, enable logging.",
                severity=SeverityLevel.CRITICAL if high_severity > 5 else SeverityLevel.HIGH if high_severity > 0 else SeverityLevel.MEDIUM,
                effort="medium",
                is_auto_fixable=False,
                owasp_ref="A05:2021",  # Security Misconfiguration
                fix_snippet="""# Example fixes:

# Terraform - Enable encryption:
resource "aws_s3_bucket" "example" {
  bucket = "my-bucket"

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        sse_algorithm = "AES256"
      }
    }
  }
}

# Docker - Don't run as root:
USER nonroot

# Kubernetes - Set security context:
securityContext:
  runAsNonRoot: true
  capabilities:
    drop:
      - ALL""",
                references=[
                    "https://www.checkov.io/",
                    "https://docs.bridgecrew.io/docs",
                    *list(guidelines)[:3],
                ],
            ),
            passed=passed,
            failed=failed,
            skipped=skipped,
            high=high_severity,
            medium=medium_severity,
            low=low_severity,
        )

    async def run_feature_tests(self) -> None:
        """Phase 3: Run framework-specific deep checks."""
        # For each detected framework, run targeted scans
        if not self.tools_available.get("checkov"):
            return

        for framework, files in self.frameworks.items():
            if not files:
                continue

            # Run framework-specific Checkov scan
            await self._run_framework_scan(framework, files[:10])  # Limit to first 10 files

    async def _run_framework_scan(self, framework: str, file_paths: List[str]) -> None:
        """Run Checkov with framework-specific config."""
        # Map framework to Checkov framework name
        framework_map = {
            "terraform": "terraform",
            "docker": "dockerfile",
            "kubernetes": "kubernetes",
            "cloudformation": "cloudformation",
            "helm": "helm",
        }

        checkov_framework = framework_map.get(framework)
        if not checkov_framework:
            return

        # For efficiency, only scan the first file as a deep check example
        first_file = file_paths[0]

        result = await run_tool(
            "checkov",
            ["-f", first_file, "--framework", checkov_framework, "-o", "json", "--quiet"],
            timeout=60,
            parse_json=True,
        )

        if result.timed_out or not result.parsed_json:
            return

        summary = result.parsed_json.get("summary", {})
        failed = summary.get("failed", 0)

        if failed == 0:
            self.record(
                name=f"{framework.title()} Deep Scan",
                verdict=TestVerdict.PASS,
                details=f"{framework.title()} configuration follows best practices",
            )
        else:
            self.record(
                name=f"{framework.title()} Deep Scan",
                verdict=TestVerdict.WARNING,
                details=f"Found {failed} issues in {framework} files (sample: {Path(first_file).name})",
            )
