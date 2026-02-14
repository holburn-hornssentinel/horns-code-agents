"""Tests for DriftDetectorAgent."""

import pytest
import respx
import json
from httpx import Response
from pathlib import Path
from horns_agents.agents.drift_detector import DriftDetectorAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def drift_detector_agent(target_config, tmp_path):
    """Create DriftDetectorAgent for testing."""
    # Override baseline directory
    agent = DriftDetectorAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )
    agent.BASELINE_DIR = tmp_path / "baselines"
    return agent


@pytest.mark.asyncio
class TestDriftDetectorAgent:
    """Tests for DriftDetectorAgent."""

    async def test_initialization(self, drift_detector_agent, target_config):
        """Should initialize with correct config."""
        assert drift_detector_agent.agent_name == "drift_detector"
        assert drift_detector_agent.target_url == target_config.url
        assert drift_detector_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_creates_snapshot(self, drift_detector_agent):
        """Should create current snapshot."""
        respx.get("https://example.com").mock(
            return_value=Response(
                200,
                json={"status": "ok"},
                headers={"content-type": "application/json"},
            )
        )

        discovery = await drift_detector_agent.discover()

        assert "baseline_exists" in discovery
        assert "status_code" in discovery
        assert discovery["status_code"] == 200
        assert len(drift_detector_agent.current_snapshot) > 0

    @respx.mock
    async def test_discover_detects_no_baseline(self, drift_detector_agent):
        """Should detect when no baseline exists."""
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        discovery = await drift_detector_agent.discover()

        assert discovery["baseline_exists"] is False
        assert drift_detector_agent.baseline_snapshot is None

    @respx.mock
    async def test_discover_loads_existing_baseline(self, drift_detector_agent, tmp_path):
        """Should load existing baseline."""
        # Create baseline file
        baseline_data = {
            "url": "https://example.com",
            "status_code": 200,
            "headers": {"content-type": "application/json"},
        }
        baseline_path = drift_detector_agent._get_baseline_path()
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        with open(baseline_path, "w") as f:
            json.dump(baseline_data, f)

        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        discovery = await drift_detector_agent.discover()

        assert discovery["baseline_exists"] is True
        assert drift_detector_agent.baseline_snapshot == baseline_data

    @respx.mock
    async def test_universal_tests_creates_baseline_if_missing(
        self, drift_detector_agent
    ):
        """Should create baseline when none exists."""
        drift_detector_agent.baseline_snapshot = None
        drift_detector_agent.current_snapshot = {
            "url": "https://example.com",
            "status_code": 200,
        }

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS
        assert "Created new baseline" in results[0].details

    @respx.mock
    async def test_universal_tests_pass_no_drift(self, drift_detector_agent):
        """Should pass when no drift detected."""
        # Identical baseline and current
        snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {"content-type": "application/json"},
        }
        drift_detector_agent.baseline_snapshot = snapshot.copy()
        drift_detector_agent.current_snapshot = snapshot.copy()

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "No Drift" in r.name), None)
        assert drift_test is not None
        assert drift_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_detects_status_code_drift(self, drift_detector_agent):
        """Should detect status code changes."""
        drift_detector_agent.baseline_snapshot = {"status_code": 200}
        drift_detector_agent.current_snapshot = {"status_code": 500}

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "Drift Detected" in r.name), None)
        assert drift_test is not None
        assert drift_test.verdict in [TestVerdict.WARNING, TestVerdict.FAIL]
        assert "Status code changed" in str(drift_test.metadata.get("drifts", []))

    @respx.mock
    async def test_detects_content_type_drift(self, drift_detector_agent):
        """Should detect content type changes."""
        drift_detector_agent.baseline_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {},
        }
        drift_detector_agent.current_snapshot = {
            "status_code": 200,
            "content_type": "text/html",
            "response_time_ms": 100,
            "headers": {},
        }

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "Drift Detected" in r.name), None)
        assert drift_test is not None
        assert "Content-Type changed" in str(drift_test.metadata.get("drifts", []))

    @respx.mock
    async def test_detects_response_time_degradation(self, drift_detector_agent):
        """Should detect significant response time increases."""
        drift_detector_agent.baseline_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {},
        }
        drift_detector_agent.current_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 200,  # 100% increase (> 50% threshold)
            "headers": {},
        }

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "Drift Detected" in r.name), None)
        assert drift_test is not None
        assert "Response time degraded" in str(drift_test.metadata.get("drifts", []))

    @respx.mock
    async def test_detects_removed_security_headers(self, drift_detector_agent):
        """Should detect when security headers are removed."""
        drift_detector_agent.baseline_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {
                "strict-transport-security": "max-age=31536000",
                "x-frame-options": "DENY",
            },
        }
        drift_detector_agent.current_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {},  # Security headers removed
        }

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "Drift Detected" in r.name), None)
        assert drift_test is not None
        assert "Security headers removed" in str(drift_test.metadata.get("drifts", []))

    @respx.mock
    async def test_warning_for_few_drifts(self, drift_detector_agent):
        """Should warn when few drifts detected."""
        drift_detector_agent.baseline_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {},
        }
        drift_detector_agent.current_snapshot = {
            "status_code": 500,  # Only one drift
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {},
        }

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "Drift Detected" in r.name), None)
        assert drift_test is not None
        assert drift_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_fail_for_many_drifts(self, drift_detector_agent):
        """Should fail when many drifts detected."""
        drift_detector_agent.baseline_snapshot = {
            "status_code": 200,
            "content_type": "application/json",
            "response_time_ms": 100,
            "headers": {"strict-transport-security": "max-age=31536000"},
        }
        drift_detector_agent.current_snapshot = {
            "status_code": 500,  # Drift 1
            "content_type": "text/html",  # Drift 2
            "response_time_ms": 200,  # Drift 3 (100% increase)
            "headers": {},  # Drift 4 (security header removed)
        }

        await drift_detector_agent.run_universal_tests()

        results = drift_detector_agent.report.test_results
        drift_test = next((r for r in results if "Drift Detected" in r.name), None)
        assert drift_test is not None
        assert drift_test.verdict == TestVerdict.FAIL

    @respx.mock
    async def test_full_execution_flow(self, drift_detector_agent):
        """Should execute full agent flow."""
        respx.get("https://example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )

        report = await drift_detector_agent.execute()

        assert report.agent_name == "drift_detector"
        assert report.summary["total"] >= 1
        assert "baseline_exists" in report.discovery_info
