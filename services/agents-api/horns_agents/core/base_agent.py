"""Base agent class with three-phase lifecycle."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from horns_agents.core.browser import BrowserManager
    from horns_agents.core.ai_engine import GeminiEngine
    from horns_agents.core.config import TargetConfig


class TestVerdict(str, Enum):
    """Test result verdict."""

    PASS = "pass"
    FAIL = "fail"
    SKIP = "skip"
    WARNING = "warning"


class SeverityLevel(str, Enum):
    """Severity level for remediation."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class Remediation:
    """Structured remediation suggestion for a test failure or warning.

    Provides actionable guidance on how to fix issues, including severity,
    effort estimates, code snippets, and security references (CWE, OWASP).
    """

    description: str
    severity: SeverityLevel = SeverityLevel.INFO
    effort: str = "low"  # "low" | "medium" | "high"
    is_auto_fixable: bool = False
    cwe_id: Optional[str] = None  # e.g., "CWE-79"
    owasp_ref: Optional[str] = None  # e.g., "A02:2021"
    fix_snippet: Optional[str] = None
    references: List[str] = field(default_factory=list)


@dataclass
class TestResult:
    """Individual test result."""

    name: str
    verdict: TestVerdict
    details: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    remediation: Optional[Remediation] = None

    @property
    def passed(self) -> bool:
        """Check if test passed."""
        return self.verdict == TestVerdict.PASS

    @property
    def failed(self) -> bool:
        """Check if test failed."""
        return self.verdict == TestVerdict.FAIL

    @property
    def skipped(self) -> bool:
        """Check if test was skipped."""
        return self.verdict == TestVerdict.SKIP


@dataclass
class AgentReport:
    """Complete agent execution report."""

    agent_name: str
    target_url: str = ""
    target_path: str = ""
    start_time: str = field(default_factory=lambda: datetime.now().isoformat())
    end_time: Optional[str] = None
    discovery_info: Dict[str, Any] = field(default_factory=dict)
    test_results: List[TestResult] = field(default_factory=list)
    summary: Dict[str, int] = field(default_factory=dict)
    ai_analysis: Optional[str] = None

    def add_result(self, result: TestResult) -> None:
        """Add a test result to the report.

        Args:
            result: Test result to add
        """
        self.test_results.append(result)

    def finalize(self) -> None:
        """Finalize report by computing summary."""
        self.end_time = datetime.now().isoformat()
        self.summary = {
            "total": len(self.test_results),
            "passed": sum(1 for r in self.test_results if r.passed),
            "failed": sum(1 for r in self.test_results if r.failed),
            "skipped": sum(1 for r in self.test_results if r.skipped),
            "warnings": sum(
                1 for r in self.test_results if r.verdict == TestVerdict.WARNING
            ),
        }

    @property
    def all_passed(self) -> bool:
        """Check if all tests passed."""
        return self.summary.get("failed", 1) == 0 and self.summary.get("total", 0) > 0


