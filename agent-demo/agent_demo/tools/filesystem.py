from __future__ import annotations

from pathlib import Path

from agent_demo.schemas import ToolResult
from agent_demo.tools.base import Tool


class WorkspacePathMixin:
    def __init__(self, workspace_root: str | Path = ".") -> None:
        self.workspace_root = Path(workspace_root).resolve()

    def resolve_workspace_path(self, path: str | Path = ".") -> Path:
        candidate = (self.workspace_root / path).resolve()
        if candidate != self.workspace_root and self.workspace_root not in candidate.parents:
            raise ValueError(f"Path escapes workspace: {path}")
        return candidate


class ListFilesTool(WorkspacePathMixin, Tool):
    name = "list_files"
    description = "List files and directories under a workspace path."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "default": "."},
        },
    }

    def run(self, path: str = ".") -> ToolResult:
        target = self.resolve_workspace_path(path)
        if not target.exists():
            return ToolResult(ok=False, content="", error=f"Path does not exist: {path}")
        if not target.is_dir():
            return ToolResult(ok=False, content="", error=f"Path is not a directory: {path}")

        entries = []
        for child in sorted(target.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
            kind = "dir" if child.is_dir() else "file"
            relative = child.relative_to(self.workspace_root)
            entries.append(f"{kind}\t{relative.as_posix()}")

        return ToolResult(ok=True, content="\n".join(entries) or "(empty directory)")


class ReadFileTool(WorkspacePathMixin, Tool):
    name = "read_file"
    description = "Read a UTF-8 text file from the workspace."
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": {"type": "string"},
        },
    }

    def __init__(self, workspace_root: str | Path = ".", max_chars: int = 4_000) -> None:
        super().__init__(workspace_root)
        self.max_chars = max_chars

    def run(self, path: str) -> ToolResult:
        target = self.resolve_workspace_path(path)
        if not target.exists():
            return ToolResult(ok=False, content="", error=f"File does not exist: {path}")
        if not target.is_file():
            return ToolResult(ok=False, content="", error=f"Path is not a file: {path}")

        text = target.read_text(encoding="utf-8", errors="replace")
        if len(text) > self.max_chars:
            text = text[: self.max_chars] + "\n...[truncated]"
        return ToolResult(ok=True, content=text)


class SearchTextTool(WorkspacePathMixin, Tool):
    name = "search_text"
    description = "Search for text in UTF-8 files under the workspace."
    input_schema = {
        "type": "object",
        "required": ["query"],
        "properties": {
            "query": {"type": "string"},
            "path": {"type": "string", "default": "."},
        },
    }

    def __init__(
        self,
        workspace_root: str | Path = ".",
        max_matches: int = 20,
        max_file_size: int = 512_000,
    ) -> None:
        super().__init__(workspace_root)
        self.max_matches = max_matches
        self.max_file_size = max_file_size

    def run(self, query: str, path: str = ".") -> ToolResult:
        if not query:
            return ToolResult(ok=False, content="", error="query must not be empty")

        root = self.resolve_workspace_path(path)
        if not root.exists():
            return ToolResult(ok=False, content="", error=f"Path does not exist: {path}")

        files = [root] if root.is_file() else [p for p in root.rglob("*") if p.is_file()]
        matches: list[str] = []

        for file_path in files:
            if len(matches) >= self.max_matches:
                break
            if file_path.stat().st_size > self.max_file_size:
                continue
            try:
                lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue

            for line_number, line in enumerate(lines, start=1):
                if query in line:
                    relative = file_path.relative_to(self.workspace_root).as_posix()
                    matches.append(f"{relative}:{line_number}: {line.strip()}")
                    if len(matches) >= self.max_matches:
                        break

        return ToolResult(ok=True, content="\n".join(matches) or "(no matches)")

