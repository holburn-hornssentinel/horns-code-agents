"""Slack integration for notifications."""

import os
from typing import List, Optional
import httpx
from horns_agents.core.base_agent import AgentReport


class SlackIntegration:
    """Slack webhook integration for scan notifications."""

    def __init__(self, webhook_url: Optional[str] = None):
        """Initialize Slack integration.

        Args:
            webhook_url: Slack webhook URL (or set HORNS_SLACK_WEBHOOK_URL env var)
        """
        self.webhook_url = webhook_url or os.getenv("HORNS_SLACK_WEBHOOK_URL")

    def is_configured(self) -> bool:
        """Check if Slack webhook is configured."""
        return self.webhook_url is not None and self.webhook_url != ""

    async def send_notification(
        self, reports: List[AgentReport], target_url: str
    ) -> bool:
        """Send scan results to Slack.

        Args:
            reports: List of agent reports
            target_url: Target URL that was scanned

        Returns:
            True if notification sent successfully
        """
        if not self.is_configured():
            return False

        # Calculate summary
        total = sum(r.summary.get("total", 0) for r in reports)
        passed = sum(r.summary.get("passed", 0) for r in reports)
        failed = sum(r.summary.get("failed", 0) for r in reports)

        # Determine status emoji
        if failed == 0:
            status_emoji = ":white_check_mark:"
            color = "#36a64f"  # Green
        elif failed < total * 0.1:
            status_emoji = ":warning:"
            color = "#ff9800"  # Orange
        else:
            status_emoji = ":x:"
            color = "#f44336"  # Red

        # Build Slack message
        message = {
            "attachments": [
                {
                    "color": color,
                    "title": f"{status_emoji} Horns Agent Scan Results",
                    "fields": [
                        {"title": "Target", "value": target_url, "short": False},
                        {
                            "title": "Agents Run",
                            "value": ", ".join(r.agent_name for r in reports),
                            "short": False,
                        },
                        {"title": "Total Tests", "value": str(total), "short": True},
                        {"title": "Passed", "value": str(passed), "short": True},
                        {"title": "Failed", "value": str(failed), "short": True},
                    ],
                    "footer": "Horns Agent Framework",
                    "ts": reports[0].start_time if reports else None,
                }
            ]
        }

        # Send to Slack
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.webhook_url, json=message, timeout=10)
                return response.status_code == 200
        except Exception:
            return False
