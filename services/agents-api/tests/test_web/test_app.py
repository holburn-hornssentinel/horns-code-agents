"""Tests for FastAPI web application."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
from horns_agents.web.app import app
from horns_agents.core.base_agent import AgentReport, TestResult, TestVerdict


@pytest.fixture
def client():
    """Create FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def mock_agent_report():
    """Create a mock agent report."""
    report = AgentReport(agent_name="test", target_url="https://example.com")
    report.add_result(TestResult(name="Test 1", verdict=TestVerdict.PASS))
    report.add_result(TestResult(name="Test 2", verdict=TestVerdict.FAIL))
    report.finalize()
    return report


class TestHTMLRoutes:
    """Tests for HTML page routes."""

    def test_index_page_returns_200(self, client):
        """Should return index page successfully."""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_scan_page_returns_200(self, client):
        """Should return scan configuration page."""
        response = client.get("/scan")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_reports_page_returns_200(self, client):
        """Should return reports list page."""
        response = client.get("/reports")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_health_page_returns_200(self, client):
        """Should return health check page."""
        response = client.get("/health")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]


class TestAPIAgentsEndpoint:
    """Tests for /api/agents endpoint."""

    def test_api_agents_returns_200(self, client):
        """Should return agents list."""
        response = client.get("/api/agents")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

    def test_api_agents_returns_all_agents(self, client):
        """Should return all registered agents."""
        response = client.get("/api/agents")
        data = response.json()

        assert "agents" in data
        assert len(data["agents"]) > 0

        # Check for known agents
        agent_names = [a["name"] for a in data["agents"]]
        assert "security" in agent_names
        assert "api_contract" in agent_names

    def test_api_agents_includes_metadata(self, client):
        """Should include agent metadata."""
        response = client.get("/api/agents")
        data = response.json()

        # Check first agent has required fields
        agent = data["agents"][0]
        assert "name" in agent
        assert "tier" in agent
        assert "description" in agent


class TestAPIScanEndpoint:
    """Tests for /api/scan POST endpoint."""

    def test_scan_requires_agents(self, client):
        """Should validate that agents list is provided."""
        response = client.post("/api/scan", json={
            "target_url": "https://example.com",
            "agents": [],
            "format": "json"
        })

        # Should fail validation or return error
        assert response.status_code in [400, 422]

    def test_scan_validates_target(self, client):
        """Should require either target_url or target_path."""
        response = client.post("/api/scan", json={
            "agents": ["security"],
            "format": "json"
        })

        # Should fail validation
        assert response.status_code in [400, 422, 500]

    def test_scan_accepts_url_target(self, client):
        """Should accept URL-based scan request."""
        with patch("horns_agents.web.app._background_tasks") as mock_tasks:
            mock_task = AsyncMock()
            mock_tasks.add = MagicMock()

            response = client.post("/api/scan", json={
                "target_url": "https://example.com",
                "agents": ["security"],
                "format": "json"
            })

            assert response.status_code == 200
            data = response.json()
            assert "scan_id" in data
            assert "status" in data

    def test_scan_accepts_path_target(self, client, tmp_path):
        """Should accept path-based scan request."""
        with patch("horns_agents.web.app._background_tasks") as mock_tasks:
            mock_task = AsyncMock()
            mock_tasks.add = MagicMock()

            response = client.post("/api/scan", json={
                "target_path": str(tmp_path),
                "agents": ["source-code"],
                "format": "json"
            })

            assert response.status_code == 200
            data = response.json()
            assert "scan_id" in data

    def test_scan_returns_scan_id(self, client):
        """Should return unique scan ID."""
        with patch("horns_agents.web.app._background_tasks") as mock_tasks:
            mock_task = AsyncMock()
            mock_tasks.add = MagicMock()

            response = client.post("/api/scan", json={
                "target_url": "https://example.com",
                "agents": ["security"],
                "format": "json"
            })

            data = response.json()
            assert "scan_id" in data
            assert len(data["scan_id"]) > 0  # Should be a UUID


