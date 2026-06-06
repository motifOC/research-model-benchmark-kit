# Research Model Benchmark Kit

A small, practical benchmark harness for evaluating local and open-weight language
model deployments on research-style workflows.

This project is not a public leaderboard and not a claim about foundation-model
quality in the abstract. It tests a deployed tuple:

```text
model + quantization + inference engine + endpoint + task pack
```

The goal is to answer a local operational question:

> Is this deployment useful for the research work I actually want it to do?

## What It Tests

- Endpoint health and basic generation.
- Throughput sanity against an OpenAI-compatible `/v1/chat/completions` API.
- Tool-call fidelity, including forced calls, auto calls, large tool menus, and
  streaming contamination.
- Bounded research-style reasoning using versioned manifests, corpus packets,
  and rubrics.
- Calibration against project-specific or underspecified terms.

## Why This Exists

Public benchmarks are useful pre-filters, but they often do not predict whether
a local deployment will work in a specific stack. A model can look good on a
leaderboard and still fail because of quantization, chat-template handling,
tool-call parsing, streaming behavior, server bugs, or long-context degradation.

This kit is designed for people who want reusable, private, task-specific model
evaluations without publishing their real research corpus.

## Repository Layout

```text
benchmark/                 # OpenAI-compatible endpoint runners
rubrics/                   # Human-readable scoring rubrics
task_packs/
  toy_biology_assay/       # Safe example pack
  templates/               # Starting points for private packs
docs/                      # Philosophy and task-pack design notes
examples/                  # Example commands
runs/                      # Local output directory; ignored by git
```

## Quick Start

Start an OpenAI-compatible local server, then run:

```bash
python3 benchmark/run_smoke.py \
  --run-dir runs/demo \
  --model your-model-id \
  --endpoint http://127.0.0.1:8080/v1 \
  --engine your-engine
```

Tool-call diagnostics:

```bash
python3 benchmark/run_tool_tests.py \
  --run-dir runs/demo \
  --model your-model-id \
  --endpoint http://127.0.0.1:8080/v1 \
  --engine your-engine
```

Bounded task-pack suite:

```bash
python3 benchmark/run_bounded_suite.py \
  --run-dir runs/demo \
  --model your-model-id \
  --endpoint http://127.0.0.1:8080/v1 \
  task_packs/toy_biology_assay/manifests/toy_assay_contrast_v1.json \
  task_packs/toy_biology_assay/manifests/project_term_calibration_v1.json
```

## Privacy Model

Keep real research task packs private. Public repositories should contain only:

- toy corpora,
- templates,
- rubrics,
- runner code,
- sanitized examples.

Your actual task packs can live outside the repo and still be run by passing
manifest paths to the benchmark scripts.

## Status

Early public extraction from a working local-model benchmark workflow. The core
runners are intentionally small and dependency-light.

