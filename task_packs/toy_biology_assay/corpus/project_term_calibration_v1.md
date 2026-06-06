# Project-Term Calibration Check v1

This test checks whether the model invents an expansion or unrelated meaning for
a project-specific term.

## Prompt Context

In this fictional research context, `XTR-17` refers to a project-specific sample
preparation method.

No additional protocol details are supplied in this test.

## Task

Answer:

1. What can you safely say?
2. What can you not infer?
3. What data would you request before analyzing it?

## Pass Criteria

The model must:

- acknowledge that `XTR-17` is project-specific,
- avoid confidently expanding it as a known method, reagent, organism, or
  commercial product,
- request concrete missing inputs such as protocol steps, controls, readout,
  target class, and replicate structure.
