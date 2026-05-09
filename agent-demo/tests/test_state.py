from agent_demo.schemas import AgentAction, ToolResult
from agent_demo.state import AgentState


def test_state_records_steps_and_errors() -> None:
    state = AgentState("inspect files")
    action = AgentAction(
        reason="look around",
        tool_name="list_files",
        tool_args={"path": "."},
    )
    result = ToolResult(ok=False, content="", error="boom")

    state.add_step(action, result)

    assert state.current_step == 1
    assert state.errors == ["boom"]
    summary = state.summary_for_llm()
    assert "inspect files" in summary
    assert "list_files" in summary
    assert "boom" in summary

