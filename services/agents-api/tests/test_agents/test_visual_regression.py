"""Tests for VisualRegressionAgent."""

import pytest
from unittest.mock import AsyncMock, mock_open, patch
from horns_agents.agents.visual_regression import VisualRegressionAgent
from horns_agents.core.base_agent import TestVerdict


@pytest.fixture
def visual_regression_agent(target_config, mock_browser_manager, tmp_path):
    """Create VisualRegressionAgent for testing."""
    agent = VisualRegressionAgent(
        target_config=target_config,
        browser_manager=mock_browser_manager,
        ai_engine=None,
    )
    # Override baseline directory
    agent.BASELINE_DIR = tmp_path / "screenshots"
    return agent


@pytest.mark.asyncio
class TestVisualRegressionAgent:
    """Tests for VisualRegressionAgent."""

    async def test_initialization(self, visual_regression_agent, target_config):
        """Should initialize with correct config."""
        assert visual_regression_agent.agent_name == "visual_regression"
        assert visual_regression_agent.target_url == target_config.url
        assert visual_regression_agent.REQUIRES_BROWSER is True

    async def test_discover_captures_screenshot(
        self, visual_regression_agent, mock_browser_manager
    ):
        """Should capture screenshot of page."""
        # Mock page
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.screenshot = AsyncMock(return_value=b"fake_screenshot_data")

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await visual_regression_agent.discover()

        assert discovery["screenshot_captured"] is True
        assert visual_regression_agent.current_screenshot == b"fake_screenshot_data"
        mock_page.screenshot.assert_called_once_with(full_page=True)
        mock_browser_manager.close_page.assert_called_once_with(mock_page)

    async def test_discover_detects_no_baseline(
        self, visual_regression_agent, mock_browser_manager
    ):
        """Should detect when no baseline exists."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.screenshot = AsyncMock(return_value=b"screenshot")

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await visual_regression_agent.discover()

        assert discovery["baseline_exists"] is False

    async def test_discover_loads_existing_baseline(
        self, visual_regression_agent, mock_browser_manager, tmp_path
    ):
        """Should load existing baseline screenshot."""
        # Create baseline file
        baseline_path = visual_regression_agent._get_baseline_path()
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        baseline_data = b"baseline_screenshot_data"
        with open(baseline_path, "wb") as f:
            f.write(baseline_data)

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.screenshot = AsyncMock(return_value=b"current_screenshot")

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        discovery = await visual_regression_agent.discover()

        assert discovery["baseline_exists"] is True
        assert visual_regression_agent.baseline_screenshot == baseline_data

    async def test_discover_handles_no_browser_manager(self):
        """Should handle missing browser manager gracefully."""
        from horns_agents.core.config import TargetConfig

        config = TargetConfig.from_url("https://example.com")
        agent = VisualRegressionAgent(
            target_config=config, browser_manager=None, ai_engine=None
        )

        discovery = await agent.discover()

        assert discovery["screenshot_captured"] is False

    async def test_universal_tests_creates_baseline_if_missing(
        self, visual_regression_agent
    ):
        """Should create baseline when none exists."""
        visual_regression_agent.current_screenshot = b"screenshot_data"
        visual_regression_agent.baseline_screenshot = None

        await visual_regression_agent.run_universal_tests()

        results = visual_regression_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.PASS
        assert "Created new visual baseline" in results[0].details

    async def test_universal_tests_fail_no_screenshot(self, visual_regression_agent):
        """Should fail when screenshot capture failed."""
        visual_regression_agent.current_screenshot = None

        await visual_regression_agent.run_universal_tests()

        results = visual_regression_agent.report.test_results
        assert len(results) == 1
        assert results[0].verdict == TestVerdict.FAIL
        assert "Screenshot Capture Failed" in results[0].name

    async def test_compute_pixel_diff_identical(self, visual_regression_agent):
        """Should compute 0% diff for identical images."""
        # Create a simple identical image
        from PIL import Image
        import io

        img = Image.new("RGB", (10, 10), color="red")
        buffer1 = io.BytesIO()
        buffer2 = io.BytesIO()
        img.save(buffer1, format="PNG")
        img.save(buffer2, format="PNG")

        diff = visual_regression_agent._compute_pixel_diff(
            buffer1.getvalue(), buffer2.getvalue()
        )

        assert diff is not None
        assert diff < 0.1  # Should be nearly 0%

    async def test_compute_pixel_diff_different(self, visual_regression_agent):
        """Should compute > 0% diff for different images."""
        from PIL import Image
        import io

        img1 = Image.new("RGB", (10, 10), color="red")
        img2 = Image.new("RGB", (10, 10), color="blue")

        buffer1 = io.BytesIO()
        buffer2 = io.BytesIO()
        img1.save(buffer1, format="PNG")
        img2.save(buffer2, format="PNG")

        diff = visual_regression_agent._compute_pixel_diff(
            buffer1.getvalue(), buffer2.getvalue()
        )

        assert diff is not None
        assert diff > 50  # Should be significant difference

    async def test_universal_tests_pass_no_visual_changes(
        self, visual_regression_agent
    ):
        """Should pass when no visual changes detected."""
        from PIL import Image
        import io

        img = Image.new("RGB", (10, 10), color="red")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        screenshot = buffer.getvalue()

        visual_regression_agent.current_screenshot = screenshot
        visual_regression_agent.baseline_screenshot = screenshot

        await visual_regression_agent.run_universal_tests()

        results = visual_regression_agent.report.test_results
        diff_test = next((r for r in results if "No Visual Changes" in r.name), None)
        assert diff_test is not None
        assert diff_test.verdict == TestVerdict.PASS

    async def test_universal_tests_warning_minor_changes(
        self, visual_regression_agent
    ):
        """Should warn on minor visual changes."""
        from PIL import Image
        import io

        # Create two very similar images (99% identical)
        img1 = Image.new("RGB", (100, 100), color="red")
        img2 = Image.new("RGB", (100, 100), color="red")
        # Change a few pixels
        img2.putpixel((0, 0), (0, 0, 255))
        img2.putpixel((1, 1), (0, 0, 255))

        buffer1 = io.BytesIO()
        buffer2 = io.BytesIO()
        img1.save(buffer1, format="PNG")
        img2.save(buffer2, format="PNG")

        visual_regression_agent.baseline_screenshot = buffer1.getvalue()
        visual_regression_agent.current_screenshot = buffer2.getvalue()

        await visual_regression_agent.run_universal_tests()

        results = visual_regression_agent.report.test_results
        # Should be minor or moderate changes
        warning_test = next(
            (r for r in results if r.verdict == TestVerdict.WARNING), None
        )
        assert warning_test is not None

    async def test_universal_tests_fail_major_changes(self, visual_regression_agent):
        """Should fail on major visual changes."""
        from PIL import Image
        import io

        # Create very different images
        img1 = Image.new("RGB", (10, 10), color="red")
        img2 = Image.new("RGB", (10, 10), color="blue")

        buffer1 = io.BytesIO()
        buffer2 = io.BytesIO()
        img1.save(buffer1, format="PNG")
        img2.save(buffer2, format="PNG")

        visual_regression_agent.baseline_screenshot = buffer1.getvalue()
        visual_regression_agent.current_screenshot = buffer2.getvalue()

        await visual_regression_agent.run_universal_tests()

        results = visual_regression_agent.report.test_results
        fail_test = next((r for r in results if r.verdict == TestVerdict.FAIL), None)
        assert fail_test is not None
        assert "Significant Visual Changes" in fail_test.name

    async def test_full_execution_flow(
        self, visual_regression_agent, mock_browser_manager
    ):
        """Should execute full agent flow."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.screenshot = AsyncMock(return_value=b"screenshot_data")

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        report = await visual_regression_agent.execute()

        assert report.agent_name == "visual_regression"
        assert report.summary["total"] >= 1
        assert "screenshot_captured" in report.discovery_info

    async def test_page_cleanup_on_exception(
        self, visual_regression_agent, mock_browser_manager
    ):
        """Should clean up page even if exception occurs."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=Exception("Navigation failed"))

        mock_browser_manager.new_page = AsyncMock(return_value=mock_page)
        mock_browser_manager.close_page = AsyncMock()

        # Should not crash
        discovery = await visual_regression_agent.discover()

        # Page should still be closed
        mock_browser_manager.close_page.assert_called_once_with(mock_page)
