"""Tests for base agent module."""

import pytest
from horns_agents.core.base_agent import (
    BaseAgent,
    TestResult,
    TestVerdict,
    AgentReport,
    SeverityLevel,
    Remediation,
)
from horns_agents.core.config import TargetConfig


class TestTestVerdict:
    """Tests for TestVerdict enum."""

    def test_verdict_values(self):
        """Should have all verdict types."""
        assert TestVerdict.PASS == "pass"
        assert TestVerdict.FAIL == "fail"
        assert TestVerdict.SKIP == "skip"
        assert TestVerdict.WARNING == "warning"


class TestSeverityLevel:
    """Tests for SeverityLevel enum."""

    def test_severity_values(self):
        """Should have all severity levels."""
        assert SeverityLevel.CRITICAL == "critical"
        assert SeverityLevel.HIGH == "high"
        assert SeverityLevel.MEDIUM == "medium"
        assert SeverityLevel.LOW == "low"
        assert SeverityLevel.INFO == "info"


class TestRemediation:
    """Tests for Remediation dataclass."""

    def test_minimal_remediation(self):
        """Should create remediation with minimal fields."""
        rem = Remediation(description="Fix this issue")

        assert rem.description == "Fix this issue"
        assert rem.severity == SeverityLevel.INFO
        assert rem.effort == "low"
        assert rem.is_auto_fixable is False
        assert rem.cwe_id is None
        assert rem.owasp_ref is None
        assert rem.fix_snippet is None
        assert rem.references == []

    def test_full_remediation(self):
        """Should create remediation with all fields."""
        rem = Remediation(
            description="Enable HTTPS",
            severity=SeverityLevel.HIGH,
            effort="medium",
            is_auto_fixable=True,
            cwe_id="CWE-319",
            owasp_ref="A02:2021",
            fix_snippet="RewriteEngine On",
            references=["https://example.com/docs"],
        )

        assert rem.description == "Enable HTTPS"
        assert rem.severity == SeverityLevel.HIGH
        assert rem.effort == "medium"
        assert rem.is_auto_fixable is True
        assert rem.cwe_id == "CWE-319"
        assert rem.owasp_ref == "A02:2021"
        assert rem.fix_snippet == "RewriteEngine On"
        assert rem.references == ["https://example.com/docs"]


