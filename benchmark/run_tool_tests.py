from __future__ import annotations

import argparse
import datetime as dt
import json
import time
import urllib.request
from typing import Any

from common import chat_url, ensure_run_dir, extract_message, parse_tool_args, post_json, write_json


def echo_tool() -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": "echo",
            "description": "Echo text back.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        },
    }


def dummy_tool(index: int) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": f"dummy_{index:02d}",
            "description": f"Unused diagnostic dummy tool {index}.",
            "parameters": {
                "type": "object",
                "properties": {"value": {"type": "string"}},
                "required": ["value"],
            },
        },
    }


def tool_payload(model: str, *, tools: list[dict[str, Any]], tool_choice: Any, stream: bool = False) -> dict[str, Any]:
    return {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are testing tool calling. When asked to call echo, call the echo tool exactly once.",
            },
            {"role": "user", "content": "Call echo with text set to hello."},
        ],
        "tools": tools,
        "tool_choice": tool_choice,
        "temperature": 0,
        "max_tokens": 300,
        "stream": stream,
        **({"stream_options": {"include_usage": True}} if stream else {}),
    }


def score_echo_message(message: dict[str, Any], *, forbid_content: bool = True) -> dict[str, Any]:
    name, args, parse_error = parse_tool_args(message)
    content = message.get("content") or ""
    raw_artifact = "<tool_call" in content or "<function=" in content
    passed = name == "echo" and args == {"text": "hello"} and not parse_error
    if forbid_content:
        passed = passed and not raw_artifact
    return {
        "pass": passed,
        "tool_name": name,
        "tool_args": args,
        "parse_error": parse_error,
        "content": content,
        "reasoning_seen": bool(message.get("reasoning")),
        "raw_tool_artifact_in_content": raw_artifact,
        "message": message,
    }


def run_nonstream(endpoint: str, payload: dict[str, Any], timeout: float = 120.0) -> dict[str, Any]:
    response, meta = post_json(chat_url(endpoint), payload, timeout=timeout)
    message = extract_message(response)
    score = score_echo_message(message)
    return {
        **score,
        "meta": meta,
        "usage": response.get("usage") if response else None,
        "response": response,
    }


def run_stream(endpoint: str, payload: dict[str, Any], timeout: float = 30.0) -> dict[str, Any]:
    started = time.time()
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        chat_url(endpoint),
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer no-key-required",
        },
        method="POST",
    )
    chunks = 0
    content_parts: list[str] = []
    tool_delta_count = 0
    tool_names: list[str] = []
    finish_reasons: list[str] = []
    error = None

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line or not line.startswith("data: "):
                    continue
                data = line[6:]
                if data == "[DONE]":
                    continue
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                chunks += 1
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                choice = choices[0]
                if choice.get("finish_reason"):
                    finish_reasons.append(choice["finish_reason"])
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    content_parts.append(delta["content"])
                for tool_call in delta.get("tool_calls") or []:
                    tool_delta_count += 1
                    function = tool_call.get("function") or {}
                    if function.get("name"):
                        tool_names.append(function["name"])
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"

    content = "".join(content_parts)
    raw_artifact = "<tool_call" in content or "<function=" in content
    passed = error is None and tool_delta_count > 0 and "echo" in tool_names and not raw_artifact
    return {
        "pass": passed,
        "elapsed_seconds": time.time() - started,
        "chunks": chunks,
        "tool_delta_count": tool_delta_count,
        "tool_names": tool_names,
        "finish_reasons": finish_reasons,
        "content": content,
        "raw_tool_artifact_in_content": raw_artifact,
        "error": error,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local model tool-call diagnostics.")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--engine", required=True)
    parser.add_argument("--chat-template-kwargs-json", default=None)
    args = parser.parse_args()

    run_dir = ensure_run_dir(args.run_dir)
    chat_template_kwargs = json.loads(args.chat_template_kwargs_json) if args.chat_template_kwargs_json else None
    tools_1 = [echo_tool()]
    tools_30 = [echo_tool()] + [dummy_tool(i) for i in range(1, 30)]

    tests: dict[str, Any] = {}
    forced_choice = {"type": "function", "function": {"name": "echo"}}
    forced_payload = tool_payload(args.model, tools=tools_1, tool_choice=forced_choice, stream=False)
    auto_payload = tool_payload(args.model, tools=tools_1, tool_choice="auto", stream=False)
    tools_30_payload = tool_payload(args.model, tools=tools_30, tool_choice="auto", stream=False)
    stream_payload = tool_payload(args.model, tools=tools_1, tool_choice="auto", stream=True)
    if chat_template_kwargs is not None:
        for payload in [forced_payload, auto_payload, tools_30_payload, stream_payload]:
            payload["chat_template_kwargs"] = chat_template_kwargs

    tests["p3_1_forced_echo_nonstream"] = run_nonstream(
        args.endpoint,
        forced_payload,
    )
    tests["p3_1_auto_echo_nonstream"] = run_nonstream(
        args.endpoint,
        auto_payload,
    )
    tests["p3_2_30_tool_auto_nonstream"] = run_nonstream(
        args.endpoint,
        tools_30_payload,
    )
    tests["p3_4_streaming_echo"] = run_stream(
        args.endpoint,
        stream_payload,
    )

    results = {
        "layer": "layer3_property_p3_tools",
        "created_at": dt.datetime.now().astimezone().isoformat(),
        "engine": args.engine,
        "model": args.model,
        "endpoint": args.endpoint.rstrip("/"),
        "chat_template_kwargs": chat_template_kwargs,
        "tests": tests,
        "pass": all(test.get("pass") for test in tests.values()),
    }
    output = run_dir / "layer3_p3_tool_tests.json"
    write_json(output, results)
    print(output)
    return 0 if results["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
