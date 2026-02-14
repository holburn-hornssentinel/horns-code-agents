"""Command-line interface for Horns Agent Framework."""

import asyncio
import sys
from pathlib import Path
from typing import List, Optional
import click
from rich.console import Console
from rich.table import Table
from rich import print as rprint

from horns_agents.core.config import HornsConfig, TargetConfig
from horns_agents.core.reporter import Reporter
from horns_agents.core.scheduler import AgentScheduler
from horns_agents.agents import AGENT_REGISTRY
from horns_agents.integrations.github_actions import GitHubActionsIntegration

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="horns-agents")
def main():
    """🦌 Horns Agent Framework - Comprehensive Testing & DevOps Automation

    Run security, accessibility, performance, and compliance tests against
    your applications with AI-powered analysis.
    """
    pass


@main.command()
@click.argument("url")
@click.option(
    "--agents",
    "-a",
    default="security",
    help="Comma-separated list of agents to run (e.g., security,a11y,api-contract)",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["json", "markdown", "html"], case_sensitive=False),
    default="json",
    help="Report output format",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default="./reports",
    help="Output directory for reports",
)
@click.option(
    "--filename",
    default="horns-report",
    help="Report filename (without extension)",
)
@click.option(
    "--github-actions",
    is_flag=True,
    help="Output GitHub Actions annotations",
)
def scan(
    url: str,
    agents: str,
    format: str,
    output: str,
    filename: str,
    github_actions: bool,
):
    """Scan a target URL with specified agents.

    Example:

        horns-agents scan https://example.com --agents security,a11y
    """
    try:
        # Parse agent names
        agent_names = [name.strip() for name in agents.split(",")]

        # Validate agents
        invalid_agents = [name for name in agent_names if name not in AGENT_REGISTRY]
        if invalid_agents:
            console.print(
                f"[red]Error: Unknown agents: {', '.join(invalid_agents)}[/red]"
            )
            console.print(f"[yellow]Available agents: {', '.join(AGENT_REGISTRY.keys())}[/yellow]")
            sys.exit(1)

        # Run scan
        console.print(f"\n[bold cyan]🦌 Horns Agent Framework[/bold cyan]")
        console.print(f"[dim]Target: {url}[/dim]")
        console.print(f"[dim]Agents: {', '.join(agent_names)}[/dim]\n")

        reports = asyncio.run(_run_scan(url, agent_names))

        # Generate report
        reporter = Reporter(output_dir=output)
        report_path = reporter.generate(reports, format=format, filename=filename)

        console.print(f"\n[green]✓ Scan complete![/green]")
        console.print(f"[dim]Report: {report_path}[/dim]\n")

        # Print summary
        _print_summary(reports)

        # GitHub Actions annotations and summary
        if github_actions:
            reporter.github_actions_annotate(reports)
            GitHubActionsIntegration.write_summary(reports)

        # Exit with error if any tests failed
        total_failed = sum(r.summary.get("failed", 0) for r in reports)
        if total_failed > 0:
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--agents",
    "-a",
    default="source-code",
    help="Comma-separated list of agents to run (e.g., source-code,secret-scanner,iac-scanner)",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["json", "markdown", "html"], case_sensitive=False),
    default="json",
    help="Report output format",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default="./reports",
    help="Output directory for reports",
)
@click.option(
    "--filename",
    default="horns-report",
    help="Report filename (without extension)",
)
def scan_path(
    path: str,
    agents: str,
    format: str,
    output: str,
    filename: str,
):
    """Scan a local path (source code, infrastructure) with specified agents.

    Example:

        horns-agents scan-path ./my-project --agents source-code,secret-scanner
    """
    try:
        # Parse agent names
        agent_names = [name.strip() for name in agents.split(",")]

        # Validate agents
        invalid_agents = [name for name in agent_names if name not in AGENT_REGISTRY]
        if invalid_agents:
            console.print(
                f"[red]Error: Unknown agents: {', '.join(invalid_agents)}[/red]"
            )
            console.print(f"[yellow]Available agents: {', '.join(AGENT_REGISTRY.keys())}[/yellow]")
            sys.exit(1)

        # Run scan
        console.print(f"\n[bold cyan]🦌 Horns Agent Framework[/bold cyan]")
        console.print(f"[dim]Target: {path}[/dim]")
        console.print(f"[dim]Agents: {', '.join(agent_names)}[/dim]\n")

        reports = asyncio.run(_run_path_scan(path, agent_names))

        # Generate report
        reporter = Reporter(output_dir=output)
        report_path = reporter.generate(reports, format=format, filename=filename)

        console.print(f"\n[green]✓ Scan complete![/green]")
        console.print(f"[dim]Report: {report_path}[/dim]\n")

        # Print summary
        _print_summary(reports)

        # Exit with error if any tests failed
        total_failed = sum(r.summary.get("failed", 0) for r in reports)
        if total_failed > 0:
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
def list():
    """List all available agents and their descriptions."""
    table = Table(title="🦌 Available Agents", show_header=True)
    table.add_column("Agent", style="cyan", no_wrap=True)
    table.add_column("Type", style="dim")
    table.add_column("Description", style="white")

    # Tier 1 & 2 Agents
    table.add_section()
    agents_info = [
        ("security", "Browser", "Security headers, TLS, cookies, vulnerabilities"),
        ("api_contract", "HTTP", "OpenAPI/Swagger validation, schema checks"),
        ("accessibility", "Browser", "WCAG 2.1 compliance, alt text, ARIA"),
        ("performance", "Browser", "Core Web Vitals, LCP, FCP, TTFB, page load time"),
        ("data_validation", "HTTP", "PII detection, schema validation, data quality"),
    ]

    for agent, agent_type, description in agents_info:
        table.add_row(agent, agent_type, description)

    # Tier 3 Agents
    table.add_section()
    tier3_agents = [
        ("dependency_risk", "HTTP", "Exposed manifests, OSV vulnerability lookup"),
        ("privacy_scanner", "Browser", "Cookie security, GDPR, tracking detection"),
        ("api_deprecation", "HTTP", "Sunset headers, API versioning, deprecation"),
        ("drift_detector", "HTTP", "Baseline comparison, configuration drift"),
        ("cost_optimizer", "HTTP", "Caching, compression, CDN usage analysis"),
    ]

    for agent, agent_type, description in tier3_agents:
        table.add_row(agent, agent_type, description)

    # Tier 4 Agents
    table.add_section()
    tier4_agents = [
        ("visual_regression", "Browser", "Screenshot diff, pixel comparison"),
        ("compliance_auditor", "Mixed", "GDPR/SOC2/PCI, security.txt (RFC 9116)"),
        ("incident_responder", "HTTP", "Health monitoring, SLA validation"),
        ("chaos_engineer", "HTTP", "Resilience testing, error handling"),
        ("ai_validator", "Browser", "AI features, prompt injection testing"),
    ]

    for agent, agent_type, description in tier4_agents:
        table.add_row(agent, agent_type, description)

    console.print()
    console.print(table)
    console.print(f"[dim]Total: 15 agents across 3 tiers[/dim]")
    console.print(f"[dim]Use aliases: a11y, perf, api-contract, data-validation, etc.[/dim]")
    console.print()


