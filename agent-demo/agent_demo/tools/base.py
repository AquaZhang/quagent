from __future__ import annotations

import json
from typing import Any

from agent_demo.schemas import ToolResult


class Tool:
    """Base class for all runtime-callable tools."""

    name: str
    description: str
    input_schema: dict[str, Any]

    def run(self, **kwargs: Any) -> ToolResult:
        raise NotImplementedError

    def description_for_llm(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


class ToolRegistry:
    """Stores tools by name and formats them for prompts."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def descriptions_for_llm(self) -> str:
        descriptions = [tool.description_for_llm() for tool in self._tools.values()]
        return json.dumps(descriptions, ensure_ascii=False, indent=2)

