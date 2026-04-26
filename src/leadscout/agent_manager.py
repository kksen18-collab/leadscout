"""
AgentManager: lifecycle management for MCP servers and the LeadScout agent.

Servers are started once on initialize() and kept alive via AsyncExitStack.
"""

from __future__ import annotations

import json
import os
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

from agents import Agent, Runner, set_trace_processors
from agents.mcp import MCPServerStdio
from dotenv import load_dotenv

from .config import AGENT_INSTRUCTIONS, AGENT_MODEL, SANDBOX_DIR, SERVER_CONFIGS
from .tracing import MCPActivityTracer

load_dotenv()


class ServerStatus:
    def __init__(self, cfg: dict) -> None:
        self.name: str = cfg["name"]
        self.description: str = cfg["description"]
        self.server_type: str = cfg["type"]
        self.architecture: str = cfg["architecture"]
        self.color: str = cfg["color"]
        self.badge: str = cfg["badge"]
        self.status: str = "pending"
        self.error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "badge": self.badge,
            "architecture": self.architecture,
            "description": self.description,
            "status": self.status,
            "error": self.error,
            "color": self.color,
        }


class AgentManager:
    """Manages MCP server processes and the LeadScout agent."""

    def __init__(self) -> None:
        self._stack: AsyncExitStack | None = None
        self._agent: Agent | None = None
        self._tracer: MCPActivityTracer = MCPActivityTracer()
        self._initialized: bool = False
        self._server_statuses: list[ServerStatus] = []
        SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

    async def initialize(self) -> None:
        """Start all MCP servers and wire up the tracing processor."""
        if self._initialized:
            return

        set_trace_processors([self._tracer])

        self._stack = AsyncExitStack()
        mcp_servers: list[MCPServerStdio] = []

        for cfg in SERVER_CONFIGS.values():
            status = ServerStatus(cfg)
            self._server_statuses.append(status)
            try:
                env = dict(os.environ)
                if cfg.get("env"):
                    env.update(cfg["env"])

                server = MCPServerStdio(
                    name=cfg["name"],
                    params={
                        "command": cfg["command"],
                        "args": cfg["args"],
                        "env": env,
                    },
                    cache_tools_list=True,
                    client_session_timeout_seconds=60,
                )
                await self._stack.enter_async_context(server)
                mcp_servers.append(server)
                status.status = "connected"
            except Exception as exc:
                status.status = "error"
                status.error = str(exc)

        model = os.getenv("OPENAI_MODEL", AGENT_MODEL)
        self._agent = Agent(
            name="LeadScout",
            instructions=AGENT_INSTRUCTIONS,
            model=model,
            mcp_servers=mcp_servers,
        )
        self._initialized = True

    async def run(self, message: str) -> tuple[str, list[dict[str, Any]]]:
        """
        Run the agent with a user message.

        Returns:
            (agent_response, mcp_activity_entries_from_this_run)
        """
        if not self._initialized:
            await self.initialize()

        self._tracer.clear_session()
        result = await Runner.run(self._agent, message, max_turns=50)
        return result.final_output, self._tracer.get_session_log()

    async def cleanup(self) -> None:
        """Shut down all MCP server subprocesses."""
        if self._stack:
            await self._stack.aclose()
            self._initialized = False

    # ------------------------------------------------------------------
    # Vault helpers (read directly from disk — no server call needed)
    # ------------------------------------------------------------------

    def get_prospects(self) -> list[dict[str, Any]]:
        """Return current prospects from the vault file."""
        fp = SANDBOX_DIR / "prospects.json"
        if not fp.exists():
            return []
        with fp.open(encoding="utf-8") as f:
            return json.load(f)

    def reset_session(self) -> None:
        """Delete vault data and clear the activity log for a fresh session."""
        fp = SANDBOX_DIR / "prospects.json"
        if fp.exists():
            fp.unlink()
        self._tracer.clear_all()

    def get_latest_export(self) -> Path | None:
        """Return the most recently written export file (CSV or JSON) in sandbox."""
        candidates = sorted(
            list(SANDBOX_DIR.glob("prospects_*.csv")) + list(SANDBOX_DIR.glob("prospects_*.json")),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        return candidates[0] if candidates else None

    # ------------------------------------------------------------------
    # Activity log helpers
    # ------------------------------------------------------------------

    def get_all_activity(self) -> list[dict[str, Any]]:
        return self._tracer.get_all_log()

    def clear_activity_log(self) -> None:
        self._tracer.clear_all()

    # ------------------------------------------------------------------
    # Server info
    # ------------------------------------------------------------------

    def get_server_statuses(self) -> list[dict[str, Any]]:
        return [s.as_dict() for s in self._server_statuses]

    @property
    def initialized(self) -> bool:
        return self._initialized
