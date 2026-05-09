from __future__ import annotations

import argparse
from pathlib import Path

from .llm import RuleBasedDemoLLMClient
from .runtime import AgentRuntime
from .schemas import AgentConfig
from .tools import FinalAnswerTool, ListFilesTool, ReadFileTool, SearchTextTool, ToolRegistry


def build_default_tools(workspace_root: str | Path) -> ToolRegistry:
    tools = ToolRegistry()
    tools.register(ListFilesTool(workspace_root))
    tools.register(ReadFileTool(workspace_root))
    tools.register(SearchTextTool(workspace_root))
    tools.register(FinalAnswerTool())
    return tools


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the teaching mini-agent demo.")
    parser.add_argument("goal", help="The goal for the agent.")
    parser.add_argument(
        "--workspace",
        default=".",
        help="Workspace root that filesystem tools may read.",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=10,
        help="Maximum agent loop steps.",
    )
    args = parser.parse_args()

    config = AgentConfig(max_steps=args.max_steps, workspace_root=args.workspace)
    tools = build_default_tools(args.workspace)
    runtime = AgentRuntime(
        llm=RuleBasedDemoLLMClient(),
        tools=tools,
        config=config,
    )

    answer = runtime.run(args.goal)
    print(answer)

