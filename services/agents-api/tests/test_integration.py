"""Integration tests for end-to-end workflows.

Tests the complete flow from scheduler through agent execution to report generation.
"""

import pytest
import respx
from httpx import Response
from pathlib import Path
from horns_agents.core.config import HornsConfig
from horns_agents.core.scheduler import AgentScheduler
from horns_agents.core.reporter import Reporter
from horns_agents.agents.api_contract import APIContractAgent


@pytest.mark.asyncio
class TestEndToEndHTTPAgentFlow:
    """Test complete flow with HTTP agent."""

    @respx.mock
    async def test_full_scan_with_api_contract_agent(self, tmp_path):
        """Should execute full scan flow: config -> scheduler -> agent -> report."""
        # Setup: Mock HTTP responses
        respx.get("https://api.example.com").mock(
            return_value=Response(
                200,
                json={"status": "ok"},
                headers={"content-type": "application/json"}
            )
        )

        respx.get("https://api.example.com/openapi.json").mock(
            return_value=Response(
                200,
                json={
                    "openapi": "3.0.0",
                    "info": {"title": "Test API", "version": "1.0"},
                    "paths": {}
                }
            )
        )

        # Step 1: Create configuration
        config = HornsConfig()

        # Step 2: Create scheduler
        scheduler = AgentScheduler(config, target_url="https://api.example.com")

        # Step 3: Execute agents
        reports = await scheduler.execute_agents([APIContractAgent])

        # Step 4: Verify report structure
        assert len(reports) == 1
        report = reports[0]

        assert report.agent_name == "api_contract"
        assert report.target_url == "https://api.example.com"
        assert report.summary["total"] > 0
        assert report.end_time is not None

        # Step 5: Generate report files
        reporter = Reporter(output_dir=str(tmp_path))

        # JSON report
        json_path = reporter.generate(reports, format="json", filename="integration_test")
        assert json_path.exists()
        assert json_path.suffix == ".json"

        # Markdown report
        md_path = reporter.generate(reports, format="markdown", filename="integration_test")
        assert md_path.exists()
        assert md_path.suffix == ".md"

        # HTML report
        html_path = reporter.generate(reports, format="html", filename="integration_test")
        assert html_path.exists()
        assert html_path.suffix == ".html"

        # Step 6: Verify report contents
        import json
        with open(json_path) as f:
            json_data = json.load(f)

        assert "reports" in json_data
        assert "summary" in json_data
        assert len(json_data["reports"]) == 1
        assert json_data["reports"][0]["agent_name"] == "api_contract"

        # Verify test results include remediation field
        test_results = json_data["reports"][0]["test_results"]
        assert len(test_results) > 0
        for result in test_results:
            assert "name" in result
            assert "verdict" in result
            assert "remediation" in result  # Should be present (None or dict)

    @respx.mock
    async def test_remediation_in_report_output(self, tmp_path):
        """Should include remediation data in all report formats."""
        from horns_agents.core.base_agent import AgentReport, TestResult, TestVerdict, Remediation, SeverityLevel

        # Create report with remediation
        report = AgentReport(agent_name="test", target_url="https://example.com")

        remediation = Remediation(
            description="Enable HTTPS",
            severity=SeverityLevel.HIGH,
            effort="low",
            cwe_id="CWE-319",
            fix_snippet="RewriteEngine On",
            references=["https://example.com/docs"]
        )

        report.add_result(TestResult(
            name="Security Test",
            verdict=TestVerdict.FAIL,
            details="Not using HTTPS",
            remediation=remediation
        ))

        report.finalize()

        # Generate reports
        reporter = Reporter(output_dir=str(tmp_path))

        # JSON should have full remediation data
        json_path = reporter.generate([report], format="json", filename="remediation_test")
        import json
        with open(json_path) as f:
            json_data = json.load(f)

        test_result = json_data["reports"][0]["test_results"][0]
        assert test_result["remediation"] is not None
        assert test_result["remediation"]["description"] == "Enable HTTPS"
        assert test_result["remediation"]["severity"] == "high"
        assert test_result["remediation"]["cwe_id"] == "CWE-319"
        assert test_result["remediation"]["fix_snippet"] == "RewriteEngine On"

        # Markdown should include remediation
        md_path = reporter.generate([report], format="markdown", filename="remediation_test")
        md_content = md_path.read_text()
        assert "Remediation" in md_content
        assert "Enable HTTPS" in md_content
        assert "CWE-319" in md_content

        # HTML should include remediation
        html_path = reporter.generate([report], format="html", filename="remediation_test")
        html_content = html_path.read_text()
        assert "Enable HTTPS" in html_content


@pytest.mark.asyncio
class TestMultiAgentExecution:
    """Test executing multiple agents in a single scan."""

    @respx.mock
    async def test_parallel_http_agents(self):
        """Should execute multiple HTTP agents in parallel."""
        # Mock HTTP responses
        respx.get("https://api.example.com").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get("https://api.example.com/openapi.json").mock(
            return_value=Response(200, json={
                "openapi": "3.0.0",
                "info": {"title": "Test", "version": "1.0"},
                "paths": {}
            })
        )

        config = HornsConfig()
        scheduler = AgentScheduler(config, target_url="https://api.example.com")

        # Execute multiple HTTP agents
        from horns_agents.agents.api_contract import APIContractAgent
        from horns_agents.agents.data_validation import DataValidationAgent

        reports = await scheduler.execute_agents([
            APIContractAgent,
            DataValidationAgent,
        ])

        # Should have reports from both agents
        assert len(reports) == 2
        agent_names = [r.agent_name for r in reports]
        assert "api_contract" in agent_names
        assert "data_validation" in agent_names


