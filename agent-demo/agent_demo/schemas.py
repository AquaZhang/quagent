from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AgentAction:
    """The structured action that the LLM asks the runtime to execute."""

    reason: str
    tool_name: str
    tool_args: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolResult:
    """The structured observation returned by a tool."""

    ok: bool
    content: str
    is_final: bool = False
    error: str | None = None


@dataclass(frozen=True)
class StepRecord:
    """One completed agent step."""

    step_index: int
    action: AgentAction
    result: ToolResult


@dataclass(frozen=True)
class AgentConfig:
    """Runtime settings for the demo agent."""

    max_steps: int = 10
    workspace_root: str = "."
    max_observation_chars: int = 2_000

