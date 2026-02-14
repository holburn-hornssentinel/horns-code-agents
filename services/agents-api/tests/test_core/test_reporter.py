"""Tests for reporter module."""

import json
import pytest
from pathlib import Path
from horns_agents.core.reporter import Reporter
from horns_agents.core.base_agent import (
    AgentReport,
    TestResult,
    TestVerdict,
    Remediation,
    SeverityLevel,
)


@pytest.fixture
def sample_report():
    """Create a sample agent report."""
    report = AgentReport(agent_name="test", target_url="https://example.com")
    report.add_result(TestResult(name="Test 1", verdict=TestVerdict.PASS, details="OK"))
    report.add_result(TestResult(name="Test 2", verdict=TestVerdict.FAIL, details="Error"))
    report.add_result(TestResult(name="Test 3", verdict=TestVerdict.SKIP))
    report.finalize()
    return report


@pytest.fixture
def reporter(tmp_path):
    """Create reporter with temp directory."""
    return Reporter(output_dir=str(tmp_path))


class TestReporter:
    """Tests for Reporter."""

    def test_initialization(self, tmp_path):
        """Should initialize with output directory."""
        reporter = Reporter(output_dir=str(tmp_path))
        assert reporter.output_dir == tmp_path
        assert tmp_path.exists()

    def test_generate_json(self, reporter, sample_report):
        """Should generate JSON report."""
        output = reporter.generate([sample_report], format="json", filename="test")

        assert output.exists()
        assert output.suffix == ".json"

        with open(output) as f:
            data = json.load(f)

        assert "reports" in data
        assert "summary" in data
        assert len(data["reports"]) == 1
        assert data["reports"][0]["agent_name"] == "test"
        assert len(data["reports"][0]["test_results"]) == 3

    def test_generate_markdown(self, reporter, sample_report):
        """Should generate Markdown report."""
        output = reporter.generate([sample_report], format="markdown", filename="test")

        assert output.exists()
        assert output.suffix == ".md"

        content = output.read_text()
        assert "# Horns Agent Framework Report" in content
        assert "## Test Agent" in content
        assert "Test 1" in content

    def test_generate_html(self, reporter, sample_report):
        """Should generate HTML report."""
        output = reporter.generate([sample_report], format="html", filename="test")

        assert output.exists()
        assert output.suffix == ".html"

        content = output.read_text()
        assert "<!DOCTYPE html>" in content
        assert "Horns Agent Framework" in content
        assert "Test 1" in content

    def test_overall_summary(self, reporter, sample_report):
        """Should compute overall summary across multiple reports."""
        report2 = AgentReport(agent_name="test2", target_url="https://example.com")
        report2.add_result(TestResult(name="Test A", verdict=TestVerdict.PASS))
        report2.add_result(TestResult(name="Test B", verdict=TestVerdict.PASS))
        report2.finalize()

        summary = reporter._compute_overall_summary([sample_report, report2])

        assert summary["total"] == 5
        assert summary["passed"] == 3
        assert summary["failed"] == 1
        assert summary["skipped"] == 1

    def test_verdict_icon(self):
        """Should return icons for verdicts."""
        assert Reporter._verdict_icon(TestVerdict.PASS) == "✅"
        assert Reporter._verdict_icon(TestVerdict.FAIL) == "❌"
        assert Reporter._verdict_icon(TestVerdict.SKIP) == "⏭️"
        assert Reporter._verdict_icon(TestVerdict.WARNING) == "⚠️"

    def test_verdict_class(self):
        """Should return CSS classes for verdicts."""
        assert Reporter._verdict_class(TestVerdict.PASS) == "pass"
        assert Reporter._verdict_class(TestVerdict.FAIL) == "fail"
        assert Reporter._verdict_class(TestVerdict.SKIP) == "skip"
        assert Reporter._verdict_class(TestVerdict.WARNING) == "warning"

    def test_github_actions_annotate(self, reporter, sample_report, capsys):
        """Should print GitHub Actions annotations."""
        reporter.github_actions_annotate([sample_report])

        captured = capsys.readouterr()
        assert "::error" in captured.out
        assert "Test 2" in captured.out
        assert "Error" in captured.out

    def test_unsupported_format(self, reporter, sample_report):
        """Should raise error for unsupported format."""
        with pytest.raises(ValueError, match="Unsupported format"):
            reporter.generate([sample_report], format="xml")

    def test_json_with_remediation(self, reporter):
        """Should serialize remediation in JSON output."""
        remediation = Remediation(
            description="Enable HTTPS",
            severity=SeverityLevel.HIGH,
            effort="low",
            is_auto_fixable=False,
            cwe_id="CWE-319",
            owasp_ref="A02:2021",
            fix_snippet="RewriteEngine On",
            references=["https://example.com/docs"],
        )

        report = AgentReport(agent_name="security", target_url="https://example.com")
        report.add_result(
            TestResult(
                name="HTTPS Check",
                verdict=TestVerdict.FAIL,
                details="Not using HTTPS",
                remediation=remediation,
            )
        )
        report.finalize()

        output = reporter.generate([report], format="json", filename="remediation_test")

        with open(output) as f:
            data = json.load(f)

        test_result = data["reports"][0]["test_results"][0]
        assert test_result["remediation"] is not None
        assert test_result["remediation"]["description"] == "Enable HTTPS"
        assert test_result["remediation"]["severity"] == "high"
        assert test_result["remediation"]["effort"] == "low"
        assert test_result["remediation"]["cwe_id"] == "CWE-319"
        assert test_result["remediation"]["owasp_ref"] == "A02:2021"
        assert test_result["remediation"]["fix_snippet"] == "RewriteEngine On"
        assert test_result["remediation"]["references"] == ["https://example.com/docs"]

    def test_json_without_remediation_backward_compat(self, reporter):
        """Should handle results without remediation for backward compatibility."""
        report = AgentReport(agent_name="test", target_url="https://example.com")
        report.add_result(TestResult(name="Test", verdict=TestVerdict.PASS))
        report.finalize()

        output = reporter.generate([report], format="json", filename="no_remediation")

        with open(output) as f:
            data = json.load(f)

        test_result = data["reports"][0]["test_results"][0]
        assert test_result["remediation"] is None

    def test_markdown_with_remediation(self, reporter):
        """Should include remediation in Markdown output."""
        remediation = Remediation(
            description="Add CSP header",
            severity=SeverityLevel.MEDIUM,
            effort="medium",
            cwe_id="CWE-79",
            fix_snippet="Content-Security-Policy: default-src 'self'",
        )

        report = AgentReport(agent_name="security", target_url="https://example.com")
        report.add_result(
            TestResult(
                name="CSP Check",
                verdict=TestVerdict.WARNING,
                details="CSP missing",
                remediation=remediation,
            )
        )
        report.finalize()

        output = reporter.generate([report], format="markdown", filename="md_remediation")
        content = output.read_text()

        assert "Remediation" in content
        assert "MEDIUM" in content
        assert "Add CSP header" in content
        assert "CWE-79" in content
        assert "Content-Security-Policy" in content

    def test_html_with_remediation(self, reporter):
        """Should include remediation in HTML output."""
        remediation = Remediation(
            description="Enable HSTS",
            severity=SeverityLevel.HIGH,
            effort="low",
        )

        report = AgentReport(agent_name="security", target_url="https://example.com")
        report.add_result(
            TestResult(
                name="HSTS Check",
                verdict=TestVerdict.FAIL,
                details="HSTS missing",
                remediation=remediation,
            )
        )
        report.finalize()

        output = reporter.generate([report], format="html", filename="html_remediation")
        content = output.read_text()

        assert "Remediation" in content or "remediation" in content
        assert "Enable HSTS" in content
