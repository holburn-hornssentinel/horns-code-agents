"""Report generation in multiple formats (JSON, Markdown, HTML)."""

import json
from pathlib import Path
from typing import List, Literal
from jinja2 import Environment, FileSystemLoader, select_autoescape
from horns_agents.core.base_agent import AgentReport, TestVerdict


class Reporter:
    """Generates reports in various formats."""

    def __init__(self, output_dir: str = "./reports"):
        """Initialize reporter.

        Args:
            output_dir: Directory to write reports to
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Setup Jinja2 for HTML templates
        # Path(__file__) = /app/horns_agents/core/reporter.py
        # Need /app/templates, so go up 3 levels
        template_dir = Path(__file__).parent.parent.parent / "templates"
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(["html", "xml"]),
        )

    def generate(
        self,
        reports: List[AgentReport],
        format: Literal["json", "markdown", "html"] = "json",
        filename: str = "report",
    ) -> Path:
        """Generate report in specified format.

        Args:
            reports: List of agent reports to include
            format: Output format (json, markdown, html)
            filename: Output filename (without extension)

        Returns:
            Path to generated report file
        """
        if format == "json":
            return self._generate_json(reports, filename)
        elif format == "markdown":
            return self._generate_markdown(reports, filename)
        elif format == "html":
            return self._generate_html(reports, filename)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _generate_json(self, reports: List[AgentReport], filename: str) -> Path:
        """Generate JSON report."""
        output_path = self.output_dir / f"{filename}.json"

        report_data = {
            "reports": [self._report_to_dict(r) for r in reports],
            "summary": self._compute_overall_summary(reports),
        }

        with open(output_path, "w") as f:
            json.dump(report_data, f, indent=2, default=str)

        return output_path

    def _generate_markdown(self, reports: List[AgentReport], filename: str) -> Path:
        """Generate Markdown report."""
        output_path = self.output_dir / f"{filename}.md"

        lines = ["# Horns Agent Framework Report\n"]

        # Overall summary
        summary = self._compute_overall_summary(reports)
        lines.append("## Overall Summary\n")
        lines.append(f"- **Total Tests**: {summary['total']}")
        lines.append(f"- **Passed**: {summary['passed']} ✅")
        lines.append(f"- **Failed**: {summary['failed']} ❌")
        lines.append(f"- **Skipped**: {summary['skipped']} ⚠️")
        lines.append(f"- **Warnings**: {summary['warnings']} ⚠️\n")

        # Individual agent reports
        for report in reports:
            lines.append(f"## {report.agent_name.title()} Agent\n")
            lines.append(f"**Target**: {report.target_url}\n")

            # Summary
            lines.append("### Summary\n")
            for key, value in report.summary.items():
                lines.append(f"- {key.title()}: {value}")
            lines.append("")

            # Test results
            if report.test_results:
                lines.append("### Test Results\n")
                for result in report.test_results:
                    icon = self._verdict_icon(result.verdict)
                    lines.append(f"- {icon} **{result.name}**")
                    if result.details:
                        lines.append(f"  - {result.details}")

                    # Add remediation if present
                    if result.remediation:
                        rem = result.remediation
                        lines.append(f"\n  **Remediation** (Severity: {rem.severity.value.upper()}, Effort: {rem.effort}):")
                        lines.append(f"  - {rem.description}")
                        if rem.cwe_id:
                            lines.append(f"  - **CWE**: {rem.cwe_id}")
                        if rem.owasp_ref:
                            lines.append(f"  - **OWASP**: {rem.owasp_ref}")
                        if rem.fix_snippet:
                            lines.append(f"  - **Fix**:")
                            lines.append(f"    ```")
                            lines.append(f"    {rem.fix_snippet}")
                            lines.append(f"    ```")
                        if rem.references:
                            lines.append(f"  - **References**:")
                            for ref in rem.references:
                                lines.append(f"    - {ref}")
                        lines.append("")
                lines.append("")

        with open(output_path, "w") as f:
            f.write("\n".join(lines))

        return output_path

    def _generate_html(self, reports: List[AgentReport], filename: str) -> Path:
        """Generate HTML report."""
        output_path = self.output_dir / f"{filename}.html"

        template = self.jinja_env.get_template("report.html.j2")

        html_content = template.render(
            reports=reports,
            summary=self._compute_overall_summary(reports),
            verdict_icon=self._verdict_icon,
            verdict_class=self._verdict_class,
        )

        with open(output_path, "w") as f:
            f.write(html_content)

        return output_path

    def github_actions_annotate(self, reports: List[AgentReport]) -> None:
        """Generate GitHub Actions annotations for failed tests.

        Prints special formatted output that GitHub Actions will recognize
        and display as annotations on the PR.
        """
        for report in reports:
            for result in report.test_results:
                if result.verdict == TestVerdict.FAIL:
                    # Format: ::error file={name},line={line},title={title}::{message}
                    print(
                        f"::error title=[{report.agent_name}] {result.name}::{result.details}"
                    )
                elif result.verdict == TestVerdict.WARNING:
                    print(
                        f"::warning title=[{report.agent_name}] {result.name}::{result.details}"
                    )

    def _report_to_dict(self, report: AgentReport) -> dict:
        """Convert AgentReport to dictionary for JSON serialization."""
        return {
            "agent_name": report.agent_name,
            "target_url": report.target_url,
            "start_time": report.start_time,
            "end_time": report.end_time,
            "discovery_info": report.discovery_info,
            "test_results": [
                {
                    "name": r.name,
                    "verdict": r.verdict.value,
                    "details": r.details,
                    "timestamp": r.timestamp,
                    "metadata": r.metadata,
                    "remediation": (
                        {
                            "description": r.remediation.description,
                            "severity": r.remediation.severity.value,
                            "effort": r.remediation.effort,
                            "is_auto_fixable": r.remediation.is_auto_fixable,
                            "cwe_id": r.remediation.cwe_id,
                            "owasp_ref": r.remediation.owasp_ref,
                            "fix_snippet": r.remediation.fix_snippet,
                            "references": r.remediation.references,
                        }
                        if r.remediation
                        else None
                    ),
                }
                for r in report.test_results
            ],
            "summary": report.summary,
            "ai_analysis": report.ai_analysis,
        }

    def _compute_overall_summary(self, reports: List[AgentReport]) -> dict:
        """Compute overall summary across all reports."""
        summary = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "warnings": 0}

        for report in reports:
            for key in summary:
                summary[key] += report.summary.get(key, 0)

        return summary

    @staticmethod
    def _verdict_icon(verdict: TestVerdict) -> str:
        """Get icon for verdict."""
        icons = {
            TestVerdict.PASS: "✅",
            TestVerdict.FAIL: "❌",
            TestVerdict.SKIP: "⏭️",
            TestVerdict.WARNING: "⚠️",
        }
        return icons.get(verdict, "❓")

    @staticmethod
    def _verdict_class(verdict: TestVerdict) -> str:
        """Get CSS class for verdict."""
        classes = {
            TestVerdict.PASS: "pass",
            TestVerdict.FAIL: "fail",
            TestVerdict.SKIP: "skip",
            TestVerdict.WARNING: "warning",
        }
        return classes.get(verdict, "unknown")
