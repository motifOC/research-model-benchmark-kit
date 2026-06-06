# Benchmark Philosophy

This kit evaluates deployments, not abstract models.

The relevant unit is:

```text
model + quantization + inference engine + endpoint + task pack
```

That distinction matters because practical failures often come from the
deployment path rather than the base model: chat templates, streaming behavior,
tool-call parsers, quantization, memory pressure, or server compatibility.

## Layered Evaluation

1. Pre-test research: model cards, issue trackers, public benchmarks, known
   engine problems.
2. Smoke tests: endpoint health, basic generation, throughput sanity.
3. Property tests: bounded reasoning, calibration, tool-call fidelity.
4. Real-task evaluation: private task packs supplied by the user.

## What This Is Not

- Not a leaderboard.
- Not a substitute for public benchmarks.
- Not a claim that one model is generally better than another.
- Not a reason to publish private research data.

The intended output is a decision: whether a deployment is worth using for a
specific local workflow.

