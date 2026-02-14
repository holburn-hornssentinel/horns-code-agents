"""Subprocess tool runner for executing external CLI tools.

Provides async subprocess execution with timeout, JSON parsing, and availability checking.
Used by local agents (source code scanner, secret scanner, IaC scanner) to run tools like
semgrep, bandit, detect-secrets, checkov, etc.
"""

import asyncio
import json
import shutil
from dataclasses import dataclass, field
from typing import Any, List, Optional


@dataclass
class ToolResult:
    """Result from running an external tool via subprocess."""

    tool_name: str
    is_available: bool
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""
    parsed_json: Optional[Any] = None
    timed_out: bool = False
    error_message: str = ""


async def check_tool_available(tool_name: str) -> bool:
    """Check if a tool is available on the system PATH.

    Args:
        tool_name: Name of the tool to check (e.g., "semgrep", "bandit")

    Returns:
        True if tool is found on PATH, False otherwise
    """
    return shutil.which(tool_name) is not None


async def run_tool(
    tool_name: str,
    args: List[str],
    cwd: Optional[str] = None,
    timeout: int = 120,
    parse_json: bool = False,
) -> ToolResult:
    """Run an external CLI tool via subprocess.

    Args:
        tool_name: Name of the tool executable (e.g., "semgrep", "bandit")
        args: List of command-line arguments
        cwd: Working directory for the command (defaults to current directory)
        timeout: Timeout in seconds (default: 120s / 2 minutes)
        parse_json: If True, attempt to parse stdout as JSON and populate parsed_json field

    Returns:
        ToolResult with exit code, stdout, stderr, and optionally parsed JSON

    Example:
        >>> result = await run_tool("semgrep", ["--config", "auto", "--json", "src/"])
        >>> if result.exit_code == 0 and result.parsed_json:
        >>>     print(f"Found {len(result.parsed_json['results'])} findings")
    """
    # Check if tool is available
    is_available = await check_tool_available(tool_name)
    if not is_available:
        return ToolResult(
            tool_name=tool_name,
            is_available=False,
            error_message=f"{tool_name} not found on PATH",
        )

    # Build command
    cmd = [tool_name] + args

    try:
        # Run subprocess with timeout
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
        )

        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )
            stdout = stdout_bytes.decode("utf-8", errors="replace")
            stderr = stderr_bytes.decode("utf-8", errors="replace")
            exit_code = process.returncode or 0
            timed_out = False
        except asyncio.TimeoutError:
            # Kill process on timeout
            try:
                process.kill()
                await process.wait()
            except Exception:
                pass
            return ToolResult(
                tool_name=tool_name,
                is_available=True,
                exit_code=124,  # Standard timeout exit code
                timed_out=True,
                error_message=f"Command timed out after {timeout}s",
            )

    except Exception as e:
        return ToolResult(
            tool_name=tool_name,
            is_available=True,
            exit_code=1,
            error_message=f"Failed to execute {tool_name}: {str(e)}",
        )

    # Parse JSON if requested
    parsed_json = None
    if parse_json and stdout:
        try:
            parsed_json = json.loads(stdout)
        except json.JSONDecodeError as e:
            # Don't fail the whole operation if JSON parsing fails
            # Some tools may output partial JSON or mix JSON with other output
            pass

    return ToolResult(
        tool_name=tool_name,
        is_available=True,
        exit_code=exit_code,
        stdout=stdout,
        stderr=stderr,
        parsed_json=parsed_json,
        timed_out=False,
    )