@main.command()
@click.option(
    "--host",
    default="0.0.0.0",
    help="Host to bind to",
)
@click.option(
    "--port",
    default=8000,
    type=int,
    help="Port to bind to",
)
def serve(host: str, port: int):
    """Start the FastAPI web dashboard.

    Example:

        horns-agents serve --port 8000
    """
    try:
        import uvicorn
        from horns_agents.web.app import app

        console.print(f"\n[bold cyan]🦌 Starting Horns Agent Dashboard[/bold cyan]")
        console.print(f"[dim]Server: http://{host}:{port}[/dim]\n")

        uvicorn.run(app, host=host, port=port)

    except ImportError:
        console.print("[red]Error: FastAPI and uvicorn required for web dashboard[/red]")
        console.print("[yellow]Install with: pip install fastapi uvicorn[/yellow]")
        sys.exit(1)


@main.command()
@click.argument("report_path", type=click.Path(exists=True))
@click.option(
    "--format",
    "-f",
    type=click.Choice(["json", "markdown", "html"], case_sensitive=False),
    default="html",
    help="Output format for conversion",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Output file path (optional)",
)
def report(report_path: str, format: str, output: Optional[str]):
    """Convert or view an existing report.

    Example:

        horns-agents report ./reports/scan.json --format html
    """
    try:
        import json

        # Load existing report
        with open(report_path) as f:
            data = json.load(f)

        if "reports" not in data:
            console.print("[red]Error: Invalid report format[/red]")
            sys.exit(1)

        # Convert to requested format
        # This is simplified - in production, we'd reconstruct AgentReport objects
        console.print(f"[yellow]Note: Report conversion not fully implemented yet[/yellow]")
        console.print(f"[dim]Report data loaded from {report_path}[/dim]")

        # Print summary
        summary = data.get("summary", {})
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Total: {summary.get('total', 0)}")
        console.print(f"  Passed: [green]{summary.get('passed', 0)}[/green]")
        console.print(f"  Failed: [red]{summary.get('failed', 0)}[/red]")
        console.print(f"  Skipped: [yellow]{summary.get('skipped', 0)}[/yellow]\n")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


