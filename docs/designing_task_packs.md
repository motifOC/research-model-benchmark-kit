# Designing Task Packs

Use task packs to test the work you actually care about without exposing private
material.

## A Good Task Pack

- has a narrow purpose,
- uses stable versioned prompts and corpora,
- includes clear pass/fail or 0-4 scoring criteria,
- catches known failure modes,
- is cheap enough to run repeatedly,
- distinguishes evidence from inference.

## Suggested Private Pack Pattern

```text
private_task_packs/
  your_topic/
    corpus/
      task_packet_v1.md
    manifests/
      bounded_reasoning_v1.json
      calibration_v1.json
    rubrics/
      topic_specific_rubric_v1.md
```

Do not commit private task packs unless the corpus is safe to share.

## Useful Test Types

- Bounded reasoning from a supplied packet.
- Project-specific term calibration.
- Contradiction detection.
- Mechanistic or causal overreach detection.
- Tool-call format fidelity.
- Long-context degradation.

