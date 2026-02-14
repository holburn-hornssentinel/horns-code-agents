"""Agent scheduler for orchestrating multiple agent executions."""

import asyncio
from typing import List, Optional, Type
from horns_agents.core.base_agent import BaseAgent, AgentReport
from horns_agents.core.browser import BrowserManager
from horns_agents.core.config import BrowserConfig, HornsConfig, TargetConfig
from horns_agents.core.ai_engine import GeminiEngine


class AgentScheduler:
    """Orchestrates execution of multiple agents with resource sharing.

    Supports both URL and path targets. Classifies agents into three buckets:
    - Browser agents: Share a single BrowserManager (sequential execution)
    - HTTP agents: Parallel execution, no browser needed
    - Local agents: Parallel execution, filesystem access
    """

    def __init__(
        self, config: HornsConfig, target_url: str = "", target_path: str = ""
    ):
        """Initialize scheduler.

        Args:
            config: Horns configuration
            target_url: Target application URL (for web agents)
            target_path: Target file path (for local agents)
        """
        self.config = config
        self.target_url = target_url
        self.target_path = target_path

        # Create appropriate target config
        if target_path:
            self.target_config = config.get_path_config(target_path)
        else:
            self.target_config = config.get_target_config(target_url)

        self.browser_config = config.get_browser_config()
        self.ai_config = config.get_ai_config()

        # Initialize AI engine if configured
        self.ai_engine: Optional[GeminiEngine] = None
        if self.ai_config.is_configured:
            self.ai_engine = GeminiEngine(self.ai_config)

    async def execute_agents(
        self, agent_classes: List[Type[BaseAgent]]
    ) -> List[AgentReport]:
        """Execute multiple agents with optimal resource sharing.

        Three-bucket classification:
        1. Browser agents - Share BrowserManager (sequential)
        2. HTTP agents - Parallel execution, no browser
        3. Local agents - Parallel execution, filesystem access

        Args:
            agent_classes: List of agent classes to instantiate and execute

        Returns:
            List of agent reports
        """
        # Three-bucket classification
        browser_agents = []
        http_agents = []
        local_agents = []

        for agent_class in agent_classes:
            requires_browser = getattr(agent_class, "REQUIRES_BROWSER", False)
            requires_filesystem = getattr(agent_class, "REQUIRES_FILESYSTEM", False)

            if requires_filesystem:
                local_agents.append(agent_class)
            elif requires_browser:
                browser_agents.append(agent_class)
            else:
                http_agents.append(agent_class)

        reports: List[AgentReport] = []

        # Execute HTTP-only agents in parallel
        if http_agents:
            http_reports = await self.execute_agents_parallel(http_agents)
            reports.extend(http_reports)

        # Execute local agents in parallel (no shared resources)
        if local_agents:
            local_reports = await self.execute_agents_parallel(local_agents)
            reports.extend(local_reports)

        # Execute browser agents with shared browser
        if browser_agents:
            browser_reports = await self.execute_agents_with_browser(browser_agents)
            reports.extend(browser_reports)

        return reports

    async def execute_agents_with_browser(
        self, agent_classes: List[Type[BaseAgent]]
    ) -> List[AgentReport]:
        """Execute browser-based agents with shared BrowserManager.

        Args:
            agent_classes: List of agent classes requiring browser

        Returns:
            List of agent reports
        """
        reports: List[AgentReport] = []

        async with BrowserManager(self.browser_config) as browser_manager:
            for agent_class in agent_classes:
                # Instantiate agent with shared browser manager and AI engine
                agent = agent_class(
                    target_config=self.target_config,
                    browser_manager=browser_manager,
                    ai_engine=self.ai_engine,
                )
                report = await agent.execute()
                reports.append(report)

        return reports

    async def execute_agents_parallel(
        self, agent_classes: List[Type[BaseAgent]]
    ) -> List[AgentReport]:
        """Execute HTTP-only agents in parallel.

        Args:
            agent_classes: List of HTTP-only agent classes

        Returns:
            List of agent reports
        """
        # Create agent instances (HTTP-only, no browser needed)
        agents = [
            agent_class(
                target_config=self.target_config,
                browser_manager=None,
                ai_engine=self.ai_engine,
            )
            for agent_class in agent_classes
        ]

        # Execute all agents in parallel
        reports = await asyncio.gather(*[agent.execute() for agent in agents])

        return list(reports)
