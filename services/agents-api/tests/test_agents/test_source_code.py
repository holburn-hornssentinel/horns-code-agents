"""Tests for SourceCodeAgent."""

import pytest
from unittest.mock import AsyncMock, patch
from horns_agents.agents.source_code import SourceCodeAgent
from horns_agents.core.base_agent import TestVerdict
from horns_agents.core.tool_runner import ToolResult


@pytest.fixture
def source_code_agent(path_config):
    """Create SourceCodeAgent for testing."""
    return SourceCodeAgent(
        target_config=path_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestSourceCodeAgent:
    """Tests for SourceCodeAgent."""

    async def test_initialization(self, source_code_agent, path_config):
        """Should initialize with correct config."""
        assert source_code_agent.agent_name == "source_code"
        assert source_code_agent.target_path == str(path_config.path)
        assert source_code_agent.REQUIRES_FILESYSTEM is True

    async def test_discover_detects_languages(self, source_code_agent, temp_source_dir):
        """Should detect languages from file extensions."""
        source_code_agent.target_path = str(temp_source_dir)

        discovery = await source_code_agent.discover()

        assert "languages" in discovery
        assert "python" in discovery["languages"]
        assert "javascript" in discovery["languages"]
        assert discovery["file_count"] > 0

    async def test_discover_checks_tool_availability(self, source_code_agent, temp_source_dir):
        """Should check which tools are available."""
        source_code_agent.target_path = str(temp_source_dir)

        with patch("horns_agents.core.tool_runner.check_tool_available") as mock_check:
            mock_check.return_value = True

            discovery = await source_code_agent.discover()

            assert "tools_available" in discovery
            assert len(discovery["tools_available"]) > 0

    async def test_ruff_pass(self, source_code_agent):
        """Should pass when Ruff finds no issues."""
        source_code_agent.tools_available = {"ruff": True}

        # Mock run_tool to return clean result
        with patch("horns_agents.agents.source_code.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="ruff",
                is_available=True,
                exit_code=0,
                stdout="[]",
                parsed_json=[],
            )

            await source_code_agent.run_universal_tests()

            results = source_code_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict == TestVerdict.PASS

    async def test_ruff_fail_with_issues(self, source_code_agent):
        """Should fail when Ruff finds issues."""
        source_code_agent.tools_available = {"ruff": True}

        # Mock run_tool to return issues
        with patch("horns_agents.agents.source_code.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="ruff",
                is_available=True,
                exit_code=1,
                stdout='[{"code": "E501", "message": "Line too long"}]',
                parsed_json=[
                    {"code": "E501", "message": "Line too long", "fix": None}
                ],
            )

            await source_code_agent.run_universal_tests()

            results = source_code_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict in [TestVerdict.FAIL, TestVerdict.WARNING]
            assert results[0].remediation is not None
            assert "ruff check --fix" in results[0].remediation.fix_snippet

    async def test_ruff_skip_when_not_available(self, source_code_agent):
        """Should skip when Ruff not available."""
        source_code_agent.tools_available = {"ruff": False}

        await source_code_agent.run_universal_tests()

        results = source_code_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP

    async def test_semgrep_pass(self, source_code_agent):
        """Should pass when Semgrep finds no issues."""
        source_code_agent.tools_available = {"semgrep": True}

        with patch("horns_agents.agents.source_code.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="semgrep",
                is_available=True,
                exit_code=0,
                parsed_json={"results": []},
            )

            await source_code_agent.run_feature_tests()

            results = source_code_agent.report.test_results
            semgrep_results = [r for r in results if "Semgrep" in r.name]
            assert len(semgrep_results) == 1
            assert semgrep_results[0].verdict == TestVerdict.PASS

    async def test_semgrep_fail_with_critical_issues(self, source_code_agent):
        """Should fail when Semgrep finds critical issues."""
        source_code_agent.tools_available = {"semgrep": True}

        with patch("horns_agents.agents.source_code.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="semgrep",
                is_available=True,
                exit_code=1,
                parsed_json={
                    "results": [
                        {
                            "extra": {
                                "severity": "ERROR",
                                "metadata": {"cwe": ["CWE-89"]},
                            }
                        },
                        {
                            "extra": {
                                "severity": "WARNING",
                            }
                        },
                    ]
                },
            )

            await source_code_agent.run_feature_tests()

            results = source_code_agent.report.test_results
            semgrep_results = [r for r in results if "Semgrep" in r.name]
            assert len(semgrep_results) == 1
            assert semgrep_results[0].verdict == TestVerdict.FAIL
            assert semgrep_results[0].remediation is not None
            assert "CWE-89" in (semgrep_results[0].remediation.cwe_id or "")

    async def test_bandit_skip_when_not_available(self, source_code_agent):
        """Should skip Bandit when not installed."""
        source_code_agent.tools_available = {"bandit": False}
        source_code_agent.languages = {"python": 10}

        await source_code_agent.run_feature_tests()

        # Should skip but not crash
        bandit_results = [r for r in source_code_agent.report.test_results if "Bandit" in r.name]
        if bandit_results:
            assert bandit_results[0].verdict == TestVerdict.SKIP

    async def test_bandit_fail_with_high_severity(self, source_code_agent):
        """Should fail when Bandit finds high-severity issues."""
        source_code_agent.tools_available = {"bandit": True}
        source_code_agent.languages = {"python": 10}

        with patch("horns_agents.agents.source_code.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="bandit",
                is_available=True,
                exit_code=1,
                parsed_json={
                    "results": [
                        {
                            "issue_severity": "HIGH",
                            "issue_cwe": {"id": 78},
                        },
                        {
                            "issue_severity": "MEDIUM",
                            "issue_cwe": {"id": 89},
                        },
                    ]
                },
            )

            await source_code_agent.run_feature_tests()

            results = source_code_agent.report.test_results
            bandit_results = [r for r in results if "Bandit" in r.name]
            assert len(bandit_results) == 1
            assert bandit_results[0].verdict == TestVerdict.FAIL
            assert bandit_results[0].remediation is not None