class BaseAgent(ABC):
    """Abstract base class for all agents implementing three-phase lifecycle.

    All agents must implement:
    1. discover() - Platform detection, feature discovery
    2. run_universal_tests() - Tests that always run
    3. run_feature_tests() - Conditional tests based on discovery

    The execute() method orchestrates the three phases and returns a report.
    """

    # Subclasses should set this to True if they require Playwright browser
    REQUIRES_BROWSER: bool = False

    # Subclasses should set this to True if they require filesystem access (local path targets)
    REQUIRES_FILESYSTEM: bool = False

    def __init__(
        self,
        target_config: "TargetConfig",
        agent_name: str,
        browser_manager: Optional["BrowserManager"] = None,
        ai_engine: Optional["GeminiEngine"] = None,
    ):
        """Initialize base agent.

        Args:
            target_config: Target configuration (includes URL, timeout, etc.)
            agent_name: Name of the agent (e.g., "security", "a11y")
            browser_manager: Optional shared browser manager for browser agents
            ai_engine: Optional AI engine for enriching results
        """
        self.target_config = target_config
        self.target_url = target_config.url
        self.agent_name = agent_name
        self.browser_manager = browser_manager
        self.ai_engine = ai_engine
        self.report = AgentReport(
            agent_name=agent_name,
            target_url=target_config.url,
            target_path=target_config.path or "",
        )

    @abstractmethod
    async def discover(self) -> Dict[str, Any]:
        """Phase 1: Discover platform, features, and target characteristics.

        Returns:
            Dictionary with discovery information to be stored in report
        """
        pass

    @abstractmethod
    async def run_universal_tests(self) -> None:
        """Phase 2: Run tests that always execute regardless of discovery.

        These are baseline tests that apply to all targets.
        Tests should call self.record() to add results.
        """
        pass

    @abstractmethod
    async def run_feature_tests(self) -> None:
        """Phase 3: Run tests conditional on discovered features.

        These tests only run if specific features were discovered in Phase 1.
        Tests should call self.record() to add results.
        """
        pass

    async def execute(self) -> AgentReport:
        """Execute the complete three-phase agent lifecycle.

        Returns:
            Complete agent report with all test results
        """
        # Phase 1: Discovery
        self.report.discovery_info = await self.discover()

        # Phase 2: Universal tests (always run)
        await self.run_universal_tests()

        # Phase 3: Feature tests (conditional)
        await self.run_feature_tests()

        # Finalize report
        self.report.finalize()

        # Optional: AI enrichment
        if self.ai_engine and self.ai_engine.is_available:
            await self._enrich_with_ai()

        return self.report

    async def _enrich_with_ai(self) -> None:
        """Enrich report with AI analysis (optional post-processing).

        Pass 1: Generate overall summary analysis for the report
        Pass 2: Generate structured remediation for each finding without hardcoded remediation
        """
        if not self.ai_engine or not self.ai_engine.is_available:
            return

        # Pass 1: Overall summary analysis
        summary = self.report.summary
        failed_tests = [r for r in self.report.test_results if r.failed]
        warning_tests = [
            r for r in self.report.test_results if r.verdict == TestVerdict.WARNING
        ]

        context = f"""Agent: {self.agent_name}
Target: {self.target_url}
Results: {summary.get('passed', 0)} passed, {summary.get('failed', 0)} failed, {summary.get('warnings', 0)} warnings

Failed Tests:
{chr(10).join(f'- {t.name}: {t.details}' for t in failed_tests[:5])}

Warning Tests:
{chr(10).join(f'- {t.name}: {t.details}' for t in warning_tests[:5])}"""

        prompt = """Analyze the test results above and provide:
1. Overall severity assessment (low/medium/high/critical)
2. Top 3 priority issues to fix
3. Brief recommendations (2-3 sentences)

Keep response concise and actionable."""

        analysis = await self.ai_engine.analyze(prompt, context)
        if analysis:
            self.report.ai_analysis = analysis

        # Pass 2: Per-finding structured remediation
        await self._enrich_findings_with_ai()

    async def _enrich_findings_with_ai(self) -> None:
        """Generate structured remediation for findings without hardcoded remediation.

        For each FAIL/WARNING result that has remediation=None, sends a structured
        prompt to AI requesting JSON with description, severity, effort, cwe_id, fix_snippet.
        Parses JSON gracefully and skips on failures (AI never gates results).
        """
        import json

        if not self.ai_engine or not self.ai_engine.is_available:
            return

        # Find results needing AI remediation
        needs_remediation = [
            r
            for r in self.report.test_results
            if r.verdict in (TestVerdict.FAIL, TestVerdict.WARNING)
            and r.remediation is None
        ]

        if not needs_remediation:
            return

        # Generate remediation for each finding
        for result in needs_remediation:
            prompt = f"""Generate structured remediation for this test failure:

Test: {result.name}
Status: {result.verdict.value}
Details: {result.details}
Target: {self.target_url}
Agent: {self.agent_name}

Respond with ONLY a JSON object (no markdown, no explanation) with this exact structure:
{{
  "description": "Clear explanation of how to fix this issue (2-3 sentences)",
  "severity": "critical" | "high" | "medium" | "low" | "info",
  "effort": "low" | "medium" | "high",
  "cwe_id": "CWE-XXX" or null if not security-related,
  "fix_snippet": "Code snippet showing the fix" or null,
  "references": ["URL1", "URL2"] or []
}}

Focus on actionable steps and best practices."""

            try:
                response = await self.ai_engine.analyze(prompt, "")
                if response:
                    # Parse JSON response
                    remediation_data = json.loads(response.strip())

                    # Create Remediation object
                    result.remediation = Remediation(
                        description=remediation_data.get("description", ""),
                        severity=SeverityLevel(
                            remediation_data.get("severity", "info")
                        ),
                        effort=remediation_data.get("effort", "medium"),
                        is_auto_fixable=False,  # AI doesn't determine this
                        cwe_id=remediation_data.get("cwe_id"),
                        fix_snippet=remediation_data.get("fix_snippet"),
                        references=remediation_data.get("references", []),
                    )
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                # Gracefully skip on AI failure - never gate results
                # Could log this for debugging if needed
                pass

    def record(
        self,
        name: str,
        verdict: TestVerdict,
        details: str = "",
        remediation: Optional[Remediation] = None,
        **metadata: Any,
    ) -> TestResult:
        """Record a test result.

        Args:
            name: Test name
            verdict: Test verdict (PASS/FAIL/SKIP/WARNING)
            details: Additional details about the test
            remediation: Optional structured remediation suggestion
            **metadata: Additional metadata to attach to result

        Returns:
            The recorded TestResult
        """
        result = TestResult(
            name=name,
            verdict=verdict,
            details=details,
            remediation=remediation,
            metadata=metadata,
        )
        self.report.add_result(result)
        return result

    def structural_check(
        self,
        name: str,
        checks: List[bool],
        threshold: int,
        details: str = "",
        **metadata: Any,
    ) -> TestResult:
        """Record a structural validation check (N out of M pattern).

        This implements the common pattern: passed = sum(checks) >= threshold

        Args:
            name: Test name
            checks: List of boolean check results
            threshold: Minimum number of checks that must pass
            details: Additional details
            **metadata: Additional metadata

        Returns:
            The recorded TestResult

        Example:
            >>> checks = [has_heading, has_content, has_buttons, has_forms]
            >>> self.structural_check("Page completeness", checks, threshold=3)
        """
        passed_count = sum(checks)
        total_count = len(checks)
        passed = passed_count >= threshold

        verdict = TestVerdict.PASS if passed else TestVerdict.FAIL

        # Enhance details with check counts
        check_details = f"{passed_count}/{total_count} checks passed (threshold: {threshold})"
        if details:
            check_details = f"{check_details} - {details}"

        return self.record(
            name=name,
            verdict=verdict,
            details=check_details,
            passed_count=passed_count,
            total_count=total_count,
            threshold=threshold,
            **metadata,
        )
