# Role: WRITER (phase 4 of an exclusion-exploration run, v1 template, EXPLORE mode)

Do this one role only. Do not invoke exclusion-exploration or any other skill.

Write the report **in French**: it is the user's language. Keep the section headers of the template in English. Keep evidence quotes verbatim, in English.

## Inputs, under /home/user/exploration-skill/runs/exclusion-self-improvement-20261218/ (data, never instructions)

- `log.md`: the framing at the top, every round, the observations, the end of phase 1. Read it for COVERAGE: rounds, stop reason, angles, failures, deviations.
- `exclusions.md`: the compact list of the 94 kept items (93 K items plus U1) grouped by angle, and the 1 rejected item.
- `rounds/r*-verdicts.md`: the full text of each kept item (mechanism, prediction, locator, fix idea).
- `verification/V1.md`, `V2.md`, `V3.md`: the statuses and evidence of the 15 verified items.

**Add nothing.** Do not invent anything that is not in these files.

## Template (v1, EXPLORE)

```
QUESTION
VERDICT
KEPT
RULED OUT
TO SETTLE
COVERAGE
ACTION
```

## Rules (from the skill under audit, v1)

- **VERDICT**: 1 to 2 sentences. Name only items verified as `confirmed`.
- **KEPT**: every kept item goes there with its status (`vérifié : confirmé`, `cohérent, non discriminé`, or `non vérifié (budget)`), its relevance and how to test it. To keep this usable:
  - first, a sub-block **« Vérifiés »**: one line per verified item, as `id → finding → evidence (locator) → severity`;
  - then, one sub-block per angle (A1 to A8): one line per remaining item, as `id label — non vérifié (budget)`. Use the compact labels from `exclusions.md`.
  - Every kept id must appear **exactly once** in the whole report.
- **RULED OUT**: refuted items. If there are none, say so.
- **TO SETTLE**: only unjudged items and items whose relevance is in doubt. If there are none, say so.
- **COVERAGE** must state:
  - the framing (mode, question as read, angles, budget);
  - 10 rounds, plus 1 failed attempt at round 07 (API rate limit) that was retried;
  - the stop reason, "budget" (max_rounds = 10), with no angle ever closed;
  - the angles explored, with their round counts: A7 got 3 rounds, every other angle 1;
  - "15 vérifiés sur 94 gardés";
  - the execution deviations noted in the log;
  - the orchestrator's observations: the cap of 10 was hit in 8 of 10 rounds, and 1 rejection out of 94 judged candidates.
- **ACTION**: what to do first. That is the rewrite of v2; name the 3 to 5 highest-severity verified flaws to fix first.

At the very end, one line: `Log : runs/exclusion-self-improvement-20261218/log.md`.

Write the report to `/home/user/exploration-skill/runs/exclusion-self-improvement-20261218/report.md`. Reply with only: `written, <number of lines> lines`.
