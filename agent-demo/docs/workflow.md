# agent-demo Workflow

```mermaid
flowchart TD
    A[用户输入目标] --> B[cli.py 解析参数]
    B --> C[创建 ToolRegistry]
    C --> C1[注册 list_files]
    C --> C2[注册 read_file]
    C --> C3[注册 search_text]
    C --> C4[注册 final_answer]

    B --> D[创建 LLMClient]
    B --> E[创建 AgentRuntime]
    E --> F[创建 AgentState]

    F --> G{是否超过 max_steps?}

    G -- 是 --> Z[返回: 达到最大步骤数]
    G -- 否 --> H[prompts.py 构造 messages]

    H --> I[把 goal + state summary + tools 描述交给 LLM]
    I --> J[LLM 返回文本]
    J --> K[runtime.py parse_action 解析 JSON]

    K --> L{Action 是否合法?}
    L -- 否 --> L1[记录错误到 State]
    L1 --> G

    L -- 是 --> M[根据 tool_name 查找工具]
    M --> N{工具是否存在?}
    N -- 否 --> N1[记录 Unknown tool 错误]
    N1 --> G

    N -- 是 --> O[执行 Tool.run]
    O --> P[得到 ToolResult / Observation]
    P --> Q[State 记录 StepRecord]

    Q --> R{是否 is_final?}
    R -- 是 --> S[返回最终答案]
    R -- 否 --> G
```

核心循环：

```text
Runtime 构造上下文
-> LLM 生成 action JSON
-> Runtime 解析 action
-> Tool 执行动作
-> State 记录 observation
-> Runtime 判断继续还是结束
```

`final_answer` 是一个特殊工具，所以“结束任务”也走统一的工具调用协议。
