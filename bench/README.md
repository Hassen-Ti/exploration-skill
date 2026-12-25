# Benchmark: with vs without the skill

Same question, same object, same model. Two arms:

1. **With the skill**: a full exclusion-exploration run (`ledger.py`, fresh subagents per role).
2. **Without**: one fresh session given `prompts/baseline.md`, asked to be exhaustive in one go.

A fresh comparator (`prompts/comparator.md`) then matches the two lists item by item.

| measure | how |
|---|---|
| extra ideas | `only in skill` and `only in baseline`, from the comparator |
| duplicates | inside each list, from the comparator (the skill's own judge also logs `DUP`) |
| verified | skill: `verified X of Y` in COVERAGE; baseline: none are verified |
| time | wall-clock time of each arm, from the agent notifications |
| tokens | sum of the `total_tokens` reported for every subagent of the arm |

Limits: one run per arm is a single sample, the comparator is itself a model, and the orchestrator's own tokens are not counted in the skill arm (only its subagents). Each result file states these limits.
