"""Tests for DataValidationAgent."""

import pytest
import respx
from httpx import Response
from horns_agents.agents.data_validation import DataValidationAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def data_validation_agent(target_config):
    """Create DataValidationAgent for testing."""
    return DataValidationAgent(
        target_config=target_config,
        browser_manager=None,
        ai_engine=None,
    )


@pytest.mark.asyncio
class TestDataValidationAgent:
    """Tests for DataValidationAgent."""

    async def test_initialization(self, data_validation_agent, target_config):
        """Should initialize with correct config."""
        assert data_validation_agent.agent_name == "data_validation"
        assert data_validation_agent.target_url == target_config.url
        assert data_validation_agent.REQUIRES_BROWSER is False

    @respx.mock
    async def test_discover_scans_endpoints(self, data_validation_agent):
        """Should scan common API endpoints."""
        # Mock API responses
        respx.get("https://example.com/api").mock(
            return_value=Response(200, json={"status": "ok", "version": "1.0"})
        )
        respx.get("https://example.com/api/v1").mock(
            return_value=Response(200, json={"data": []})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await data_validation_agent.discover()

        assert discovery["endpoints_scanned"] == 2
        assert discovery["responses_captured"] == 2
        assert "pii_detected" in discovery

    @respx.mock
    async def test_discover_detects_pii_ssn(self, data_validation_agent):
        """Should detect SSN in responses."""
        # Mock response with SSN
        respx.get("https://example.com/api").mock(
            return_value=Response(
                200, json={"user": {"name": "Test", "ssn": "123-45-6789"}}
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await data_validation_agent.discover()

        assert "ssn" in discovery["pii_detected"]
        assert discovery["pii_detected"]["ssn"] >= 1

    @respx.mock
    async def test_discover_detects_pii_email(self, data_validation_agent):
        """Should detect email addresses in responses."""
        # Mock response with emails
        respx.get("https://example.com/api/users").mock(
            return_value=Response(
                200,
                json={
                    "users": [
                        {"name": "User1", "email": "user1@example.com"},
                        {"name": "User2", "email": "user2@test.org"},
                    ]
                },
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await data_validation_agent.discover()

        assert "email" in discovery["pii_detected"]
        assert discovery["pii_detected"]["email"] == 2

    @respx.mock
    async def test_discover_detects_pii_credit_card(self, data_validation_agent):
        """Should detect credit card numbers."""
        # Mock response with credit card
        respx.get("https://example.com/api").mock(
            return_value=Response(
                200, json={"payment": {"card": "4532-1234-5678-9010"}}
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await data_validation_agent.discover()

        assert "credit_card" in discovery["pii_detected"]

    @respx.mock
    async def test_discover_detects_pii_phone(self, data_validation_agent):
        """Should detect phone numbers."""
        # Mock response with phone number
        respx.get("https://example.com/api").mock(
            return_value=Response(
                200, json={"contact": {"phone": "555-123-4567"}}
            )
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        discovery = await data_validation_agent.discover()

        assert "phone" in discovery["pii_detected"]

    @respx.mock
    async def test_pii_exposure_pass_when_no_pii(self, data_validation_agent):
        """Should pass when no PII detected."""
        data_validation_agent.pii_found = {}

        await data_validation_agent.run_universal_tests()

        pii_test = next(
            (r for r in data_validation_agent.report.test_results if "PII" in r.name),
            None,
        )
        assert pii_test is not None
        assert pii_test.verdict == TestVerdict.PASS
        assert "No PII detected" in pii_test.details

    @respx.mock
    async def test_pii_exposure_fail_when_pii_found(self, data_validation_agent):
        """Should fail when PII is detected."""
        data_validation_agent.pii_found = {
            "ssn": 2,
            "email": 5,
            "credit_card": 1,
        }

        await data_validation_agent.run_universal_tests()

        pii_test = next(
            (r for r in data_validation_agent.report.test_results if "PII" in r.name),
            None,
        )
        assert pii_test is not None
        assert pii_test.verdict == TestVerdict.FAIL
        assert "2 ssn" in pii_test.details
        assert "5 email" in pii_test.details
        assert pii_test.metadata.get("severity") == "high"

    @respx.mock
    async def test_json_validity_skip_when_no_responses(self, data_validation_agent):
        """Should skip JSON validation when no responses captured."""
        data_validation_agent.report.discovery_info = {"responses_captured": 0}

        await data_validation_agent.run_universal_tests()

        json_test = next(
            (
                r
                for r in data_validation_agent.report.test_results
                if "JSON" in r.name
            ),
            None,
        )
        assert json_test is not None
        assert json_test.verdict == TestVerdict.SKIP

    @respx.mock
    async def test_json_validity_pass_with_valid_responses(
        self, data_validation_agent
    ):
        """Should pass when valid JSON responses captured."""
        data_validation_agent.report.discovery_info = {"responses_captured": 5}

        await data_validation_agent.run_universal_tests()

        json_test = next(
            (
                r
                for r in data_validation_agent.report.test_results
                if "JSON" in r.name
            ),
            None,
        )
        assert json_test is not None
        assert json_test.verdict == TestVerdict.PASS
        assert "5 valid" in json_test.details

    @respx.mock
    async def test_data_completeness_pass(self, data_validation_agent):
        """Should pass when data is mostly complete."""
        data_validation_agent.api_responses = [
            {"endpoint": "/api", "data": {"field1": "value1", "field2": "value2"}},
            {
                "endpoint": "/api/v1",
                "data": {"field3": "value3", "field4": "value4"},
            },
        ]

        await data_validation_agent.run_feature_tests()

        completeness_test = next(
            (
                r
                for r in data_validation_agent.report.test_results
                if "Completeness" in r.name
            ),
            None,
        )
        assert completeness_test is not None
        assert completeness_test.verdict == TestVerdict.PASS

    @respx.mock
    async def test_data_completeness_warning_with_some_empty_fields(
        self, data_validation_agent
    ):
        """Should warn when some fields are empty."""
        data_validation_agent.api_responses = [
            {
                "endpoint": "/api",
                "data": {
                    "field1": "value1",
                    "field2": None,
                    "field3": "value3",
                    "field4": "",
                    "field5": "value5",
                },
            }
        ]

        await data_validation_agent.run_feature_tests()

        completeness_test = next(
            (
                r
                for r in data_validation_agent.report.test_results
                if "Completeness" in r.name
            ),
            None,
        )
        assert completeness_test is not None
        assert completeness_test.verdict == TestVerdict.WARNING

    @respx.mock
    async def test_data_completeness_fail_with_many_empty_fields(
        self, data_validation_agent
    ):
        """Should fail when many fields are empty."""
        data_validation_agent.api_responses = [
            {
                "endpoint": "/api",
                "data": {
                    "field1": None,
                    "field2": None,
                    "field3": "",
                    "field4": "",
                    "field5": "value",
                },
            }
        ]

        await data_validation_agent.run_feature_tests()

        completeness_test = next(
            (
                r
                for r in data_validation_agent.report.test_results
                if "Completeness" in r.name
            ),
            None,
        )
        assert completeness_test is not None
        assert completeness_test.verdict == TestVerdict.FAIL

    @respx.mock
    async def test_full_execution_flow(self, data_validation_agent):
        """Should execute full agent flow."""
        # Mock responses
        respx.get("https://example.com/api").mock(
            return_value=Response(200, json={"status": "ok"})
        )
        respx.get(url__regex=r".*").mock(return_value=Response(404))

        report = await data_validation_agent.execute()

        assert report.agent_name == "data_validation"
        assert report.summary["total"] >= 2  # At least PII + JSON tests
        assert "pii_detected" in report.discovery_info
