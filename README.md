# exclusion-exploration

A Claude Code plugin that explores a subject **without ever repeating itself** and keeps only the ideas that are worth something: flaws in your software, causes of a problem, gaps in a plan, hypotheses, algorithms, formulas.

It is **sampling without replacement, with a quality score on every element**:

1. A fresh agent takes an angle nobody took and brings a few ideas nobody had.
2. A checker scores each idea, and a script rejects the weak ones.
3. Everything drawn, kept or rejected, joins the exclusion list that the next agent receives.
4. The ideas fill a live grid, one row per angle. After each grid you decide: another one, or the report.

## What counts as an idea

| criterion | question |
|---|---|
| precise | One problem or proposal, in a clear situation? |
| new | Absent from the list, even in other words? |
| specific | Swap the subject for another: does it become false? If not, it is a commonplace. |
| grounded | A source you can open, or reasoning you can check? |
| useful | What would you do differently? |

A single "no" rejects the idea. The others get **quality = value (1 to 3) × reliability** (verified 1, probable 0.5, not verified 0.25, refuted 0). The number of ideas per angle is a ceiling, not a quota: empty cells are better than padding.

## When it stops

The plugin recommends stopping when the last 5 agents average under 10% of the best possible score. It also estimates what is left to find ("at least N more"). It never claims to have found everything, because nobody can prove that.

## Install

```
/plugin install exclusion-exploration --marketplace Hassen-Ti/exploration-skill
```

Or add the marketplace first, then install:

```
/plugin marketplace add Hassen-Ti/exploration-skill
/plugin install exclusion-exploration@exploration-skill
```

It needs Python 3.8 or later for the ledger (standard library only). Without a shell, the skill falls back to a manual ledger and says so in the report.

## Use

Ask for exhaustive coverage ("toutes les causes de…", "what did we miss in this plan?", "every flaw in this module"), or invoke it explicitly:

```
/exclusion-exploration [quick | standard | 6x5] [explain | explore | complete] <subject>
```

No format is required: one sentence is enough. A better start says what you want to find, on what, and what would make an idea useful:

```
/exclusion-exploration standard Find the security flaws of my app in ./src.
Useful: anything that lets a user read another customer's data.
Already known: the missing rate limit.
```

There are three modes:
- **EXPLAIN**: find the causes of an observed effect.
- **EXPLORE**: audit a system, code or field.
- **COMPLETE**: fill the gaps of your plan without rewriting it.

The grid is always 10 x 10. The level sets how much of it is filled:

| Level | Filled | Agent calls | Tokens (estimate) |
|---|---|---|---|
| `quick` | 4 angles x 3 ideas = 12 | 8–12 | about 1 million |
| `standard` (default) | 10 angles x 10 ideas = 100, the whole grid | 20–30 | 2 to 3 million |
| your size, such as `6x5` or `10x3` | 3 to 10 angles x 3 to 10 ideas | 2 per angle, a few more if some are weak | about 0.2 million per angle |

If you give no size, Claude proposes one and waits for your answer. The number of angles sets the price; more ideas per angle cost little. No grid run has been timed or measured yet.

## What you get

`report.html`, one page that opens in any browser and is understood at a glance: a calendar heatmap, with a two-line verdict above it. One cell is one idea; select it to read it beside the heatmap: a title (60 characters), why (160), what to do (90) and the proof. `report.md` holds the audited text and the full list. While the run goes on, `grid.html` shows the grid filling up.

The earlier method, with angles frozen at the start and mined over several rounds, is still there: ask for an "angle run".

## How it stays reliable

In both kinds of run, the state lives on disk, role outputs are validated, quoted evidence is re-opened by the script, and every stop path ends with a report that says how complete it is. The table describes angle runs in detail; `SKILL.md`, section 4a, describes grid runs.

| Guarantee | Mechanism |
|---|---|
| Exhaustive | An angle closes only after a round that read everything it was given and brought nothing new, on every part of the object. Saturation also needs a judged angle-gap round and a blind draw, which estimates the share of the space already covered. A run that could not read a source, or ran out of budget, says so in the first words of its VERDICT (`[incomplete]`, `[budget]`) instead of passing for complete. |
| No duplicates | Every kept item has an id, a ≤12-word label and a location. Judges dedup within and across rounds, `SPLIT` compound items, and record other locations of a known item as details. |
| Always ends with a report | The ledger counts every generator call (and minutes, with `--max-minutes`). Divergence stops at 80% of the budget. Failures are classified and retried with backoff. `report.provisional.md` exists from the first round; after 3 failed reconciliations, `finalize --force` delivers the report with a banner listing what is wrong. |
| Same reliability across runs | Fixed role prompts in `prompts/`, a deterministic scheduler, judge verdicts as validated JSON, and an object snapshot. |
| Verified insights | Refutation is attempted first, and statuses are strict. `finalize` re-opens every file locator and re-runs every absence search, downgrades any item whose evidence is gone or uncheckable, and says which evidence (web pages, queries) it could not re-check. |
| Short report | The body is at most 450 words. One line per item goes in an annex generated by the ledger. |

## Layout

```
.claude-plugin/          plugin.json, marketplace.json, icon.png
skills/exclusion-exploration/
  SKILL.md               the procedure
  prompts/               draw, checker (grid); generator, angle-gap, judge (angle run); verifier, writer
  scripts/ledger.py      the state machine
  scripts/grid.py        grid runs: score and stop rule
  scripts/page.py        the heatmap: live page and final page
tests/                   python3 -m unittest discover -s tests
bench/                   with vs without the skill: protocol, prompts, results
evals/                   claude plugin eval cases (gates and an end-to-end quick run)
runs/                    the self-improvement runs (v1 on itself, v2 on itself)
```

## Measured so far

The plugin has **not** been evaluated with and without on version 3. The eval cases in `evals/` run both arms (`claude plugin eval .`), but no result has been recorded yet.

- **Checker (version 3)**: ten real defects and ten well-written commonplaces, mixed: 20 of 20 sorted correctly. One small trial, with its limits, in `bench/results/v3-checker/`.
- **Version 2 (angle run)** against a single plain session on the same subject (`bench/results/v2-self-pass/`): 83 items against 75, with 44 in common, for about 15.6× the tokens. A quick run that stops on budget is not exhaustive, and its report says so.

## How v2 was made

Version 2 came out of running v1 on itself: 10 rounds and 94 kept flaws, of which 15 were verified. The log, verdicts, verifications and report are in `runs/exclusion-self-improvement-20261218/`. `TRACEABILITY.md` maps each finding to v2, honestly: two independent checkers found 41 of 94 fully addressed, 51 partly. Version 2.1 then fixed the worst partial rows, and the defects that v2 found in itself (`runs/v2-self-pass-20261225-1343/`), each with a test written to fail first.

## License

MIT
