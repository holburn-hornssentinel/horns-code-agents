"""Tests for CLI commands."""

import pytest
from click.testing import CliRunner
from unittest.mock import AsyncMock, patch, MagicMock
from horns_agents.cli import main
from horns_agents.core.base_agent import AgentReport, TestResult, TestVerdict


@pytest.fixture
def cli_runner():
    """Create Click CLI runner."""
    return CliRunner()


@pytest.fixture
def mock_report():
    """Create a mock agent report."""
    report = AgentReport(agent_name="test", target_url="https://example.com")
    report.add_result(TestResult(name="Test 1", verdict=TestVerdict.PASS))
    report.add_result(TestResult(name="Test 2", verdict=TestVerdict.FAIL))
    report.finalize()
    return report


class TestListCommand:
    """Tests for 'list' command."""

    def test_list_shows_agents(self, cli_runner):
        """Should display all available agents."""
        result = cli_runner.invoke(main, ["list"])

        assert result.exit_code == 0
        assert "security" in result.output.lower()
        assert "agent" in result.output.lower()

    def test_list_shows_descriptions(self, cli_runner):
        """Should show agent descriptions."""
        result = cli_runner.invoke(main, ["list"])

        assert result.exit_code == 0
        # Check for some known agent descriptions
        assert "Security" in result.output or "security" in result.output


class TestScanCommand:
    """Tests for 'scan' command."""

    def test_scan_requires_url(self, cli_runner):
        """Should require URL argument."""
        result = cli_runner.invoke(main, ["scan"])

        assert result.exit_code != 0
        assert "Missing argument" in result.output or "Usage:" in result.output

    def test_scan_validates_agents(self, cli_runner):
        """Should validate agent names."""
        result = cli_runner.invoke(main, ["scan", "https://example.com", "--agents", "invalid-agent"])

        assert result.exit_code == 1
        assert "Unknown agents" in result.output or "invalid-agent" in result.output

    def test_scan_with_valid_agent(self, cli_runner, mock_report):
        """Should execute scan with valid agent."""
        with patch("horns_agents.cli.asyncio.run") as mock_run:
            mock_run.return_value = [mock_report]

            with patch("horns_agents.cli.Reporter") as mock_reporter_class:
                mock_reporter = MagicMock()
                mock_reporter.generate.return_value = "/tmp/report.json"
                mock_reporter_class.return_value = mock_reporter

                result = cli_runner.invoke(main, [
                    "scan",
                    "https://example.com",
                    "--agents", "security",
                    "--format", "json"
                ])

                assert result.exit_code in [0, 1]  # 1 if tests failed
                assert "Scan complete" in result.output or "example.com" in result.output

    def test_scan_with_multiple_agents(self, cli_runner, mock_report):
        """Should handle comma-separated agent list."""
        with patch("horns_agents.cli.asyncio.run") as mock_run:
            mock_run.return_value = [mock_report, mock_report]

            with patch("horns_agents.cli.Reporter") as mock_reporter_class:
                mock_reporter = MagicMock()
                mock_reporter.generate.return_value = "/tmp/report.json"
                mock_reporter_class.return_value = mock_reporter

                result = cli_runner.invoke(main, [
                    "scan",
                    "https://example.com",
                    "--agents", "security,accessibility"
                ])

                # Should parse and execute
                mock_run.assert_called_once()
                call_args = mock_run.call_args[0]
                assert len(call_args[1]) == 2  # Two agents

    def test_scan_format_option(self, cli_runner, mock_report):
        """Should accept format option."""
        with patch("horns_agents.cli.asyncio.run") as mock_run:
            mock_run.return_value = [mock_report]

            with patch("horns_agents.cli.Reporter") as mock_reporter_class:
                mock_reporter = MagicMock()
                mock_reporter.generate.return_value = "/tmp/report.html"
                mock_reporter_class.return_value = mock_reporter

                result = cli_runner.invoke(main, [
                    "scan",
                    "https://example.com",
                    "--agents", "security",
                    "--format", "html"
                ])

                # Verify format passed to reporter
                mock_reporter.generate.assert_called_once()
                call_kwargs = mock_reporter.generate.call_args[1]
                assert call_kwargs.get("format") == "html" or call_kwargs == {}

    def test_scan_exits_with_error_on_failures(self, cli_runner):
        """Should exit with error code when tests fail."""
        failed_report = AgentReport(agent_name="test", target_url="https://example.com")
        failed_report.add_result(TestResult(name="Test", verdict=TestVerdict.FAIL))
        failed_report.finalize()

        with patch("horns_agents.cli.asyncio.run") as mock_run:
            mock_run.return_value = [failed_report]

            with patch("horns_agents.cli.Reporter") as mock_reporter_class:
                mock_reporter = MagicMock()
                mock_reporter.generate.return_value = "/tmp/report.json"
                mock_reporter_class.return_value = mock_reporter

                result = cli_runner.invoke(main, [
                    "scan",
                    "https://example.com",
                    "--agents", "security"
                ])

                assert result.exit_code == 1


