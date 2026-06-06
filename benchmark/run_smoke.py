from __future__ import annotations

import argparse
import datetime as dt
import json
from typing import Any

from common import chat_url, ensure_run_dir, get_json, models_url, post_json, write_json


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local model smoke tests.")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--engine", required=True)
    parser.add_argument("--chat-template-kwargs-json", default=None)
    args = parser.parse_args()

    run_dir = ensure_run_dir(args.run_dir)
    chat_template_kwargs = json.loads(args.chat_template_kwargs_json) if args.chat_template_kwargs_json else None
    results: dict[str, Any] = {
        "layer": "layer2_smoke",
        "created_at": dt.datetime.now().astimezone().isoformat(),
        "engine": args.engine,
        "model": args.model,
        "endpoint": args.endpoint.rstrip("/"),
        "chat_template_kwargs": chat_template_kwargs,
        "tests": {},
    }

    models, meta = get_json(models_url(args.endpoint), timeout=10)
    models_pass = bool(meta.get("ok") and models and isinstance(models.get("data"), list))
    results["tests"]["s1_models"] = {
        "pass": models_pass,
        "meta": meta,
        "models": models,
    }

    basic_payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": "Say hi in three words."}],
        "temperature": 0,
        "max_tokens": 20,
        "stream": False,
    }
    if chat_template_kwargs is not None:
        basic_payload["chat_template_kwargs"] = chat_template_kwargs
    basic, basic_meta = post_json(chat_url(args.endpoint), basic_payload, timeout=60)
    basic_content = ""
    if basic:
        try:
            basic_content = basic["choices"][0]["message"].get("content") or ""
        except (KeyError, IndexError, TypeError):
            basic_content = ""
    results["tests"]["s2_basic_generation"] = {
        "pass": bool(basic_meta.get("ok") and basic_content.strip()),
        "meta": basic_meta,
        "content": basic_content,
        "usage": basic.get("usage") if basic else None,
    }

    throughput_prompt = "Repeat the following text back exactly: " + ("hello world. " * 200)
    throughput_payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": throughput_prompt}],
        "temperature": 0,
        "max_tokens": 100,
        "stream": False,
    }
    if chat_template_kwargs is not None:
        throughput_payload["chat_template_kwargs"] = chat_template_kwargs
    throughput, throughput_meta = post_json(chat_url(args.endpoint), throughput_payload, timeout=120)
    usage = throughput.get("usage", {}) if throughput else {}
    prompt_tps = usage.get("prompt_tps") or 0
    generation_tps = usage.get("generation_tps") or 0
    completion_tokens = usage.get("output_tokens") or usage.get("completion_tokens") or 0
    elapsed = throughput_meta.get("elapsed_seconds") or 0
    observed_generation_tps = generation_tps or (completion_tokens / elapsed if elapsed else 0)
    results["tests"]["s4_throughput"] = {
        "pass": bool(throughput_meta.get("ok") and completion_tokens > 0 and observed_generation_tps > 5),
        "meta": throughput_meta,
        "usage": usage,
        "observed_generation_tps": observed_generation_tps,
    }

    all_pass = all(test.get("pass") for test in results["tests"].values())
    results["pass"] = all_pass
    output = run_dir / "layer2_smoke.json"
    write_json(output, results)
    print(output)
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
