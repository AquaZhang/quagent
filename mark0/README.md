# Mark0 LangChain ReAct Agent

一个最小可运行的 LangChain ReAct agent 示例，模型调用兼容 OpenAI Chat Completions 格式，并内置一个天气查询工具。

## 安装

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r mark0\requirements.txt
```

## 配置

复制 `mark0\.env.example` 为项目根目录下的 `.env`，或直接设置环境变量：

```powershell
$env:OPENAI_API_KEY="your-api-key"
$env:OPENAI_MODEL="gpt-4o-mini"
$env:OPENAI_BASE_URL="https://api.openai.com/v1"
```

如果使用本地 OpenAI 兼容服务，把 `OPENAI_BASE_URL` 改成对应的 `/v1` 地址即可。

## 运行

```powershell
python mark0\react_weather_agent.py "北京现在天气怎么样？" --verbose
```

打印工具调用过程：

```powershell
python mark0\react_weather_agent.py "北京现在天气怎么样？" --trace
```

`--trace` 会显示每一步的 `Action` / `Action Input` / `Observation`，`Thought` 只保留占位符。

天气工具使用 Open-Meteo 的免 key API。网络不可用、地点解析失败或接口异常时，工具会把失败原因返回给 agent。