class TestTestResult:
    """Tests for TestResult dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        result = TestResult(name="Test", verdict=TestVerdict.PASS)

        assert result.name == "Test"
        assert result.verdict == TestVerdict.PASS
        assert result.details == ""
        assert result.metadata == {}
        assert result.timestamp is not None

    def test_passed_property(self):
        """Should check if test passed."""
        result_pass = TestResult(name="Test", verdict=TestVerdict.PASS)
        result_fail = TestResult(name="Test", verdict=TestVerdict.FAIL)

        assert result_pass.passed is True
        assert result_fail.passed is False

    def test_failed_property(self):
        """Should check if test failed."""
        result_fail = TestResult(name="Test", verdict=TestVerdict.FAIL)
        result_pass = TestResult(name="Test", verdict=TestVerdict.PASS)

        assert result_fail.failed is True
        assert result_pass.failed is False

    def test_skipped_property(self):
        """Should check if test was skipped."""
        result_skip = TestResult(name="Test", verdict=TestVerdict.SKIP)
        result_pass = TestResult(name="Test", verdict=TestVerdict.PASS)

        assert result_skip.skipped is True
        assert result_pass.skipped is False

    def test_with_details_and_metadata(self):
        """Should accept details and metadata."""
        result = TestResult(
            name="Security Check",
            verdict=TestVerdict.FAIL,
            details="Missing CSP header",
            metadata={"header": "Content-Security-Policy", "expected": True},
        )

        assert result.details == "Missing CSP header"
        assert result.metadata["header"] == "Content-Security-Policy"

    def test_with_remediation(self):
        """Should accept remediation object."""
        remediation = Remediation(
            description="Add CSP header",
            severity=SeverityLevel.HIGH,
            cwe_id="CWE-79",
        )
        result = TestResult(
            name="CSP Check",
            verdict=TestVerdict.FAIL,
            remediation=remediation,
        )

        assert result.remediation is not None
        assert result.remediation.description == "Add CSP header"
        assert result.remediation.severity == SeverityLevel.HIGH

    def test_remediation_defaults_to_none(self):
        """Should default to no remediation for backward compatibility."""
        result = TestResult(name="Test", verdict=TestVerdict.PASS)

        assert result.remediation is None


class TestAgentReport:
    """Tests for AgentReport."""

    def test_initialization(self):
        """Should initialize with agent info."""
        report = AgentReport(agent_name="security", target_url="https://example.com")

        assert report.agent_name == "security"
        assert report.target_url == "https://example.com"
        assert report.test_results == []
        assert report.summary == {}

    def test_add_result(self):
        """Should add test results."""
        report = AgentReport(agent_name="test", target_url="https://example.com")
        result = TestResult(name="Test 1", verdict=TestVerdict.PASS)

        report.add_result(result)

        assert len(report.test_results) == 1
        assert report.test_results[0] == result

    def test_finalize_computes_summary(self):
        """Should compute summary on finalize."""
        report = AgentReport(agent_name="test", target_url="https://example.com")
        report.add_result(TestResult(name="Test 1", verdict=TestVerdict.PASS))
        report.add_result(TestResult(name="Test 2", verdict=TestVerdict.PASS))
        report.add_result(TestResult(name="Test 3", verdict=TestVerdict.FAIL))
        report.add_result(TestResult(name="Test 4", verdict=TestVerdict.SKIP))
        report.add_result(TestResult(name="Test 5", verdict=TestVerdict.WARNING))

        report.finalize()

        assert report.summary["total"] == 5
        assert report.summary["passed"] == 2
        assert report.summary["failed"] == 1
        assert report.summary["skipped"] == 1
        assert report.summary["warnings"] == 1
        assert report.end_time is not None

    def test_all_passed_property(self):
        """Should check if all tests passed."""
        report = AgentReport(agent_name="test", target_url="https://example.com")
        report.add_result(TestResult(name="Test 1", verdict=TestVerdict.PASS))
        report.add_result(TestResult(name="Test 2", verdict=TestVerdict.PASS))
        report.finalize()

        assert report.all_passed is True

    def test_all_passed_with_failures(self):
        """Should return False when tests failed."""
        report = AgentReport(agent_name="test", target_url="https://example.com")
        report.add_result(TestResult(name="Test 1", verdict=TestVerdict.PASS))
        report.add_result(TestResult(name="Test 2", verdict=TestVerdict.FAIL))
        report.finalize()

        assert report.all_passed is False


# Mock agent for testing BaseAgent
class MockAgent(BaseAgent):
    """Mock agent for testing."""

    def __init__(self, target_config: TargetConfig):
        super().__init__(
            target_config=target_config,
            agent_name="mock",
            browser_manager=None,
            ai_engine=None,
        )
        self.discover_called = False
        self.universal_tests_called = False
        self.feature_tests_called = False

    async def discover(self):
        """Mock discovery."""
        self.discover_called = True
        return {"platform": "test", "features": ["buttons", "forms"]}

    async def run_universal_tests(self):
        """Mock universal tests."""
        self.universal_tests_called = True
        self.record("Universal Test 1", TestVerdict.PASS)
        self.record("Universal Test 2", TestVerdict.PASS)

    async def run_feature_tests(self):
        """Mock feature tests."""
        self.feature_tests_called = True
        self.record("Feature Test 1", TestVerdict.PASS)


@pytest.mark.asyncio
class TestBaseAgent:
    """Tests for BaseAgent."""

    async def test_execute_runs_all_phases(self):
        """Should execute all three phases in order."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        report = await agent.execute()

        assert agent.discover_called is True
        assert agent.universal_tests_called is True
        assert agent.feature_tests_called is True
        assert report.discovery_info == {
            "platform": "test",
            "features": ["buttons", "forms"],
        }

    async def test_execute_returns_report(self):
        """Should return finalized report."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        report = await agent.execute()

        assert isinstance(report, AgentReport)
        assert report.agent_name == "mock"
        assert report.target_url == "https://example.com"
        assert len(report.test_results) == 3
        assert report.summary["total"] == 3
        assert report.summary["passed"] == 3

    async def test_record_adds_result(self):
        """Should record test results."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        result = agent.record("Test", TestVerdict.PASS, "Details here")

        assert isinstance(result, TestResult)
        assert result.name == "Test"
        assert result.verdict == TestVerdict.PASS
        assert result.details == "Details here"
        assert len(agent.report.test_results) == 1

    async def test_record_with_metadata(self):
        """Should record test results with metadata."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        result = agent.record(
            "Test", TestVerdict.FAIL, severity="high", category="security"
        )

        assert result.metadata["severity"] == "high"
        assert result.metadata["category"] == "security"

    async def test_record_with_remediation(self):
        """Should record test results with remediation."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        remediation = Remediation(
            description="Fix XSS vulnerability",
            severity=SeverityLevel.CRITICAL,
            effort="high",
            cwe_id="CWE-79",
        )
        result = agent.record(
            "XSS Check",
            TestVerdict.FAIL,
            "Unsafe inline script detected",
            remediation=remediation,
        )

        assert result.remediation is not None
        assert result.remediation.description == "Fix XSS vulnerability"
        assert result.remediation.severity == SeverityLevel.CRITICAL
        assert result.remediation.cwe_id == "CWE-79"

    async def test_record_without_remediation_backward_compat(self):
        """Should work without remediation for backward compatibility."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        result = agent.record("Old Test", TestVerdict.PASS, "Works fine")

        assert result.remediation is None
        assert result.name == "Old Test"
        assert result.verdict == TestVerdict.PASS

    async def test_structural_check_pass(self):
        """Should pass when threshold met."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        checks = [True, True, True, False]  # 3 out of 4
        result = agent.structural_check("Completeness", checks, threshold=3)

        assert result.verdict == TestVerdict.PASS
        assert "3/4 checks passed" in result.details
        assert result.metadata["passed_count"] == 3
        assert result.metadata["total_count"] == 4
        assert result.metadata["threshold"] == 3

    async def test_structural_check_fail(self):
        """Should fail when threshold not met."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        checks = [True, False, False, False]  # 1 out of 4
        result = agent.structural_check("Completeness", checks, threshold=3)

        assert result.verdict == TestVerdict.FAIL
        assert "1/4 checks passed" in result.details

    async def test_structural_check_with_details(self):
        """Should include additional details."""
        target_config = TargetConfig.from_url("https://example.com")
        agent = MockAgent(target_config)

        checks = [True, True, False]
        result = agent.structural_check(
            "Page Quality", checks, threshold=2, details="Missing footer"
        )

        assert result.verdict == TestVerdict.PASS
        assert "2/3 checks passed" in result.details
        assert "Missing footer" in result.details
