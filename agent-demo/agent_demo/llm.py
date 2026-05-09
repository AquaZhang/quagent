from __future__ import annotations

import json
from collections.abc import Iterable


Message = dict[str, str]


class LLMClient:
    """Minimal LLM interface used by the runtime."""

    def complete(self, messages: list[Message]) -> str:
        raise NotImplementedError


class ScriptedLLMClient(LLMClient):
    """A deterministic LLM for tests and demos."""

    def __init__(self, responses: Iterable[str | dict]) -> None:
        self._responses = list(responses)
        self.calls: list[list[Message]] = []

    def complete(self, messages: list[Message]) -> str:
        self.calls.append(messages)
        if not self._responses:
            return json.dumps(
                {
                    "reason": "No scripted response remains.",
                    "tool_name": "final_answer",
                    "tool_args": {"answer": "No scripted response remains."},
                }
            )

        response = self._responses.pop(0)
        if isinstance(response, str):
            return response
        return json.dumps(response, ensure_ascii=False)


class RuleBasedDemoLLMClient(LLMClient):
    """A tiny offline stand-in for an LLM.

    It is intentionally simple: it lets the demo run without an API key while
    the runtime still treats it like a normal text-generating model.
    """

    def complete(self, messages: list[Message]) -> str:
        prompt = messages[-1]["content"]

        if "tool=list_files" not in prompt:
            return json.dumps(
                {
                    "reason": "Start by inspecting the workspace files.",
                    "tool_name": "list_files",
                    "tool_args": {"path": "."},
                }
            )

        if "tool=read_file" not in prompt and "README.md" in prompt:
            return json.dumps(
                {
                    "reason": "Read the README because it usually explains the project.",
                    "tool_name": "read_file",
                    "tool_args": {"path": "README.md"},
                }
            )

        return json.dumps(
            {
                "reason": "Enough information was collected for this demo.",
                "tool_name": "final_answer",
                "tool_args": {
                    "answer": (
                        "Demo complete. The agent inspected files and used the "
                        "observations recorded in state to stop with a final answer."
                    )
                },
            }
        )

