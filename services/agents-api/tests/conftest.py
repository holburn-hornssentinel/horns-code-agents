"""Shared test fixtures for all test modules.

Provides common fixtures for TargetConfig, mocked browser managers,
AI engines, and other frequently used test objects.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from horns_agents.core.config import TargetConfig, HornsConfig
from horns_agents.core.base_agent import AgentReport, TestResult, TestVerdict


@pytest.fixture
def target_config():
    """Create a sample URL-based target config."""
    return TargetConfig.from_url("https://example.com")


@pytest.fixture
def path_config(tmp_path):
    """Create a path-based target config with temporary directory."""
    return TargetConfig.from_path(str(tmp_path))


@pytest.fixture
def mock_browser_manager():
    """Create a mocked BrowserManager for testing browser agents."""
    manager = AsyncMock()

    # Mock new_page() to return a mock Page
    mock_page = AsyncMock()
    mock_page.goto = AsyncMock()
    mock_page.evaluate = AsyncMock()
    mock_page.content = AsyncMock(return_value="<html><body>Test</body></html>")

    manager.new_page = AsyncMock(return_value=mock_page)
    manager.close_page = AsyncMock()

    return manager


@pytest.fixture
def mock_ai_engine():
    """Create a mocked AI engine for testing AI enrichment."""
    engine = AsyncMock()
    engine.is_available = True
    engine.analyze = AsyncMock(return_value="AI analysis result")
    engine.analyze_batch = AsyncMock(return_value=["Result 1", "Result 2"])
    return engine


@pytest.fixture
def sample_agent_report():
    """Create a sample agent report with test results."""
    report = AgentReport(
        agent_name="test_agent",
        target_url="https://example.com"
    )

    report.add_result(TestResult(
        name="Test 1",
        verdict=TestVerdict.PASS,
        details="Test passed successfully"
    ))

    report.add_result(TestResult(
        name="Test 2",
        verdict=TestVerdict.FAIL,
        details="Test failed"
    ))

    report.add_result(TestResult(
        name="Test 3",
        verdict=TestVerdict.WARNING,
        details="Warning detected"
    ))

    report.finalize()
    return report


@pytest.fixture
def horns_config():
    """Create a sample HornsConfig."""
    return HornsConfig()


@pytest.fixture
def temp_source_dir(tmp_path):
    """Create a temporary directory with sample source files."""
    # Create some Python files
    py_file = tmp_path / "example.py"
    py_file.write_text("""
def hello():
    return "Hello, World!"

# TODO: Add tests
""")

    # Create a JS file
    js_file = tmp_path / "app.js"
    js_file.write_text("""
function greet(name) {
    return `Hello, ${name}!`;
}
""")

    # Create a subdirectory
    subdir = tmp_path / "src"
    subdir.mkdir()

    sub_file = subdir / "utils.py"
    sub_file.write_text("""
import os

def get_config():
    return os.environ.get('CONFIG')
""")

    return tmp_path


@pytest.fixture
def temp_iac_dir(tmp_path):
    """Create a temporary directory with IaC files."""
    # Terraform file
    tf_file = tmp_path / "main.tf"
    tf_file.write_text("""
resource "aws_s3_bucket" "example" {
  bucket = "my-bucket"
  acl    = "public-read"
}
""")

    # Dockerfile
    dockerfile = tmp_path / "Dockerfile"
    dockerfile.write_text("""
FROM ubuntu:latest
RUN apt-get update
USER root
CMD ["/bin/bash"]
""")

    # Kubernetes manifest
    k8s_dir = tmp_path / "kubernetes"
    k8s_dir.mkdir()

    k8s_file = k8s_dir / "deployment.yaml"
    k8s_file.write_text("""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: nginx
        image: nginx:latest
        ports:
        - containerPort: 80
""")

    return tmp_path


@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary directory with .git folder."""
    git_dir = tmp_path / ".git"
    git_dir.mkdir()

    # Create a sample file
    sample_file = tmp_path / "app.py"
    sample_file.write_text("""
API_KEY = "sk-test-1234567890"
""")

    return tmp_path
