from __future__ import annotations

from .schemas import AgentAction, StepRecord, ToolResult


class AgentState:
    """Task-local state for one agent run."""

    def __init__(self, goal: str, max_observation_chars: int = 2_000) -> None:
        self.goal = goal
        self.max_observation_chars = max_observation_chars
        self.steps: list[StepRecord] = []
        self.errors: list[str] = []

    @property
    def current_step(self) -> int:
        return len(self.steps)

    def add_step(self, action: AgentAction, result: ToolResult) -> StepRecord:
        record = StepRecord(
            step_index=len(self.steps) + 1,
            action=action,
            result=result,
        )
        self.steps.append(record)
        if not result.ok and result.error:
            self.errors.append(result.error)
        return record

    def add_error(self, error: str) -> None:
        self.errors.append(error)

    def summary_for_llm(self) -> str:
        lines = [f"Goal: {self.goal}"]

        if not self.steps:
            lines.append("Steps: none yet")
        else:
            lines.append("Steps:")
            for step in self.steps:
                content = self._truncate(step.result.content)
                lines.append(
                    f"{step.step_index}. reason={step.action.reason!r}; "
                    f"tool={step.action.tool_name}; ok={step.result.ok}; "
                    f"observation={content!r}"
                )

        if self.errors:
            lines.append("Errors:")
            for error in self.errors[-5:]:
                lines.append(f"- {error}")

        return "\n".join(lines)

    def _truncate(self, text: str) -> str:
        if len(text) <= self.max_observation_chars:
            return text
        return text[: self.max_observation_chars] + "...[truncated]"

