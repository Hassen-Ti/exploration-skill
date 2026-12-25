# Benchmark — v2 self-pass subject

Subject: "Which flaws, gaps or risks in exclusion-exploration v2 (SKILL.md, prompts, ledger.py) can stop a run from delivering an exhaustive, duplicate-free exploration that ends in a short report of verified insights?" Same snapshot for both arms (`runs/v2-self-pass-20261225-1343/object/`, 2,220 lines), same model.

| arm | calls | tokens | time | items | verified | duplicates | filler |
|---|---|---|---|---|---|---|---|
| with skill (quick profile) | 21 subagents | 3,441,792 | 91 min of agent time; about 80 min wall clock (one 4-generator wave and two verifiers ran in parallel) | 83 | 9 (saved checks, re-checked by `finalize`) | 0 | 0 |
| without (one session, `bench/prompts/baseline.md`) | 1 | 220,875 | 12.7 min | 75 | 0 (a few parser checks done inline, none recorded as evidence) | 0 | 0 |

Comparison (`comparison.md`, one fresh comparator):

- 44 shared, 39 only in the skill, 31 only in the baseline;
- union of 114 items: the skill found 73%, the baseline 66%.

Per-role figures are in `runs/v2-self-pass-20261225-1343/metrics.md`.

## Reading

- **Recall:** +8 items (+11%) for about **15.6× the tokens** and about 6× the wall-clock time. The skill found 39 items the baseline missed. The baseline found 31 that the skill missed (listed in `comparison.md`).
- **Not exhaustive.** This quick run stopped on `budget`, with all 5 angles still open: every round was still productive. The skill's own rule says such a run is incomplete, and its report says so ("Incomplet : arrêt sur budget"). The 31 baseline-only items confirm it.
- **What the cost buys:**
  - verified findings with saved check outputs, re-checked at the end (9 of 83);
  - a duplicate-free ledger with ids, angles and locations;
  - a report that states its own gaps;
  - a resumable state (`extend`).

  The baseline delivers none of these, but it is far cheaper for raw recall.
- **Defects found:** the skill's run found and confirmed real defects, all fixed in v2.1 with failing-first tests. Two of them happened live during the run: a generator declared a full read of 1,863 lines out of 2,220, and a role wrote `__pycache__` into the snapshot.

## Limits

- One run per arm: a single sample, no variance estimate.
- The comparator is a model, and several matches are judgement calls (its notes say which).
- The orchestrator's own tokens are not counted in the skill arm (only its subagents).
- The subject is the skill itself, and the orchestrator was the session that wrote v2.
- Quick profile only. A fair test of exhaustiveness needs the standard profile, ≥ 3 runs per arm and a user's real subject.