@pytest.mark.asyncio
class TestPathBasedScanning:
    """Test path-based (local) scanning workflow."""

    async def test_path_scan_with_source_code_agent(self, temp_source_dir):
        """Should scan local directory with source code agent."""
        from horns_agents.agents.source_code import SourceCodeAgent
        from horns_agents.core.config import TargetConfig

        # Create path-based config
        config = HornsConfig()
        path_config = config.get_path_config(str(temp_source_dir))

        # Verify it's a path config
        assert path_config.target_type.value == "path"
        assert path_config.path == str(temp_source_dir)
        assert path_config.is_remote is False

        # Execute agent
        agent = SourceCodeAgent(
            target_config=path_config,
            browser_manager=None,
            ai_engine=None
        )

        report = await agent.execute()

        # Verify discovery
        assert "languages" in report.discovery_info
        assert "tools_available" in report.discovery_info

        # Verify tests ran
        assert report.summary["total"] > 0


@pytest.mark.asyncio
class TestReportSerialization:
    """Test report serialization and deserialization."""

    async def test_json_serialization_with_all_fields(self, tmp_path):
        """Should serialize all report fields to JSON correctly."""
        from horns_agents.core.base_agent import AgentReport, TestResult, TestVerdict, Remediation, SeverityLevel

        # Create comprehensive report
        report = AgentReport(
            agent_name="integration_test",
            target_url="https://example.com",
            target_path="/path/to/source"
        )

        # Add test with full remediation
        remediation = Remediation(
            description="Fix the issue",
            severity=SeverityLevel.CRITICAL,
            effort="high",
            is_auto_fixable=True,
            cwe_id="CWE-123",
            owasp_ref="A01:2021",
            fix_snippet="# Fix code here",
            references=["https://ref1.com", "https://ref2.com"]
        )

        report.add_result(TestResult(
            name="Comprehensive Test",
            verdict=TestVerdict.FAIL,
            details="Detailed failure info",
            remediation=remediation,
            metadata={"custom": "value"}
        ))

        report.discovery_info = {"discovered": "data"}
        report.ai_analysis = "AI analysis text"
        report.finalize()

        # Serialize
        reporter = Reporter(output_dir=str(tmp_path))
        json_path = reporter.generate([report], format="json", filename="full_test")

        # Deserialize and verify
        import json
        with open(json_path) as f:
            data = json.load(f)

        report_data = data["reports"][0]

        # Verify all fields
        assert report_data["agent_name"] == "integration_test"
        assert report_data["target_url"] == "https://example.com"
        assert report_data["discovery_info"] == {"discovered": "data"}
        assert report_data["ai_analysis"] == "AI analysis text"
        assert "summary" in report_data
        assert report_data["summary"]["total"] == 1

        # Verify test result
        test = report_data["test_results"][0]
        assert test["name"] == "Comprehensive Test"
        assert test["verdict"] == "fail"
        assert test["details"] == "Detailed failure info"
        assert test["metadata"]["custom"] == "value"

        # Verify remediation
        rem = test["remediation"]
        assert rem is not None
        assert rem["description"] == "Fix the issue"
        assert rem["severity"] == "critical"
        assert rem["effort"] == "high"
        assert rem["is_auto_fixable"] is True
        assert rem["cwe_id"] == "CWE-123"
        assert rem["owasp_ref"] == "A01:2021"
        assert rem["fix_snippet"] == "# Fix code here"
        assert rem["references"] == ["https://ref1.com", "https://ref2.com"]


@pytest.mark.asyncio
class TestErrorHandling:
    """Test error handling in integration scenarios."""

    @respx.mock
    async def test_http_error_handling(self):
        """Should handle HTTP errors gracefully."""
        # Mock 500 error
        respx.get("https://api.example.com").mock(
            return_value=Response(500, text="Internal Server Error")
        )

        config = HornsConfig()
        scheduler = AgentScheduler(config, target_url="https://api.example.com")

        from horns_agents.agents.api_contract import APIContractAgent

        # Should not crash
        reports = await scheduler.execute_agents([APIContractAgent])

        assert len(reports) == 1
        # Should have some test results (even if skipped/failed)
        assert reports[0].summary["total"] >= 0

    async def test_nonexistent_path_handling(self):
        """Should handle nonexistent paths gracefully."""
        from horns_agents.agents.source_code import SourceCodeAgent
        from horns_agents.core.config import TargetConfig

        config = TargetConfig.from_path("/nonexistent/path/that/does/not/exist")

        agent = SourceCodeAgent(
            target_config=config,
            browser_manager=None,
            ai_engine=None
        )

        # Should not crash
        report = await agent.execute()

        # Should have error in discovery
        assert "error" in report.discovery_info or report.discovery_info.get("file_count") == 0
