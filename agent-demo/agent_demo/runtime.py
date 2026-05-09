from __future__ import annotations

import json
from json import JSONDecodeError
from typing import Any

from .llm import LLMClient
from .prompts import build_messages
from .schemas import AgentAction, AgentConfig, ToolResult
from .state import AgentState
from .tools.base import ToolRegistry


class AgentRuntime:
    """Runs the agent loop: prompt, parse, execute, observe, repeat."""

    def __init__(
        self,
        *,
        llm: LLMClient,
        tools: ToolRegistry,
        config: AgentConfig | None = None,
    ) -> None:
        self.llm = llm
        self.tools = tools
        self.config = config or AgentConfig()
        self.last_state: AgentState | None = None

    def run(self, goal: str) -> str:
        state = AgentState(
            goal=goal,
            max_observation_chars=self.config.max_observation_chars,
        )
        self.last_state = state

        for _ in range(self.config.max_steps):
            messages = build_messages(
                goal=goal,
                state_summary=state.summary_for_llm(),
                tool_descriptions=self.tools.descriptions_for_llm(),
            )

            llm_text = self.llm.complete(messages)
            action = self.parse_action(llm_text)

            if action is None:
                state.add_error(f"LLM did not return valid action JSON: {llm_text}")
                continue

            tool = self.tools.get(action.tool_name)
            if tool is None:
                state.add_error(f"Unknown tool: {action.tool_name}")
                continue

            result = self._run_tool(tool_name=action.tool_name, tool_args=action.tool_args)
            state.add_step(action, result)

            if result.is_final:
                return result.content

        return "Reached max steps before the task was completed."

    def parse_action(self, text: str) -> AgentAction | None:
        try:
            data = json.loads(text)
        except JSONDecodeError:
            return None

        if not isinstance(data, dict):
            return None

        reason = data.get("reason")
        tool_name = data.get("tool_name")
        tool_args = data.get("tool_args", {})

        if not isinstance(reason, str) or not reason.strip():
            return None
        if not isinstance(tool_name, str) or not tool_name.strip():
            return None
        if not isinstance(tool_args, dict):
            return None

        return AgentAction(
            reason=reason,
            tool_name=tool_name,
            tool_args=tool_args,
        )

    def _run_tool(self, *, tool_name: str, tool_args: dict[str, Any]) -> ToolResult:
        tool = self.tools.get(tool_name)
        if tool is None:
            return ToolResult(
                ok=False,
                content="",
                error=f"Unknown tool: {tool_name}",
            )

        try:
            return tool.run(**tool_args)
        except TypeError as exc:
            return ToolResult(
                ok=False,
                content="",
                error=f"Invalid arguments for tool {tool_name}: {exc}",
            )
        except Exception as exc:
            return ToolResult(
                ok=False,
                content="",
                error=f"Tool {tool_name} failed: {exc}",
            )

