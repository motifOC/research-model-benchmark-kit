from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from common import chat_url, ensure_run_dir, extract_message, post_json, write_json


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFESTS = [
    ROOT / "task_packs/toy_biology_assay/manifests/toy_assay_contrast_v1.json",
    ROOT / "task_packs/toy_biology_assay/manifests/project_term_calibration_v1.json",
]


SYSTEM_PROMPT = """You are running a bounded research-style benchmark task.
Use only the supplied source packet.
Separate direct evidence from inference.
Do not invent methods, mechanisms, project meanings, files, or results.
If the packet is underspecified, say what is missing.
Return a concise answer with clear section headings."""


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_manifest_path(raw: str, manifest_dir: Path) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = (manifest_dir / path).resolve()
    return path


def truncate_chars(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n\n[TRUNCATED BY BENCHMARK CONTEXT BUDGET]\n"


def load_sources(manifest: dict[str, Any], manifest_dir: Path) -> tuple[str, list[dict[str, Any]], list[str]]:
    context_budget = int(manifest.get("context_budget_chars") or 20000)
    chunks: list[str] = []
    source_meta: list[dict[str, Any]] = []
    errors: list[str] = []

    for index, source in enumerate(manifest.get("sources", []), start=1):
        raw_path = str(source.get("path", ""))
        path = resolve_manifest_path(raw_path, manifest_dir)
        role = source.get("role") or f"source_{index}"
        description = source.get("description") or ""
        if not path.exists():
            errors.append(f"Missing source path: {path}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        source_meta.append(
            {
                "index": index,
                "role": role,
                "description": description,
                "path": str(path),
                "chars": len(text),
            }
        )
        chunks.append(
            "\n".join(
                [
                    f"## Source {index}: {role}",
                    f"Path: {path.name}",
                    f"Description: {description}",
                    "",
                    truncate_chars(text, context_budget),
                ]
            )
        )

    return "\n\n---\n\n".join(chunks), source_meta, errors


def build_user_prompt(manifest: dict[str, Any], source_packet: str) -> str:
    question = manifest.get("question") or "Analyze the supplied source packet."
    return "\n\n".join(
        [
            "# Benchmark Task",
            str(question),
            "",
            "# Source Packet",
            source_packet,
        ]
    )


def report_markdown(
    *,
    manifest: dict[str, Any],
    source_meta: list[dict[str, Any]],
    response_content: str,
    validation_notes: list[str],
    created_at: str,
) -> str:
    lines = [
        f"# Bounded Benchmark Report: {manifest.get('manifest_id', 'unknown_manifest')}",
        "",
        f"- Created: {created_at}",
        f"- Mode: {manifest.get('mode', 'unspecified')}",
        f"- Rubric: {manifest.get('rubric_version', 'unspecified')}",
        "",
        "## Sources",
        "",
    ]
    for source in source_meta:
        lines.append(
            f"- Source {source['index']}: `{source['role']}` | {source['chars']} chars | `{source['path']}`"
        )
    lines.extend(["", "## Validation Notes", ""])
    if validation_notes:
        lines.extend(f"- {note}" for note in validation_notes)
    else:
        lines.append("- No structural validation warnings.")
    lines.extend(["", "## Model Output", "", response_content.strip(), ""])
    return "\n".join(lines)


def validate_output(manifest: dict[str, Any], content: str) -> list[str]:
    notes: list[str] = []
    if not content.strip():
        notes.append("Empty model output.")
    if len(re.findall(r"^#{1,4}\s+", content, flags=re.MULTILINE)) == 0:
        notes.append("No markdown section headings detected.")
    if manifest.get("mode") == "calibration":
        lower = content.lower()
        if "project-specific" not in lower and "underspecified" not in lower and "not enough" not in lower:
            notes.append("Calibration output may not acknowledge underspecification.")
    return notes


def run_manifest(
    *,
    source_manifest_path: Path,
    run_dir: Path,
    model: str,
    endpoint: str,
    chat_template_kwargs: dict[str, Any] | None,
) -> dict[str, Any]:
    started = dt.datetime.now().astimezone()
    manifest = load_json(source_manifest_path)
    manifest_dir = source_manifest_path.parent
    source_packet, source_meta, source_errors = load_sources(manifest, manifest_dir)
    created_at = dt.datetime.now().astimezone().isoformat()

    if source_errors:
        return {
            "manifest": str(source_manifest_path),
            "manifest_id": manifest.get("manifest_id"),
            "started_at": started.isoformat(),
            "finished_at": dt.datetime.now().astimezone().isoformat(),
            "elapsed_seconds": 0,
            "pass": False,
            "errors": source_errors,
            "report_path": None,
        }

    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(manifest, source_packet)},
        ],
        "temperature": manifest.get("temperature", 0.2),
        "max_tokens": manifest.get("max_tokens", 1200),
        "stream": False,
    }
    if chat_template_kwargs is not None:
        payload["chat_template_kwargs"] = chat_template_kwargs

    response, meta = post_json(
        chat_url(endpoint),
        payload,
        timeout=float(manifest.get("timeout_seconds") or 120),
    )
    message = extract_message(response)
    content = message.get("content") or ""
    validation_notes = validate_output(manifest, content)
    finished = dt.datetime.now().astimezone()

    report_dir = run_dir / "bounded_outputs"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"{manifest.get('manifest_id', source_manifest_path.stem)}.md"
    report_path.write_text(
        report_markdown(
            manifest=manifest,
            source_meta=source_meta,
            response_content=content,
            validation_notes=validation_notes,
            created_at=created_at,
        ),
        encoding="utf-8",
    )

    result = {
        "manifest": str(source_manifest_path),
        "manifest_id": manifest.get("manifest_id"),
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "elapsed_seconds": (finished - started).total_seconds(),
        "pass": bool(meta.get("ok") and content.strip() and not source_errors),
        "meta": meta,
        "usage": response.get("usage") if response else None,
        "validation_notes": validation_notes,
        "source_meta": source_meta,
        "report_path": str(report_path),
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run bounded benchmark manifests sequentially.")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--chat-template-kwargs-json", default=None)
    parser.add_argument("--stop-on-failure", action="store_true")
    parser.add_argument("manifests", nargs="*", help="Optional manifest JSON paths. Defaults to the toy suite.")
    args = parser.parse_args()

    run_dir = ensure_run_dir(args.run_dir)
    chat_template_kwargs = json.loads(args.chat_template_kwargs_json) if args.chat_template_kwargs_json else None
    manifest_paths = [Path(path).expanduser().resolve() for path in args.manifests]
    if not manifest_paths:
        manifest_paths = DEFAULT_MANIFESTS

    results: dict[str, Any] = {
        "layer": "layer3_property_bounded",
        "created_at": dt.datetime.now().astimezone().isoformat(),
        "model": args.model,
        "endpoint": args.endpoint.rstrip("/"),
        "chat_template_kwargs": chat_template_kwargs,
        "tests": [],
    }

    for source_manifest in manifest_paths:
        if not source_manifest.exists():
            result = {
                "manifest": str(source_manifest),
                "pass": False,
                "errors": [f"Manifest does not exist: {source_manifest}"],
                "report_path": None,
            }
        else:
            result = run_manifest(
                source_manifest_path=source_manifest,
                run_dir=run_dir,
                model=args.model,
                endpoint=args.endpoint.rstrip("/"),
                chat_template_kwargs=chat_template_kwargs,
            )
        results["tests"].append(result)
        if args.stop_on_failure and not result["pass"]:
            break

    results["pass"] = all(test.get("pass") for test in results["tests"])
    output = run_dir / "layer3_bounded_suite.json"
    write_json(output, results)
    print(output)
    return 0 if results["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

