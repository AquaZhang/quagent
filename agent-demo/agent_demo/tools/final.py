from __future__ import annotations

from typing import Any

from agent_demo.schemas import ToolResult
from agent_demo.tools.base import Tool


class FinalAnswerTool(Tool):
    name = "final_answer"
    description = "Return the final answer when the task is complete."
    input_schema: dict[str, Any] = {
        "type": "object",
        "required": ["answer"],
        "properties": {
            "answer": {"type": "string"},
        },
    }

    def run(self, answer: str) -> ToolResult:
        return ToolResult(ok=True, content=answer, is_final=True)

