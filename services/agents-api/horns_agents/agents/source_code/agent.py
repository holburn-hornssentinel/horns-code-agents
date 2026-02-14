"""Source code analysis agent using Semgrep, Bandit, and Ruff.

Scans source code for security vulnerabilities, code quality issues, and best practice violations.
Uses multiple static analysis tools for comprehensive coverage.
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional, TYPE_CHECKING

from horns_agents.core.base_agent import BaseAgent, TestVerdict, Remediation, SeverityLevel
from horns_agents.core.config import TargetConfig
from horns_agents.core.tool_runner import check_tool_available, run_tool

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine


class SourceCodeAgent(BaseAgent):
    """Analyzes source code for security and quality issues.

    Tools:
    - Ruff: Fast Python linter (always available as dev dependency)
    - Semgrep: Multi-language static analysis (optional)
    - Bandit: Python security scanner (optional)

    Features:
    - Language detection by file extensions
    - Tool availability checking (graceful degradation)
    - Structured remediation with auto-fix suggestions
    - CWE mapping for security findings
    """

    REQUIRES_FILESYSTEM = True

    def __init__(
        self,
        target_config: TargetConfig,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize source code agent.

        Args:
            target_config: Target configuration with path
            browser_manager: Not used (filesystem agent)
            ai_engine: Optional AI engine for enrichment
        """
        super().__init__(
            target_config=target_config,
            agent_name="source_code",
            browser_manager=browser_manager,
            ai_engine=ai_engine,
        )
        self.target_path = target_config.path or "."
        self.languages: Dict[str, int] = {}
        self.tools_available: Dict[str, bool] = {}

    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Detect languages and check tool availability."""
        discovery_info = {
            "languages": {},
            "tools_available": {},
            "file_count": 0,
            "target_path": self.target_path,
        }

        # Check if path exists
        if not os.path.exists(self.target_path):
            discovery_info["error"] = f"Path not found: {self.target_path}"
            return discovery_info

        # Detect languages by file extensions
        language_extensions = {
            "python": [".py"],
            "javascript": [".js", ".jsx"],
            "typescript": [".ts", ".tsx"],
            "go": [".go"],
            "java": [".java"],
            "ruby": [".rb"],
            "php": [".php"],
            "c": [".c", ".h"],
            "cpp": [".cpp", ".hpp", ".cc", ".cxx"],
            "rust": [".rs"],
        }

        file_count = 0
        languages = {}

        for root, dirs, files in os.walk(self.target_path):
            # Skip common ignore directories
            dirs[:] = [d for d in dirs if d not in [".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"]]

            for file in files:
                file_count += 1
                ext = Path(file).suffix.lower()

                # Count by language
                for lang, exts in language_extensions.items():
                    if ext in exts:
                        languages[lang] = languages.get(lang, 0) + 1

        self.languages = languages
        discovery_info["languages"] = languages
        discovery_info["file_count"] = file_count

        # Check tool availability
        self.tools_available = {
            "ruff": await check_tool_available("ruff"),
            "semgrep": await check_tool_available("semgrep"),
            "bandit": await check_tool_available("bandit"),
        }
        discovery_info["tools_available"] = self.tools_available

        return discovery_info

    async def run_universal_tests(self) -> None:
        """Phase 2: Run Ruff (always available as dev dependency)."""
        if not self.tools_available.get("ruff"):
            self.record(
                name="Ruff Static Analysis",
                verdict=TestVerdict.SKIP,
                details="Ruff not available on PATH",
            )
            return

        # Run ruff check with JSON output
        result = await run_tool(
            "ruff",
            ["check", "--output-format=json", self.target_path],
            timeout=120,
            parse_json=True,
        )

        if result.timed_out:
            self.record(
                name="Ruff Static Analysis",
                verdict=TestVerdict.FAIL,
                details=f"Ruff timed out after 120 seconds",
            )
            return

        if result.exit_code == 0:
            self.record(
                name="Ruff Static Analysis",
                verdict=TestVerdict.PASS,
                details="No issues found by Ruff",
            )
            return

        # Parse Ruff findings
        if result.parsed_json:
            findings = result.parsed_json if isinstance(result.parsed_json, list) else []
            high_severity_count = sum(1 for f in findings if f.get("fix") is None)
            auto_fixable_count = sum(1 for f in findings if f.get("fix") is not None)

            verdict = TestVerdict.WARNING if auto_fixable_count > high_severity_count else TestVerdict.FAIL

            self.record(
                name="Ruff Static Analysis",
                verdict=verdict,
                details=f"Found {len(findings)} issues ({auto_fixable_count} auto-fixable)",
                remediation=Remediation(
                    description=f"Ruff found {len(findings)} code quality issues. Run 'ruff check --fix {self.target_path}' to auto-fix {auto_fixable_count} issues. Review remaining issues manually.",
                    severity=SeverityLevel.MEDIUM if verdict == TestVerdict.WARNING else SeverityLevel.HIGH,
                    effort="low" if auto_fixable_count > high_severity_count else "medium",
                    is_auto_fixable=auto_fixable_count > 0,
                    fix_snippet=f"ruff check --fix {self.target_path}",
                    references=[
                        "https://docs.astral.sh/ruff/",
                        "https://docs.astral.sh/ruff/rules/",
                    ],
                ),
                finding_count=len(findings),
                auto_fixable=auto_fixable_count,
            )
        else:
            self.record(
                name="Ruff Static Analysis",
                verdict=TestVerdict.WARNING,
                details=f"Ruff exited with code {result.exit_code} but output wasn't parseable",
            )

    async def run_feature_tests(self) -> None:
        """Phase 3: Run Semgrep and Bandit if available."""
        # Run Semgrep if available
        if self.tools_available.get("semgrep"):
            await self._run_semgrep()
        else:
            self.record(
                name="Semgrep Security Scan",
                verdict=TestVerdict.SKIP,
                details="Semgrep not installed. Install with: pip install semgrep",
            )

        # Run Bandit if available and Python detected
        if self.tools_available.get("bandit") and "python" in self.languages:
            await self._run_bandit()
        elif "python" in self.languages:
            self.record(
                name="Bandit Python Security",
                verdict=TestVerdict.SKIP,
                details="Bandit not installed. Install with: pip install bandit",
            )

    async def _run_semgrep(self) -> None:
        """Run Semgrep with auto config."""
        result = await run_tool(
            "semgrep",
            ["--config", "auto", "--json", self.target_path],
            timeout=300,  # 5 minutes for semgrep
            parse_json=True,
        )

        if result.timed_out:
            self.record(
                name="Semgrep Security Scan",
                verdict=TestVerdict.WARNING,
                details="Semgrep timed out after 5 minutes (large codebase)",
            )
            return

        if not result.parsed_json:
            self.record(
                name="Semgrep Security Scan",
                verdict=TestVerdict.WARNING,
                details=f"Semgrep exited with code {result.exit_code}",
            )
            return

        # Parse Semgrep results
        results = result.parsed_json.get("results", [])
        if not results:
            self.record(
                name="Semgrep Security Scan",
                verdict=TestVerdict.PASS,
                details="No security issues found by Semgrep",
            )
            return

        # Count by severity
        critical = sum(1 for r in results if r.get("extra", {}).get("severity") == "ERROR")
        warnings = sum(1 for r in results if r.get("extra", {}).get("severity") == "WARNING")
        auto_fixable = sum(1 for r in results if r.get("extra", {}).get("fix"))

        verdict = TestVerdict.FAIL if critical > 0 else TestVerdict.WARNING

        # Extract CWE if present
        cwe_ids = set()
        for r in results:
            metadata = r.get("extra", {}).get("metadata", {})
            if "cwe" in metadata:
                cwe_list = metadata["cwe"]
                if isinstance(cwe_list, list):
                    cwe_ids.update(cwe_list)

        cwe_str = ", ".join(sorted(cwe_ids)[:3]) if cwe_ids else None

        self.record(
            name="Semgrep Security Scan",
            verdict=verdict,
            details=f"Found {len(results)} issues: {critical} critical, {warnings} warnings ({auto_fixable} auto-fixable)",
            remediation=Remediation(
                description=f"Semgrep detected {len(results)} security issues including {critical} critical vulnerabilities. Review findings in Semgrep output and apply fixes. {auto_fixable} issues have automated fixes available.",
                severity=SeverityLevel.CRITICAL if critical > 5 else SeverityLevel.HIGH if critical > 0 else SeverityLevel.MEDIUM,
                effort="high",
                is_auto_fixable=auto_fixable > 0,
                cwe_id=cwe_str,
                fix_snippet=f"semgrep --config auto --autofix {self.target_path}" if auto_fixable > 0 else None,
                references=[
                    "https://semgrep.dev/docs/",
                    "https://semgrep.dev/r",
                ],
            ),
            finding_count=len(results),
            critical=critical,
            warnings=warnings,
            auto_fixable=auto_fixable,
        )

    async def _run_bandit(self) -> None:
        """Run Bandit for Python security issues."""
        result = await run_tool(
            "bandit",
            ["-r", self.target_path, "-f", "json"],
            timeout=180,  # 3 minutes
            parse_json=True,
        )

        if result.timed_out:
            self.record(
                name="Bandit Python Security",
                verdict=TestVerdict.WARNING,
                details="Bandit timed out after 3 minutes",
            )
            return

        if not result.parsed_json:
            self.record(
                name="Bandit Python Security",
                verdict=TestVerdict.WARNING,
                details=f"Bandit exited with code {result.exit_code}",
            )
            return

        # Parse Bandit results
        results = result.parsed_json.get("results", [])
        if not results:
            self.record(
                name="Bandit Python Security",
                verdict=TestVerdict.PASS,
                details="No Python security issues found by Bandit",
            )
            return

        # Count by severity
        high = sum(1 for r in results if r.get("issue_severity") == "HIGH")
        medium = sum(1 for r in results if r.get("issue_severity") == "MEDIUM")
        low = sum(1 for r in results if r.get("issue_severity") == "LOW")

        verdict = TestVerdict.FAIL if high > 0 else TestVerdict.WARNING

        # Extract CWE IDs
        cwe_ids = set()
        for r in results:
            cwe = r.get("issue_cwe", {})
            if isinstance(cwe, dict) and "id" in cwe:
                cwe_ids.add(f"CWE-{cwe['id']}")

        cwe_str = ", ".join(sorted(cwe_ids)[:3]) if cwe_ids else None

        self.record(
            name="Bandit Python Security",
            verdict=verdict,
            details=f"Found {len(results)} issues: {high} high, {medium} medium, {low} low severity",
            remediation=Remediation(
                description=f"Bandit found {len(results)} Python security issues including {high} high-severity vulnerabilities. Common issues include SQL injection, hardcoded passwords, insecure random, and unsafe deserialization. Review each finding and apply recommended fixes.",
                severity=SeverityLevel.HIGH if high > 0 else SeverityLevel.MEDIUM,
                effort="medium",
                is_auto_fixable=False,
                cwe_id=cwe_str,
                references=[
                    "https://bandit.readthedocs.io/",
                    "https://bandit.readthedocs.io/en/latest/plugins/index.html",
                ],
            ),
            finding_count=len(results),
            high=high,
            medium=medium,
            low=low,
        )
