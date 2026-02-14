"""Tests for tool_runner module."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from horns_agents.core.tool_runner import (
    check_tool_available,
    run_tool,
    ToolResult,
)


@pytest.mark.asyncio
class TestCheckToolAvailable:
    """Tests for check_tool_available()."""

    async def test_returns_true_when_tool_exists(self):
        """Should return True when tool is on PATH."""
        with patch("shutil.which", return_value="/usr/bin/python3"):
            result = await check_tool_available("python3")
            assert result is True

    async def test_returns_false_when_tool_missing(self):
        """Should return False when tool not found."""
        with patch("shutil.which", return_value=None):
            result = await check_tool_available("nonexistent-tool")
            assert result is False


@pytest.mark.asyncio
class TestRunTool:
    """Tests for run_tool()."""

    async def test_tool_not_available_returns_early(self):
        """Should return error result when tool not found."""
        with patch("shutil.which", return_value=None):
            result = await run_tool("nonexistent-tool", ["--version"])

            assert result.is_available is False
            assert result.tool_name == "nonexistent-tool"
            assert "not found" in result.error_message

    async def test_successful_execution(self):
        """Should execute tool and capture stdout."""
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(return_value=(b"output", b""))
        mock_process.returncode = 0

        with patch("shutil.which", return_value="/usr/bin/echo"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process):
                result = await run_tool("echo", ["hello"])

                assert result.is_available is True
                assert result.exit_code == 0
                assert result.stdout == "output"
                assert result.stderr == ""
                assert result.timed_out is False

    async def test_captures_stderr(self):
        """Should capture stderr output."""
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(return_value=(b"", b"error message"))
        mock_process.returncode = 1

        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process):
                result = await run_tool("tool", ["arg"])

                assert result.exit_code == 1
                assert result.stderr == "error message"

    async def test_parses_json_when_requested(self):
        """Should parse JSON output when parse_json=True."""
        json_output = b'{"key": "value", "count": 42}'
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(return_value=(json_output, b""))
        mock_process.returncode = 0

        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process):
                result = await run_tool("tool", ["--json"], parse_json=True)

                assert result.parsed_json is not None
                assert result.parsed_json["key"] == "value"
                assert result.parsed_json["count"] == 42

    async def test_graceful_json_parse_failure(self):
        """Should not fail if JSON parsing fails."""
        invalid_json = b"not valid json {"
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(return_value=(invalid_json, b""))
        mock_process.returncode = 0

        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process):
                result = await run_tool("tool", ["--json"], parse_json=True)

                # Should still succeed, just with None parsed_json
                assert result.exit_code == 0
                assert result.parsed_json is None
                assert result.stdout == "not valid json {"

    async def test_timeout_handling(self):
        """Should handle timeout and kill process."""
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(side_effect=TimeoutError())
        mock_process.kill = AsyncMock()
        mock_process.wait = AsyncMock()

        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process):
                with patch("asyncio.wait_for", side_effect=TimeoutError()):
                    result = await run_tool("tool", ["slow"], timeout=1)

                    assert result.timed_out is True
                    assert result.exit_code == 124  # Standard timeout exit code
                    assert "timed out" in result.error_message.lower()
                    mock_process.kill.assert_called_once()

    async def test_exception_handling(self):
        """Should handle execution exceptions gracefully."""
        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", side_effect=OSError("Permission denied")):
                result = await run_tool("tool", ["arg"])

                assert result.exit_code == 1
                assert "Permission denied" in result.error_message

    async def test_working_directory_parameter(self):
        """Should pass working directory to subprocess."""
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(return_value=(b"output", b""))
        mock_process.returncode = 0

        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process) as mock_exec:
                await run_tool("tool", ["arg"], cwd="/tmp/workdir")

                # Verify cwd was passed
                call_kwargs = mock_exec.call_args[1]
                assert call_kwargs["cwd"] == "/tmp/workdir"

    async def test_custom_timeout_parameter(self):
        """Should use custom timeout value."""
        mock_process = AsyncMock()
        mock_process.communicate = AsyncMock(return_value=(b"output", b""))
        mock_process.returncode = 0

        with patch("shutil.which", return_value="/usr/bin/tool"):
            with patch("asyncio.create_subprocess_exec", return_value=mock_process):
                with patch("asyncio.wait_for") as mock_wait_for:
                    mock_wait_for.return_value = (b"output", b"")
                    await run_tool("tool", ["arg"], timeout=300)

                    # Verify custom timeout was used
                    assert mock_wait_for.called
                    call_args = mock_wait_for.call_args
                    assert call_args[1]["timeout"] == 300


class TestToolResult:
    """Tests for ToolResult dataclass."""

    def test_initialization(self):
        """Should initialize with required fields."""
        result = ToolResult(
            tool_name="test",
            is_available=True,
            exit_code=0,
            stdout="output",
            stderr="",
        )

        assert result.tool_name == "test"
        assert result.is_available is True
        assert result.exit_code == 0
        assert result.stdout == "output"

    def test_default_values(self):
        """Should have sensible defaults."""
        result = ToolResult(tool_name="test", is_available=False)

        assert result.exit_code == 0
        assert result.stdout == ""
        assert result.stderr == ""
        assert result.parsed_json is None
        assert result.timed_out is False
        assert result.error_message == ""
