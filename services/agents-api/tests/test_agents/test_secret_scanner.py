"""Tests for SecretScannerAgent."""

import pytest
from unittest.mock import patch
from horns_agents.agents.secret_scanner import SecretScannerAgent
from horns_agents.core.base_agent import TestVerdict
from horns_agents.core.tool_runner import ToolResult


@pytest.fixture
def secret_scanner_agent(path_config):
    """Create SecretScannerAgent for testing."""
    return SecretScannerAgent(
        target_config=path_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestSecretScannerAgent:
    """Tests for SecretScannerAgent."""

    async def test_initialization(self, secret_scanner_agent, path_config):
        """Should initialize with correct config."""
        assert secret_scanner_agent.agent_name == "secret_scanner"
        assert secret_scanner_agent.target_path == str(path_config.path)
        assert secret_scanner_agent.REQUIRES_FILESYSTEM is True

    async def test_discover_detects_git_repo(self, secret_scanner_agent, temp_git_repo):
        """Should detect if target is a git repository."""
        secret_scanner_agent.target_path = str(temp_git_repo)

        discovery = await secret_scanner_agent.discover()

        assert discovery["is_git_repo"] is True
        assert "tools_available" in discovery

    async def test_discover_non_git_repo(self, secret_scanner_agent, temp_source_dir):
        """Should detect when target is not a git repository."""
        secret_scanner_agent.target_path = str(temp_source_dir)

        discovery = await secret_scanner_agent.discover()

        assert discovery["is_git_repo"] is False

    async def test_detect_secrets_pass(self, secret_scanner_agent):
        """Should pass when no secrets detected."""
        secret_scanner_agent.tools_available = {"detect-secrets": True}

        with patch("horns_agents.agents.secret_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="detect-secrets",
                is_available=True,
                exit_code=0,
                stdout="No secrets detected",
            )

            await secret_scanner_agent.run_universal_tests()

            results = secret_scanner_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict == TestVerdict.PASS

    async def test_detect_secrets_fail(self, secret_scanner_agent):
        """Should fail when secrets detected."""
        secret_scanner_agent.tools_available = {"detect-secrets": True}

        with patch("horns_agents.agents.secret_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="detect-secrets",
                is_available=True,
                exit_code=0,
                stdout="Found potential secrets in app.py",
            )

            await secret_scanner_agent.run_universal_tests()

            results = secret_scanner_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict == TestVerdict.FAIL
            assert results[0].remediation is not None
            assert results[0].remediation.severity.value == "critical"
            assert "CWE-798" in results[0].remediation.cwe_id

    async def test_gitleaks_skip_when_not_git_repo(self, secret_scanner_agent):
        """Should skip gitleaks when not a git repository."""
        secret_scanner_agent.is_git_repo = False
        secret_scanner_agent.tools_available = {"gitleaks": True}

        await secret_scanner_agent.run_feature_tests()

        results = secret_scanner_agent.report.test_results
        gitleaks_results = [r for r in results if "Gitleaks" in r.name]
        assert len(gitleaks_results) == 1
        assert gitleaks_results[0].verdict == TestVerdict.SKIP

    async def test_gitleaks_pass(self, secret_scanner_agent):
        """Should pass when no secrets in git history."""
        secret_scanner_agent.is_git_repo = True
        secret_scanner_agent.tools_available = {"gitleaks": True}

        with patch("horns_agents.agents.secret_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="gitleaks",
                is_available=True,
                exit_code=0,
                parsed_json=[],
            )

            await secret_scanner_agent.run_feature_tests()

            results = secret_scanner_agent.report.test_results
            gitleaks_results = [r for r in results if "Gitleaks" in r.name]
            assert len(gitleaks_results) == 1
            assert gitleaks_results[0].verdict == TestVerdict.PASS

    async def test_gitleaks_fail_with_secrets(self, secret_scanner_agent):
        """Should fail when secrets found in git history."""
        secret_scanner_agent.is_git_repo = True
        secret_scanner_agent.tools_available = {"gitleaks": True}

        with patch("horns_agents.agents.secret_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="gitleaks",
                is_available=True,
                exit_code=1,
                parsed_json=[
                    {"RuleID": "aws-access-key"},
                    {"RuleID": "generic-api-key"},
                ],
            )

            await secret_scanner_agent.run_feature_tests()

            results = secret_scanner_agent.report.test_results
            gitleaks_results = [r for r in results if "Gitleaks" in r.name]
            assert len(gitleaks_results) == 1
            assert gitleaks_results[0].verdict == TestVerdict.FAIL
            assert gitleaks_results[0].remediation is not None
            assert gitleaks_results[0].remediation.severity.value == "critical"
