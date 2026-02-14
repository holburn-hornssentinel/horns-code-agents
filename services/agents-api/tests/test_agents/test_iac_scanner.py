"""Tests for IaCScannerAgent."""

import pytest
from unittest.mock import patch
from horns_agents.agents.iac_scanner import IaCScannerAgent
from horns_agents.core.base_agent import TestVerdict
from horns_agents.core.tool_runner import ToolResult


@pytest.fixture
def iac_scanner_agent(path_config):
    """Create IaCScannerAgent for testing."""
    return IaCScannerAgent(
        target_config=path_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestIaCScannerAgent:
    """Tests for IaCScannerAgent."""

    async def test_initialization(self, iac_scanner_agent, path_config):
        """Should initialize with correct config."""
        assert iac_scanner_agent.agent_name == "iac_scanner"
        assert iac_scanner_agent.target_path == str(path_config.path)
        assert iac_scanner_agent.REQUIRES_FILESYSTEM is True

    async def test_discover_detects_terraform(self, iac_scanner_agent, temp_iac_dir):
        """Should detect Terraform files."""
        iac_scanner_agent.target_path = str(temp_iac_dir)

        discovery = await iac_scanner_agent.discover()

        assert "frameworks" in discovery
        assert "terraform" in discovery["frameworks"]
        assert discovery["frameworks"]["terraform"] > 0

    async def test_discover_detects_docker(self, iac_scanner_agent, temp_iac_dir):
        """Should detect Docker files."""
        iac_scanner_agent.target_path = str(temp_iac_dir)

        discovery = await iac_scanner_agent.discover()

        assert "docker" in discovery["frameworks"]
        assert discovery["frameworks"]["docker"] > 0

    async def test_discover_detects_kubernetes(self, iac_scanner_agent, temp_iac_dir):
        """Should detect Kubernetes manifests."""
        iac_scanner_agent.target_path = str(temp_iac_dir)

        discovery = await iac_scanner_agent.discover()

        assert "kubernetes" in discovery["frameworks"]

    async def test_checkov_skip_when_not_available(self, iac_scanner_agent):
        """Should skip when Checkov not installed."""
        iac_scanner_agent.tools_available = {"checkov": False}

        await iac_scanner_agent.run_universal_tests()

        results = iac_scanner_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP

    async def test_checkov_skip_when_no_iac_files(self, iac_scanner_agent):
        """Should skip when no IaC files detected."""
        iac_scanner_agent.tools_available = {"checkov": True}
        iac_scanner_agent.frameworks = {}

        await iac_scanner_agent.run_universal_tests()

        results = iac_scanner_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP

    async def test_checkov_pass(self, iac_scanner_agent):
        """Should pass when all checks pass."""
        iac_scanner_agent.tools_available = {"checkov": True}
        iac_scanner_agent.frameworks = {"terraform": ["/path/to/main.tf"]}

        with patch("horns_agents.agents.iac_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="checkov",
                is_available=True,
                exit_code=0,
                parsed_json={
                    "summary": {
                        "passed": 10,
                        "failed": 0,
                        "skipped": 0,
                    },
                },
            )

            await iac_scanner_agent.run_universal_tests()

            results = iac_scanner_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict == TestVerdict.PASS

    async def test_checkov_fail_with_high_severity(self, iac_scanner_agent):
        """Should fail when high-severity issues found."""
        iac_scanner_agent.tools_available = {"checkov": True}
        iac_scanner_agent.frameworks = {"terraform": ["/path/to/main.tf"]}

        with patch("horns_agents.agents.iac_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="checkov",
                is_available=True,
                exit_code=1,
                parsed_json={
                    "summary": {
                        "passed": 5,
                        "failed": 3,
                        "skipped": 1,
                    },
                    "results": {
                        "failed_checks": [
                            {"severity": "HIGH", "check_id": "CKV_AWS_1"},
                            {"severity": "HIGH", "check_id": "CKV_AWS_2"},
                            {"severity": "MEDIUM", "check_id": "CKV_AWS_3"},
                        ],
                    },
                },
            )

            await iac_scanner_agent.run_universal_tests()

            results = iac_scanner_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict == TestVerdict.FAIL
            assert results[0].remediation is not None
            assert results[0].remediation.severity.value in ["critical", "high"]

    async def test_checkov_warning_with_medium_severity(self, iac_scanner_agent):
        """Should warn when only medium/low severity issues found."""
        iac_scanner_agent.tools_available = {"checkov": True}
        iac_scanner_agent.frameworks = {"docker": ["/path/to/Dockerfile"]}

        with patch("horns_agents.agents.iac_scanner.agent.run_tool") as mock_run:
            mock_run.return_value = ToolResult(
                tool_name="checkov",
                is_available=True,
                exit_code=1,
                parsed_json={
                    "summary": {
                        "passed": 8,
                        "failed": 2,
                        "skipped": 0,
                    },
                    "results": {
                        "failed_checks": [
                            {"severity": "MEDIUM", "check_id": "CKV_DOCKER_1"},
                            {"severity": "LOW", "check_id": "CKV_DOCKER_2"},
                        ],
                    },
                },
            )

            await iac_scanner_agent.run_universal_tests()

            results = iac_scanner_agent.report.test_results
            assert len(results) == 1
            assert results[0].verdict == TestVerdict.WARNING