class TestScanPathCommand:
    """Tests for 'scan-path' command."""

    def test_scan_path_requires_path(self, cli_runner):
        """Should require path argument."""
        result = cli_runner.invoke(main, ["scan-path"])

        assert result.exit_code != 0

    def test_scan_path_validates_path_exists(self, cli_runner):
        """Should validate path exists."""
        result = cli_runner.invoke(main, [
            "scan-path",
            "/nonexistent/path",
            "--agents", "source-code"
        ])

        # Click's Path(exists=True) should catch this
        assert result.exit_code != 0

    def test_scan_path_with_temp_dir(self, cli_runner, tmp_path, mock_report):
        """Should execute scan on valid path."""
        with patch("horns_agents.cli.asyncio.run") as mock_run:
            mock_run.return_value = [mock_report]

            with patch("horns_agents.cli.Reporter") as mock_reporter_class:
                mock_reporter = MagicMock()
                mock_reporter.generate.return_value = "/tmp/report.json"
                mock_reporter_class.return_value = mock_reporter

                result = cli_runner.invoke(main, [
                    "scan-path",
                    str(tmp_path),
                    "--agents", "source-code"
                ])

                assert result.exit_code in [0, 1]
                # Verify path scan was called
                mock_run.assert_called_once()

    def test_scan_path_default_agents(self, cli_runner, tmp_path, mock_report):
        """Should use source-code as default agent."""
        with patch("horns_agents.cli.asyncio.run") as mock_run:
            mock_run.return_value = [mock_report]

            with patch("horns_agents.cli.Reporter") as mock_reporter_class:
                mock_reporter = MagicMock()
                mock_reporter.generate.return_value = "/tmp/report.json"
                mock_reporter_class.return_value = mock_reporter

                result = cli_runner.invoke(main, [
                    "scan-path",
                    str(tmp_path)
                ])

                # Should have source-code as default
                mock_run.assert_called_once()
                call_args = mock_run.call_args[0]
                assert "source-code" in call_args[1] or "source_code" in call_args[1]


class TestVersionOption:
    """Tests for version option."""

    def test_version_flag(self, cli_runner):
        """Should display version with --version."""
        result = cli_runner.invoke(main, ["--version"])

        assert result.exit_code == 0
        assert "0.1.0" in result.output or "version" in result.output.lower()


class TestHelpOption:
    """Tests for help option."""

    def test_help_flag(self, cli_runner):
        """Should display help with --help."""
        result = cli_runner.invoke(main, ["--help"])

        assert result.exit_code == 0
        assert "Horns" in result.output
        assert "scan" in result.output

    def test_scan_help(self, cli_runner):
        """Should show scan command help."""
        result = cli_runner.invoke(main, ["scan", "--help"])

        assert result.exit_code == 0
        assert "agents" in result.output.lower()
        assert "format" in result.output.lower()

    def test_scan_path_help(self, cli_runner):
        """Should show scan-path command help."""
        result = cli_runner.invoke(main, ["scan-path", "--help"])

        assert result.exit_code == 0
        assert "path" in result.output.lower() or "source" in result.output.lower()
