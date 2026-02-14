"""Tests for DependencyRiskAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.dependency_risk import DependencyRiskAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def dependency_risk_agent(target_config):
    """Create DependencyRiskAgent for testing."""
    return DependencyRiskAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestDependencyRiskAgent:
    """Tests for DependencyRiskAgent."""

    async def test_initialization(self, dependency_risk_agent, target_config):
        """Should initialize with correct config."""
        assert dependency_risk_agent.agent_name == "dependency_risk"
        assert dependency_risk_agent.target_url == target_config.url
        assert dependency_risk_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_finds_no_exposed_files(self, dependency_risk_agent):
        """Should detect when no manifest files are exposed."""
        # Mock all manifest files as 404
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await dependency_risk_agent.discover()

        assert len(discovery["exposed_manifests"]) == 0
        assert discovery["ecosystem_detected"] is None
        assert len(dependency_risk_agent.exposed_files) == 0

    @respx.mock
    async def test_discover_finds_package_json(self, dependency_risk_agent):
        """Should detect exposed package.json."""
        respx.get("https://example.com/package.json").mock(
            return_value=Response(
                200,
                json={
                    "name": "test-app",
                    "version": "1.0.0",
                    "dependencies": {"express": "^4.18.0"},
                },
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await dependency_risk_agent.discover()

        assert "package.json" in discovery["exposed_manifests"]
        assert discovery["ecosystem_detected"] == "npm"
        assert len(dependency_risk_agent.exposed_files) == 1
        assert dependency_risk_agent.exposed_files[0]["filename"] == "package.json"

    @respx.mock
    async def test_discover_finds_requirements_txt(self, dependency_risk_agent):
        """Should detect exposed requirements.txt."""
        respx.get("https://example.com/requirements.txt").mock(
            return_value=Response(200, text="Django==4.2.0\nrequests==2.28.0")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await dependency_risk_agent.discover()

        assert "requirements.txt" in discovery["exposed_manifests"]
        assert discovery["ecosystem_detected"] == "pip"

    @respx.mock
    async def test_discover_finds_multiple_files(self, dependency_risk_agent):
        """Should detect multiple exposed manifest files."""
        respx.get("https://example.com/package.json").mock(
            return_value=Response(200, json={"name": "app"})
        )
        respx.get("https://example.com/package-lock.json").mock(
            return_value=Response(200, json={"lockfileVersion": 2})
        )
        respx.get("https://example.com/go.mod").mock(
            return_value=Response(200, text="module example.com/app")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await dependency_risk_agent.discover()

        assert len(discovery["exposed_manifests"]) == 3
        assert "package.json" in discovery["exposed_manifests"]
        assert "package-lock.json" in discovery["exposed_manifests"]
        assert "go.mod" in discovery["exposed_manifests"]

    @respx.mock
    async def test_universal_tests_pass_no_exposure(self, dependency_risk_agent):
        """Should pass when no dependency files are exposed."""
        dependency_risk_agent.exposed_files = []

        await dependency_risk_agent.run_universal_tests()

        results = dependency_risk_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS
        assert "No dependency manifest files" in results[0].details

    @respx.mock
    async def test_universal_tests_warning_few_files(self, dependency_risk_agent):
        """Should warn when few files are exposed."""
        dependency_risk_agent.exposed_files = [
            {
                "filename": "package.json",
                "ecosystem": "npm",
                "url": "https://example.com/package.json",
                "size": 500,
            }
        ]

        await dependency_risk_agent.run_universal_tests()

        results = dependency_risk_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.WARNING
        assert "1 dependency file(s)" in results[0].details
        assert "package.json" in results[0].details

    @respx.mock
    async def test_universal_tests_fail_many_files(self, dependency_risk_agent):
        """Should fail when many files are exposed."""
        dependency_risk_agent.exposed_files = [
            {"filename": "package.json", "ecosystem": "npm", "url": "...", "size": 100},
            {
                "filename": "package-lock.json",
                "ecosystem": "npm",
                "url": "...",
                "size": 1000,
            },
            {"filename": "go.mod", "ecosystem": "go", "url": "...", "size": 50},
            {"filename": "go.sum", "ecosystem": "go", "url": "...", "size": 200},
        ]

        await dependency_risk_agent.run_universal_tests()

        results = dependency_risk_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.FAIL
        assert "4 dependency files exposed" in results[0].details
        assert results[0].metadata.get("severity") == "high"

    @respx.mock
    async def test_feature_tests_skipped_without_files(self, dependency_risk_agent):
        """Should skip feature tests when no files exposed."""
        dependency_risk_agent.exposed_files = []

        await dependency_risk_agent.run_feature_tests()

        # Should not add any results
        results = dependency_risk_agent.report.test_results
        assert len(results) == 0

    @respx.mock
    async def test_feature_tests_skips_osv_check(self, dependency_risk_agent):
        """Should skip OSV vulnerability checks (not implemented yet)."""
        dependency_risk_agent.exposed_files = [
            {"filename": "package.json", "ecosystem": "npm", "url": "...", "size": 100}
        ]

        await dependency_risk_agent.run_feature_tests()

        results = dependency_risk_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.SKIP
        assert "OSV.dev API check skipped" in results[0].details

    @respx.mock
    async def test_full_execution_flow(self, dependency_risk_agent):
        """Should execute full agent flow."""
        # Mock one exposed file
        respx.get("https://example.com/requirements.txt").mock(
            return_value=Response(200, text="Django==4.2.0")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        report = await dependency_risk_agent.execute()

        assert report.agent_name == "dependency_risk"
        assert report.summary["total"] >= 2  # Exposure test + OSV skip
        assert "exposed_manifests" in report.discovery_info

    @respx.mock
    async def test_handles_non_text_manifest_files(self, dependency_risk_agent):
        """Should handle binary/corrupted manifest files."""
        respx.get("https://example.com/package.json").mock(
            return_value=Response(200, content=b"\xff\xfe\x00\x00")
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await dependency_risk_agent.discover()

        # Should still count as exposed even if content is invalid
        assert "package.json" in discovery["exposed_manifests"]
