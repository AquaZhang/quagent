from pathlib import Path

from agent_demo.cli import build_default_tools
from agent_demo.llm import ScriptedLLMClient
from agent_demo.runtime import AgentRuntime
from agent_demo.schemas import AgentConfig


def test_runtime_executes_tools_until_final_answer(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("demo project", encoding="utf-8")
    llm = ScriptedLLMClient(
        [
            {
                "reason": "inspect files",
                "tool_name": "list_files",
                "tool_args": {"path": "."},
            },
            {
                "reason": "finish",
                "tool_name": "final_answer",
                "tool_args": {"answer": "done"},
            },
        ]
    )
    runtime = AgentRuntime(
        llm=llm,
        tools=build_default_tools(tmp_path),
        config=AgentConfig(max_steps=5, workspace_root=str(tmp_path)),
    )

    answer = runtime.run("inspect the project")

    assert answer == "done"
    assert runtime.last_state is not None
    assert len(runtime.last_state.steps) == 2
    assert runtime.last_state.steps[0].action.tool_name == "list_files"


def test_runtime_recovers_from_invalid_json(tmp_path: Path) -> None:
    llm = ScriptedLLMClient(
        [
            "not json",
            {
                "reason": "finish",
                "tool_name": "final_answer",
                "tool_args": {"answer": "recovered"},
            },
        ]
    )
    runtime = AgentRuntime(
        llm=llm,
        tools=build_default_tools(tmp_path),
        config=AgentConfig(max_steps=3, workspace_root=str(tmp_path)),
    )

    answer = runtime.run("finish after bad output")

    assert answer == "recovered"
    assert runtime.last_state is not None
    assert runtime.last_state.errors


def test_runtime_stops_at_max_steps(tmp_path: Path) -> None:
    llm = ScriptedLLMClient(
        [
            {
                "reason": "loop",
                "tool_name": "list_files",
                "tool_args": {"path": "."},
            },
            {
                "reason": "loop",
                "tool_name": "list_files",
                "tool_args": {"path": "."},
            },
        ]
    )
    runtime = AgentRuntime(
        llm=llm,
        tools=build_default_tools(tmp_path),
        config=AgentConfig(max_steps=2, workspace_root=str(tmp_path)),
    )

    answer = runtime.run("never final")

    assert answer == "Reached max steps before the task was completed."
    assert runtime.last_state is not None
    assert len(runtime.last_state.steps) == 2

