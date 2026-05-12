from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from typing import Any

from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import Tool
from langchain_openai import ChatOpenAI

try:
    from langchain_classic.agents import AgentExecutor, create_react_agent
except ImportError:  # LangChain < 1.0 compatibility.
    from langchain.agents import AgentExecutor, create_react_agent


WEATHER_CODE_TEXT = {
    0: "晴",
    1: "大部晴朗",
    2: "局部多云",
    3: "阴",
    45: "雾",
    48: "雾凇",
    51: "小毛毛雨",
    53: "中等毛毛雨",
    55: "大毛毛雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    80: "小阵雨",
    81: "中等阵雨",
    82: "强阵雨",
    95: "雷暴",
}

FALLBACK_LOCATIONS = {
    "北京": (39.9042, 116.4074, "北京"),
    "上海": (31.2304, 121.4737, "上海"),
    "广州": (23.1291, 113.2644, "广州"),
    "深圳": (22.5431, 114.0579, "深圳"),
    "杭州": (30.2741, 120.1551, "杭州"),
    "new york": (40.7128, -74.0060, "New York"),
    "london": (51.5072, -0.1276, "London"),
}


def _http_json(url: str, timeout: float = 8.0) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "mark0-langchain-react-agent/0.1"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _resolve_location(location: str) -> tuple[float, float, str]:
    normalized = location.strip()
    if not normalized:
        raise ValueError("请提供城市或地区名称。")

    lowered = normalized.lower()
    for key, value in FALLBACK_LOCATIONS.items():
        if key in lowered or key in normalized:
            return value

    query = urllib.parse.urlencode(
        {
            "name": normalized,
            "count": 1,
            "language": "zh",
            "format": "json",
        }
    )
    data = _http_json(f"https://geocoding-api.open-meteo.com/v1/search?{query}")
    results = data.get("results") or []
    if not results:
        raise ValueError(f"没有找到地点：{normalized}")

    first = results[0]
    display_name = first.get("name") or normalized
    country = first.get("country")
    admin = first.get("admin1")
    if admin and admin not in display_name:
        display_name = f"{display_name}, {admin}"
    if country and country not in display_name:
        display_name = f"{display_name}, {country}"

    return float(first["latitude"]), float(first["longitude"]), display_name


def query_weather(location: str) -> str:
    """Query current weather for a city or region."""
    try:
        latitude, longitude, display_name = _resolve_location(location)
        query = urllib.parse.urlencode(
            {
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                "timezone": "auto",
            }
        )
        data = _http_json(f"https://api.open-meteo.com/v1/forecast?{query}")
        current = data["current"]
        weather_code = int(current.get("weather_code", -1))
        weather_text = WEATHER_CODE_TEXT.get(weather_code, f"天气代码 {weather_code}")
        return (
            f"{display_name} 当前天气：{weather_text}，"
            f"气温 {current.get('temperature_2m')}°C，"
            f"湿度 {current.get('relative_humidity_2m')}%，"
            f"风速 {current.get('wind_speed_10m')} km/h。"
        )
    except Exception as exc:
        return f"天气查询失败：{exc}"


def build_llm() -> ChatOpenAI:
    model = os.getenv("OPENAI_MODEL") or os.getenv("MODEL_NAME") or "gpt-4o-mini"
    api_key = os.getenv("OPENAI_API_KEY") or "not-needed"
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("OPENAI_API_BASE")
    temperature = float(os.getenv("OPENAI_TEMPERATURE", "0"))

    kwargs: dict[str, Any] = {
        "model": model,
        "api_key": api_key,
        "temperature": temperature,
    }
    if base_url:
        kwargs["base_url"] = base_url
    return ChatOpenAI(**kwargs)


def build_agent(verbose: bool = False) -> AgentExecutor:
    tools = [
        Tool.from_function(
            func=query_weather,
            name="weather_query",
            description="查询某个城市或地区的当前天气。输入必须是地点名称，例如：北京、上海、New York。",
        )
    ]

    prompt = PromptTemplate.from_template(
        """你是一个简洁可靠的 ReAct Agent，可以使用工具回答问题。

你可以使用这些工具：
{tools}

请严格使用下面格式：

Question: 用户的问题
Thought: 判断下一步要做什么
Action: 要使用的工具名，必须是 [{tool_names}] 之一
Action Input: 传给工具的输入
Observation: 工具返回结果
... 以上 Thought/Action/Action Input/Observation 可以重复
Thought: 我已经知道最终答案
Final Answer: 给用户的最终答案

如果问题不需要工具，直接给出 Final Answer。

Question: {input}
Thought:{agent_scratchpad}"""
    )

    agent = create_react_agent(build_llm(), tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=verbose,
        handle_parsing_errors=True,
        max_iterations=int(os.getenv("AGENT_MAX_ITERATIONS", "5")),
        return_intermediate_steps=True,
    )


def print_trace(intermediate_steps: Any) -> None:
    if not intermediate_steps:
        print("[Trace] No tool calls.")
        return

    for index, step in enumerate(intermediate_steps, start=1):
        try:
            action, observation = step
        except Exception:
            print(f"[Step {index}] {step}")
            continue

        tool_input = action.tool_input
        if isinstance(tool_input, (dict, list)):
            tool_input_text = json.dumps(tool_input, ensure_ascii=False)
        else:
            tool_input_text = str(tool_input)

        print(f"[Step {index}]")
        print("Thought: [hidden]")
        print(f"Action: {action.tool}")
        print(f"Action Input: {tool_input_text}")
        print(f"Observation: {observation}")


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run a minimal LangChain ReAct weather agent.")
    parser.add_argument("question", nargs="*", help="Question to ask the agent.")
    parser.add_argument("--verbose", action="store_true", help="Print LangChain agent steps.")
    parser.add_argument("--trace", action="store_true", help="Print sanitized Thought/Action/Observation steps.")
    args = parser.parse_args(argv)

    question = " ".join(args.question).strip()
    if not question:
        question = input("User: ").strip()
    if not question:
        print("No question provided.", file=sys.stderr)
        return 2

    verbose = args.verbose or os.getenv("AGENT_VERBOSE", "").lower() == "true"
    trace = args.trace or os.getenv("AGENT_TRACE", "").lower() == "true"
    agent = build_agent(verbose=verbose)
    result = agent.invoke({"input": question})
    if trace:
        print_trace(result.get("intermediate_steps"))
    print(result["output"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
