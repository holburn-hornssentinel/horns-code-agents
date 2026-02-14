"""Secret scanner agent using detect-secrets and gitleaks.

Scans source code and git history for leaked credentials, API keys, tokens, and other secrets.
"""

import os
from typing import Any, Dict, Optional, TYPE_CHECKING

from horns_agents.core.base_agent import BaseAgent, TestVerdict, Remediation, SeverityLevel
from horns_agents.core.config import TargetConfig
from horns_agents.core.tool_runner import check_tool_available, run_tool

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class SecretScannerAgent(BaseAgent):
    """Detects exposed secrets in source code and git history.

    Tools:
    - detect-secrets: Scans files for secrets (required)
    - gitleaks: Scans git history for committed secrets (optional)

    Detects:
    - API keys and tokens
    - AWS credentials
    - Database passwords
    - Private keys and certificates
    - OAuth tokens
    - Generic high-entropy strings
    """

    REQUIRES_FILESYSTEM = True

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize secret scanner agent.

        Args:
            target_config: Target configuration with path
            browser_manager: Not used (filesystem agent)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="secret_scanner",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.target_path = target_config.path or "."
        self.is_git_repo = False
        self.tools_available: Dict[str, bool] = {}

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Check if git repo and tool availability."""
        discovery_info = {
            "is_git_repo": False,
            "tools_available": {},
            "target_path": self.target_path,
        }

        # Check if path exists
        if not os.path.exists(self.target_path):
            discovery_info["error"] = f"Path not found: {self.target_path}"
            return discovery_info

        # Check if git repository
        git_dir = os.path.join(self.target_path, ".git")
        self.is_git_repo = os.path.isdir(git_dir)
        discovery_info["is_git_repo"] = self.is_git_repo

        # Check tool availability
        self.tools_available = {
            "detect-secrets": await check_tool_available("detect-secrets"),
            "gitleaks": await check_tool_available("gitleaks"),
        }
        discovery_info["tools_available"] = self.tools_available

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run detect-secrets on all files."""
        if not self.tools_available.get("detect-secrets"):
            self.record(
                name="detect-secrets File Scan",
                verdict=TestVerdict.SKIP,
                details="detect-secrets not installed. Install with: pip install detect-secrets",
            )
            return

        # Run detect-secrets scan
        result = await run_tool(
            "detect-secrets",
            ["scan", self.target_path, "--all-files"],
            timeout=180,  # 3 minutes
            parse_json=False,  # detect-secrets outputs to file, not stdout
        )

        if result.timed_out:
            self.record(
                name="detect-secrets File Scan",
                verdict=TestVerdict.WARNING,
                details="detect-secrets timed out after 3 minutes (large codebase)",
            )
            return

        # Parse output
        # detect-secrets writes results to .secrets.baseline by default
        # For this scan, we'll parse stdout/stderr
        if result.exit_code == 0:
            # Check if any secrets mentioned in output
            if "potential secrets" in result.stdout.lower() or "potential secrets" in result.stderr.lower():
                # Parse the count if possible
                self.record(
                    name="detect-secrets File Scan",
                    verdict=TestVerdict.FAIL,
                    details="Potential secrets detected in source code",
                    remediation=Remediation(
                        description="detect-secrets found potential exposed credentials in your source code. Review each finding to confirm if it's a real secret. Remove any confirmed secrets and rotate the credentials immediately. Use environment variables or secret management tools (AWS Secrets Manager, HashiCorp Vault, etc.) instead.",
                        severity=SeverityLevel.CRITICAL,
                        effort="high",
                        is_auto_fixable=False,
                        cwe_id="CWE-798",  # Use of Hard-coded Credentials
                        owasp_ref="A07:2021",  # Identification and Authentication Failures
                        fix_snippet="""# Remove hardcoded secrets
# Bad:
# API_KEY = "sk-1234567890abcdef"

# Good:
import os
API_KEY = os.environ.get("API_KEY")

# Or use a secrets manager:
# from aws_secretsmanager import get_secret
# API_KEY = get_secret("my-api-key")""",
                        references=[
                            "https://github.com/Yelp/detect-secrets",
                            "https://owasp.org/www-community/vulnerabilities/Use_of_hard-coded_password",
                        ],
                    ),
                )
            else:
                self.record(
                    name="detect-secrets File Scan",
                    verdict=TestVerdict.PASS,
                    details="No secrets detected in source files",
                )
        else:
            self.record(
                name="detect-secrets File Scan",
                verdict=TestVerdict.WARNING,
                details=f"detect-secrets exited with code {result.exit_code}: {result.stderr[:200]}",
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Run gitleaks if git repo detected."""
        if not self.is_git_repo:
            self.record(
                name="Gitleaks Git History Scan",
                verdict=TestVerdict.SKIP,
                details="Not a git repository - skipping git history scan",
            )
            return

        if not self.tools_available.get("gitleaks"):
            self.record(
                name="Gitleaks Git History Scan",
                verdict=TestVerdict.SKIP,
                details="gitleaks not installed. Install from: https://github.com/gitleaks/gitleaks",
            )
            return

        # Run gitleaks detect
        result = await run_tool(
            "gitleaks",
            ["detect", "--source", self.target_path, "--report-format", "json", "--report-path", "/dev/stdout"],
            timeout=300,  # 5 minutes for git history
            parse_json=True,
        )

        if result.timed_out:
            self.record(
                name="Gitleaks Git History Scan",
                verdict=TestVerdict.WARNING,
                details="gitleaks timed out after 5 minutes (large git history)",
            )
            return

        # gitleaks exit code 1 means secrets found
        if result.exit_code == 0:
            self.record(
                name="Gitleaks Git History Scan",
                verdict=TestVerdict.PASS,
                details="No secrets found in git history",
            )
            return

        # Parse findings
        if result.parsed_json and isinstance(result.parsed_json, list):
            findings = result.parsed_json
            secret_types = set(f.get("RuleID", "unknown") for f in findings)

            self.record(
                name="Gitleaks Git History Scan",
                verdict=TestVerdict.FAIL,
                details=f"Found {len(findings)} secrets in git history: {', '.join(sorted(secret_types)[:5])}",
                remediation=Remediation(
                    description=f"gitleaks detected {len(findings)} secrets committed to git history. These credentials are permanently in your repository history and must be considered compromised. Actions: (1) Rotate all exposed credentials immediately, (2) Use tools like BFG Repo-Cleaner or git-filter-repo to remove secrets from history, (3) Implement pre-commit hooks to prevent future leaks.",
                    severity=SeverityLevel.CRITICAL,
                    effort="high",
                    is_auto_fixable=False,
                    cwe_id="CWE-798",
                    fix_snippet="""# Remove secrets from git history:
# 1. Install BFG Repo-Cleaner
# 2. Create a file with secret patterns to remove
# 3. Run: bfg --replace-text secrets.txt repo.git
# 4. Run: git reflog expire --expire=now --all
# 5. Run: git gc --prune=now --aggressive
# 6. Force push: git push --force --all

# Prevent future leaks with pre-commit hook:
# pip install pre-commit detect-secrets
# Add to .pre-commit-config.yaml:
# - repo: https://github.com/Yelp/detect-secrets
#   hooks:
#   - id: detect-secrets""",
                    references=[
                        "https://github.com/gitleaks/gitleaks",
                        "https://rtyley.github.io/bfg-repo-cleaner/",
                        "https://github.com/newren/git-filter-repo",
                    ],
                ),
                finding_count=len(findings),
            )
        else:
            self.record(
                name="Gitleaks Git History Scan",
                verdict=TestVerdict.FAIL,
                details=f"gitleaks detected secrets but output wasn't parseable (exit code {result.exit_code})",
            )
