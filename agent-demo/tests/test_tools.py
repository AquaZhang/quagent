from pathlib import Path

from agent_demo.tools.filesystem import ListFilesTool, ReadFileTool, SearchTextTool


def test_filesystem_tools_read_and_search_workspace(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("hello agent\nsecond line\n", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('hello agent')\n", encoding="utf-8")

    listing = ListFilesTool(tmp_path).run(".")
    assert listing.ok
    assert "README.md" in listing.content
    assert "src" in listing.content

    read = ReadFileTool(tmp_path).run("README.md")
    assert read.ok
    assert "hello agent" in read.content

    search = SearchTextTool(tmp_path).run("hello", ".")
    assert search.ok
    assert "README.md:1" in search.content
    assert "src/main.py:1" in search.content


def test_filesystem_tool_blocks_path_escape(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    result = ReadFileTool(tmp_path).run("../outside.txt")

    assert not result.ok
    assert "escapes workspace" in (result.error or "")

