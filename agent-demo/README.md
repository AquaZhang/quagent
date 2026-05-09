# agent-demo

This is a small teaching implementation of an agent.

It focuses on the smallest complete loop:

```text
goal -> runtime -> LLM text -> action JSON -> tool -> observation -> state -> repeat
```

## Structure

```text
agent_demo/
  cli.py          command line entry
  llm.py          LLM interface plus offline demo/test clients
  prompts.py      prompt construction
  runtime.py      agent loop
  schemas.py      shared data classes
  state.py        task-local state
  tools/
    base.py       tool interface and registry
    filesystem.py read-only filesystem tools
    final.py      final_answer tool
tests/
  test_runtime.py
  test_state.py
  test_tools.py
```

## Run

From this directory:

```powershell
python -m agent_demo "inspect this project"
```

The default demo LLM is rule-based, so it runs without an API key.

## Test

From this directory:

```powershell
python -m pytest
```

