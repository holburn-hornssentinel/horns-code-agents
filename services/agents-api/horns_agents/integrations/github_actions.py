"""GitHub Actions integration for CI/CD workflows."""

import os
from typing import List
from horns_agents.core.base_agent import AgentReport, TestVerdict


class GitHubActionsIntegration:
    """GitHub Actions workflow integration."""

    @staticmethod
    def is_github_actions() -> bool:
        """Check if running in GitHub Actions environment."""
        return os.getenv("GITHUB_ACTIONS") == "true"

    @staticmethod
    def annotate_errors(reports: List[AgentReport]) -> None:
        """Output GitHub Actions annotations for errors and warnings.

        Format: ::error file={name},line={line},title={title}::{message}
        """
        for report in reports:
            for result in report.test_results:
                if result.verdict == TestVerdict.FAIL:
                    print(
                        f"::error title=[{report.agent_name}] {result.name}::{result.details}"
                    )
                elif result.verdict == TestVerdict.WARNING:
                    print(
                        f"::warning title=[{report.agent_name}] {result.name}::{result.details}"
                    )

    @staticmethod
    def set_output(name: str, value: str) -> None:
        """Set GitHub Actions output variable."""
        if GitHubActionsIntegration.is_github_actions():
            # GitHub Actions output format
            output_file = os.getenv("GITHUB_OUTPUT")
            if output_file:
                with open(output_file, "a") as f:
                    f.write(f"{name}={value}\n")

    @staticmethod
    def create_summary(reports: List[AgentReport]) -> str:
        """Create GitHub Actions job summary.

        Returns:
            Markdown summary for GitHub Actions
        """
        summary_lines = ["# 🦌 Horns Agent Scan Results\n"]

        # Overall summary
        total = sum(r.summary.get("total", 0) for r in reports)
        passed = sum(r.summary.get("passed", 0) for r in reports)
        failed = sum(r.summary.get("failed", 0) for r in reports)
        skipped = sum(r.summary.get("skipped", 0) for r in reports)
        warnings = sum(r.summary.get("warnings", 0) for r in reports)

        summary_lines.append("## Overall Summary\n")
        summary_lines.append("| Metric | Count |")
        summary_lines.append("|--------|-------|")
        summary_lines.append(f"| Total Tests | {total} |")
        summary_lines.append(f"| ✅ Passed | {passed} |")
        summary_lines.append(f"| ❌ Failed | {failed} |")
        summary_lines.append(f"| ⏭️ Skipped | {skipped} |")
        summary_lines.append(f"| ⚠️ Warnings | {warnings} |\n")

        # Per-agent results
        for report in reports:
            summary_lines.append(f"### {report.agent_name.title()} Agent\n")
            summary_lines.append(f"**Target**: `{report.target_url}`\n")

            if report.test_results:
                summary_lines.append("| Test | Result |")
                summary_lines.append("|------|--------|")
                for result in report.test_results:
                    icon = {
                        TestVerdict.PASS: "✅",
                        TestVerdict.FAIL: "❌",
                        TestVerdict.SKIP: "⏭️",
                        TestVerdict.WARNING: "⚠️",
                    }.get(result.verdict, "❓")
                    summary_lines.append(f"| {result.name} | {icon} |")
                summary_lines.append("")

        return "\n".join(summary_lines)

    @staticmethod
    def write_summary(reports: List[AgentReport]) -> None:
        """Write summary to GitHub Actions job summary file."""
        if not GitHubActionsIntegration.is_github_actions():
            return

        summary_file = os.getenv("GITHUB_STEP_SUMMARY")
        if summary_file:
            summary = GitHubActionsIntegration.create_summary(reports)
            with open(summary_file, "a") as f:
                f.write(summary)
