from __future__ import annotations


SYSTEM_PROMPT = """You are a small teaching agent.
You receive a user goal, a state summary, and a list of tools.
Choose exactly one next tool call.
Return only JSON with this shape:
{
  "reason": "why this action is the next useful step",
  "tool_name": "tool_name_here",
  "tool_args": {}
}
Do not include markdown, comments, or extra text."""


def build_messages(
    *,
    goal: str,
    state_summary: str,
    tool_descriptions: str,
) -> list[dict[str, str]]:
    user_prompt = f"""Goal:
{goal}

Current state:
{state_summary}

Available tools:
{tool_descriptions}

Return the next action JSON now."""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