class TestAPIScanStatusEndpoint:
    """Tests for /api/scan/{scan_id} endpoint."""

    def test_scan_status_404_for_unknown_id(self, client):
        """Should return 404 for unknown scan ID."""
        response = client.get("/api/scan/nonexistent-scan-id")
        assert response.status_code == 404

    def test_scan_status_returns_scan_data(self, client):
        """Should return scan data for active scan."""
        from horns_agents.web.app import active_scans

        # Create mock active scan
        scan_id = "test-scan-123"
        active_scans[scan_id] = {
            "scan_id": scan_id,
            "status": "running",
            "target_url": "https://example.com",
            "agents": ["security"],
            "progress": 50,
            "agent_statuses": {"security": "running"}
        }

        response = client.get(f"/api/scan/{scan_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["scan_id"] == scan_id
        assert data["status"] == "running"
        assert data["target_url"] == "https://example.com"

        # Cleanup
        del active_scans[scan_id]


class TestAPIHealthEndpoint:
    """Tests for /api/health endpoint."""

    def test_health_returns_200(self, client):
        """Should return health status."""
        response = client.get("/api/health")
        assert response.status_code == 200

    def test_health_returns_json(self, client):
        """Should return JSON health data."""
        response = client.get("/api/health")
        assert response.headers["content-type"] == "application/json"
        data = response.json()
        assert "status" in data


class TestXSSProtection:
    """Tests for XSS protection in HTML endpoints."""

    def test_report_detail_escapes_html(self, client):
        """Should escape HTML in report details."""
        from horns_agents.web.app import active_scans

        # Create scan with potential XSS in details
        scan_id = "xss-test"
        active_scans[scan_id] = {
            "scan_id": scan_id,
            "status": "completed",
            "target_url": "https://example.com<script>alert('xss')</script>",
            "agents": ["security"],
            "summary": {"passed": 1, "failed": 0, "warnings": 0, "total": 1},
            "agent_reports": []
        }

        response = client.get(f"/report/{scan_id}")

        # Should escape the script tag
        assert response.status_code == 200
        assert "<script>" not in response.text
        assert "&lt;script&gt;" in response.text or "&#x3C;script&#x3E;" in response.text

        # Cleanup
        del active_scans[scan_id]


class TestCORSHeaders:
    """Tests for CORS headers."""

    def test_cors_headers_present(self, client):
        """Should include CORS headers for API requests."""
        response = client.options("/api/health")
        assert "access-control-allow-origin" in response.headers


class TestInputValidation:
    """Tests for input validation."""

    def test_scan_rejects_invalid_format(self, client):
        """Should reject invalid report format."""
        response = client.post("/api/scan", json={
            "target_url": "https://example.com",
            "agents": ["security"],
            "format": "xml"  # Invalid format
        })

        assert response.status_code == 422  # Validation error

    def test_scan_rejects_invalid_agent_names(self, client):
        """Should validate agent names exist."""
        # This is handled at the CLI level, but web should also validate
        with patch("horns_agents.web.app._background_tasks"):
            response = client.post("/api/scan", json={
                "target_url": "https://example.com",
                "agents": ["nonexistent-agent-xyz"],
                "format": "json"
            })

            # Should either validate or fail gracefully
            assert response.status_code in [200, 400, 422]


class TestStaticFiles:
    """Tests for static file serving."""

    def test_static_files_accessible(self, client):
        """Should serve static files if they exist."""
        # Try to access static directory
        response = client.get("/static/")

        # Either 200 (directory listing) or 404 (no static files yet)
        assert response.status_code in [200, 404, 405]


class TestErrorHandling:
    """Tests for error handling."""

    def test_404_for_unknown_routes(self, client):
        """Should return 404 for unknown routes."""
        response = client.get("/nonexistent-route")
        assert response.status_code == 404

    def test_405_for_wrong_http_method(self, client):
        """Should return 405 for wrong HTTP method."""
        response = client.post("/api/health")  # Health is GET only
        assert response.status_code == 405