async def _run_scan(url: str, agent_names: List[str]):
    """Run scan with specified agents."""
    config = HornsConfig()

    # Resolve agent classes from names
    agent_classes = [AGENT_REGISTRY[name] for name in agent_names]

    # Use scheduler for optimal resource sharing and AI integration
    scheduler = AgentScheduler(config, target_url=url)

    console.print(f"[cyan]Running {len(agent_names)} agent(s)...[/cyan]")
    reports = await scheduler.execute_agents(agent_classes)

    return reports


async def _run_path_scan(path: str, agent_names: List[str]):
    """Run scan on local path with specified agents."""
    config = HornsConfig()

    # Resolve agent classes from names
    agent_classes = [AGENT_REGISTRY[name] for name in agent_names]

    # Use scheduler with path target
    scheduler = AgentScheduler(config, target_path=path)

    console.print(f"[cyan]Running {len(agent_names)} agent(s)...[/cyan]")
    reports = await scheduler.execute_agents(agent_classes)

    return reports


def _print_summary(reports):
    """Print test summary table."""
    table = Table(title="Test Results", show_header=True)
    table.add_column("Agent", style="cyan")
    table.add_column("Total", justify="right")
    table.add_column("Passed", justify="right", style="green")
    table.add_column("Failed", justify="right", style="red")
    table.add_column("Skipped", justify="right", style="yellow")

    for report in reports:
        table.add_row(
            report.agent_name,
            str(report.summary.get("total", 0)),
            str(report.summary.get("passed", 0)),
            str(report.summary.get("failed", 0)),
            str(report.summary.get("skipped", 0)),
        )

    # Overall row
    total = sum(r.summary.get("total", 0) for r in reports)
    passed = sum(r.summary.get("passed", 0) for r in reports)
    failed = sum(r.summary.get("failed", 0) for r in reports)
    skipped = sum(r.summary.get("skipped", 0) for r in reports)

    table.add_section()
    table.add_row(
        "[bold]Overall[/bold]",
        f"[bold]{total}[/bold]",
        f"[bold]{passed}[/bold]",
        f"[bold]{failed}[/bold]",
        f"[bold]{skipped}[/bold]",
    )

    console.print(table)


if __name__ == "__main__":
    main()
