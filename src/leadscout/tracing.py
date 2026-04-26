"""
Custom tracing processor that captures MCP tool calls and LLM spans
for display in the Gradio activity log.
"""

import threading
from datetime import datetime
from typing import Any


class MCPActivityTracer:
    """
    Implements the openai-agents TracingProcessor protocol.

    Intercepts span events and records tool calls, MCP list-tools calls,
    and LLM generation events into an in-memory log.
    """

    def __init__(self) -> None:
        self._all_entries: list[dict[str, Any]] = []
        self._session_entries: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # TracingProcessor protocol
    # ------------------------------------------------------------------

    def on_trace_start(self, trace: Any) -> None:
        pass

    def on_trace_end(self, trace: Any) -> None:
        pass

    def on_span_start(self, span: Any) -> None:
        pass

    def on_span_end(self, span: Any) -> None:
        data = span.span_data
        span_type = type(data).__name__
        entry: dict[str, Any] | None = None

        if span_type == "FunctionSpanData":
            name: str = getattr(data, "name", "unknown")
            raw_input = getattr(data, "input", "")
            raw_output = getattr(data, "output", "")
            entry = {
                "timestamp": _now(),
                "category": "tool_call",
                "server": _extract_server(name),
                "tool": name,
                "input": _truncate(str(raw_input)),
                "output": _truncate(str(raw_output)),
            }

        elif span_type == "MCPListToolsSpanData":
            server_name: str = getattr(data, "server", "unknown")
            tools: list[str] = getattr(data, "result", None) or []
            entry = {
                "timestamp": _now(),
                "category": "list_tools",
                "server": server_name,
                "tool": "(list tools)",
                "input": "",
                "output": f"{len(tools)} tools available",
            }

        elif span_type == "GenerationSpanData":
            model: str = getattr(data, "model", "llm")
            usage = getattr(data, "usage", None)
            usage_str = f"tokens: {usage}" if usage else ""
            entry = {
                "timestamp": _now(),
                "category": "llm",
                "server": "LLM",
                "tool": model,
                "input": _truncate(str(getattr(data, "input", ""))),
                "output": usage_str or _truncate(str(getattr(data, "output", ""))),
            }

        if entry:
            with self._lock:
                self._all_entries.append(entry)
                self._session_entries.append(entry)

    def force_flush(self) -> None:
        pass

    def shutdown(self) -> None:
        pass

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def clear_session(self) -> None:
        """Clear per-message session log before each agent run."""
        with self._lock:
            self._session_entries.clear()

    def get_session_log(self) -> list[dict[str, Any]]:
        """Return entries captured during the last agent run."""
        with self._lock:
            return list(self._session_entries)

    def get_all_log(self) -> list[dict[str, Any]]:
        """Return all entries captured since the app started."""
        with self._lock:
            return list(self._all_entries)

    def clear_all(self) -> None:
        """Clear the full log."""
        with self._lock:
            self._all_entries.clear()
            self._session_entries.clear()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _extract_server(tool_name: str) -> str:
    """MCP tools are namespaced as 'ServerName__tool_name' by the SDK."""
    if "__" in tool_name:
        return tool_name.split("__")[0]
    return tool_name


def _truncate(text: str, max_len: int = 120) -> str:
    return text[:max_len] + "…" if len(text) > max_len else text
