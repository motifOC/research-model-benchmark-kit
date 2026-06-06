from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def ensure_run_dir(path: str) -> Path:
    run_dir = Path(path).expanduser().resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def post_json(url: str, payload: dict[str, Any], timeout: float = 120.0) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    started = time.time()
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer no-key-required",
        },
        method="POST",
    )
    meta: dict[str, Any] = {
        "url": url,
        "started_at": started,
        "elapsed_seconds": None,
        "ok": False,
        "error": None,
    }
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read().decode("utf-8")
            meta["elapsed_seconds"] = time.time() - started
            meta["status"] = response.status
            meta["ok"] = 200 <= response.status < 300
            return json.loads(text), meta
    except urllib.error.HTTPError as exc:
        meta["elapsed_seconds"] = time.time() - started
        meta["status"] = exc.code
        meta["error"] = exc.read().decode("utf-8", errors="replace")
        return None, meta
    except Exception as exc:
        meta["elapsed_seconds"] = time.time() - started
        meta["error"] = f"{type(exc).__name__}: {exc}"
        return None, meta


def get_json(url: str, timeout: float = 30.0) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    started = time.time()
    request = urllib.request.Request(
        url,
        headers={"Authorization": "Bearer no-key-required"},
        method="GET",
    )
    meta: dict[str, Any] = {
        "url": url,
        "started_at": started,
        "elapsed_seconds": None,
        "ok": False,
        "error": None,
    }
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read().decode("utf-8")
            meta["elapsed_seconds"] = time.time() - started
            meta["status"] = response.status
            meta["ok"] = 200 <= response.status < 300
            return json.loads(text), meta
    except urllib.error.HTTPError as exc:
        meta["elapsed_seconds"] = time.time() - started
        meta["status"] = exc.code
        meta["error"] = exc.read().decode("utf-8", errors="replace")
        return None, meta
    except Exception as exc:
        meta["elapsed_seconds"] = time.time() - started
        meta["error"] = f"{type(exc).__name__}: {exc}"
        return None, meta


def chat_url(endpoint: str) -> str:
    return endpoint.rstrip("/") + "/chat/completions"


def models_url(endpoint: str) -> str:
    return endpoint.rstrip("/") + "/models"


def extract_message(response: dict[str, Any] | None) -> dict[str, Any]:
    if not response:
        return {}
    try:
        return response["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        return {}


def parse_tool_args(message: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None, str | None]:
    try:
        call = message["tool_calls"][0]
        name = call["function"]["name"]
        args_raw = call["function"]["arguments"]
        args = json.loads(args_raw)
        return name, args, None
    except Exception as exc:
        return None, None, f"{type(exc).__name__}: {exc}"

