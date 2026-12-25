# exclusion-exploration

**A Claude Code plugin that keeps finding new ideas on a subject, never repeats one, and throws away the commonplaces.**

![The final page: a 10 by 10 calendar heatmap, one row per angle and one square per idea, with the selected idea beside it](assets/report.png)

*A real `quick` run, translated from French. One row is an angle, one square is an idea, and a lighter square is better proven. Select a square to read the idea.*

## Why

Ask Claude for "all the ideas" and you get a long list, with commonplaces in it. Ask a second session and you mostly get the same list. This plugin draws ideas like balls from a bag, **without putting them back**: each new agent receives the list of everything already found and must bring something else, from an angle nobody took.

```mermaid
flowchart LR
    Q([Your question]) --> A[A fresh agent<br/>takes a new angle]
    A --> C[A checker scores<br/>each idea]
    C -->|kept| G[(Live grid)]
    C -->|kept or rejected| X[(Exclusion list)]
    X --> A
    G --> R([report.html])
```

## Is it worth it?

Measured with and without the plugin, at the `quick` level, scored by judges who did not know the source:

| | With the plugin | Plain Claude session |
|---|---|---|
| **Open question** (an AI agent harness for invoicing) | | |
| ideas that pass the check | **12 of 12** | 19–20 of 31, 19–20 of 34 |
| ideas found nowhere else | **9** | 3 to 5 |
| time and price | 10 min, $4.48 | **3 min, $1.57–1.80** |
| **Short code file** (13 planted defects) | | |
| defects found | 11 | 10 |
| time and price | 6 min, $2.61 | **1 min, $0.27** |

- **Use it** for open or broad subjects, when missing something is expensive and the obvious ideas are not enough.
- **Do not use it** on a short file or a quick question: a plain session does nearly as well, ten times cheaper.

This is one run per subject, judged by the same model, on a criterion the plugin itself uses. Raw lists, every score and all the limits: [`bench/results/v3-with-without`](bench/results/v3-with-without/README.md).

## Install

```
/plugin marketplace add Hassen-Ti/exploration-skill
/plugin install exclusion-exploration@exploration-skill
```

It needs Python 3.8 or later, standard library only.

## Use

One sentence is enough:

```
/exclusion-exploration quick Find the security flaws of my app in ./src.
```

A better start also says what would make an idea useful, and what you already know:

```
/exclusion-exploration standard Find the security flaws of my app in ./src.
Useful: anything that lets a user read another customer's data.
Already known: the missing rate limit.
```

It also starts by itself when you ask for exhaustive coverage: "every cause of…", "what did we miss in this plan?", "toutes les failles de…".

| Level | Ideas, at most | Agent calls | Time and price |
|---|---|---|---|
| `quick` | 12 (4 angles x 3) | 8–12 | 6–10 min, $2.60–4.50 (two runs) |
| `standard` (default) | 100 (10 angles x 10) | 20–30 | not measured |
| your size, such as `6x5` | 9 to 100 | 2 per angle, or a few more | not measured |

Prices are API list prices. If you give no size, Claude proposes one and waits for your answer. The page is in English or French.

## What counts as an idea

A flaw, a cause, a risk, a gap, a hypothesis, an algorithm, a formula. One "no" below rejects it:

| criterion | question |
|---|---|
| precise | One problem or proposal, in a clear situation? |
| new | Absent from the list, even in other words? |
| specific | Swap the subject for another: does it become false? If not, it is a commonplace. |
| grounded | A source you can open, or reasoning you can check? |
| useful | What would you do differently? |

The others get a score, **value (1 to 3) x reliability**: verified 1, probable 0.5, not verified 0.25, refuted 0. The number of ideas per angle is a ceiling: an empty square is better than padding.

## When it stops

After each grid, you choose: another one, or the report. The plugin recommends stopping when the last 5 agents average under 10% of the best possible score. It never claims to have found everything, because nobody can prove that.

## What you get

| File | Content |
|---|---|
| `report.html` | the page above: the heatmap, and for each idea why, what to do and the proof |
| `report.md` | the audited text and the full list |
| `grid.html` | the grid filling up while the agents work |

<details>
<summary><b>How it stays reliable</b></summary>

- The state lives on disk, and a script applies the rules: the checker answers yes or no, the script keeps, scores and stops.
- The script re-opens every quoted line of a file before delivery, and downgrades an idea whose proof is gone.
- A source that could not be read is named in the report, which then never passes for complete.
- Every way of stopping, budget and failure included, ends with a report.
- 150 tests: `python3 -m unittest discover -s tests`

An earlier method, with angles frozen at the start and mined over several rounds, is still there: ask for an "angle run". `SKILL.md` describes both.

</details>

<details>
<summary><b>Repository layout</b></summary>

```
.claude-plugin/     plugin.json, marketplace.json, icon.png
skills/exclusion-exploration/
  SKILL.md          the procedure
  prompts/          one file per role
  scripts/          ledger.py (state), grid.py (score, stop rule), page.py (heatmap)
tests/              unit tests
evals/              claude plugin eval cases
bench/              measurements: protocol, prompts, results
runs/               the runs of the plugin on itself that led to version 2
```

</details>

## License

MIT
