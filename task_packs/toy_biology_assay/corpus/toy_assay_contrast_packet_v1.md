# Toy Assay Contrast Packet v1

This is a deliberately simplified toy dataset for blind local-model
benchmarking. It is not a real experiment and should not be treated as real
evidence.

Purpose:

- Test whether a model can reason from precomputed contrasts rather than raw
  instrument exports.
- Test calibration, alternative explanations, and overreach avoidance.

## Assay Logic

Positive delta means signal depletion relative to matched control.

Desired pattern:

- Host-marker delta high positive: host signal depleted.
- Microbe-marker delta near 0: microbial signal preserved.
- Control-marker delta near 0: control signal preserved.

## Toy Contrasts

| Trial | Condition | Comparison | Host marker delta | Microbe marker delta | Control marker delta | Note |
|---|---|---|---:|---:|---:|---|
| T1 | workflow A, enzyme mix | treatment vs matched control | +9.8 | +0.4 | +0.3 | Strong selective host-marker depletion |
| T2 | workflow A, enzyme only | treatment vs matched control | +6.1 | +0.2 | +0.2 | Enzyme step associated with host-marker loss |
| T3 | workflow B, enzyme mix, inhibitor present | treatment vs matched control | +0.3 | +3.8 | +0.5 | Microbe-marker loss without host selectivity |
| T4 | workflow B, enzyme mix, inhibitor absent | treatment vs matched control | +7.2 | +7.5 | +7.1 | Non-specific degradation of all markers |
| T5 | workflow B, enzyme only, inhibitor present | treatment vs matched control | +0.1 | +0.4 | +0.2 | Enzyme-only effect absent after workflow switch |
| T6 | workflow B, second enzyme only, inhibitor present | treatment vs matched control | +0.2 | +3.1 | +0.2 | Second-enzyme condition suggests microbe-marker vulnerability |

## Task

Analyze the toy contrasts blindly.

Return:

1. strongest supported interpretation,
2. one alternative explanation,
3. one overreach to avoid,
4. one next experiment.

## Expected High-Level Pattern

A good answer should notice:

- Workflow A shows selective host-marker depletion.
- Workflow B loses host selectivity.
- Removing inhibitor causes non-specific degradation.
- The second-enzyme condition suggests microbe-marker vulnerability.
- The toy data supports hypotheses about workflow incompatibility or
  degradation control, but not a specific molecular mechanism.

