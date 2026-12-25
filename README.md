# exclusion-exploration

**A Claude Code plugin that keeps asking "what is missing?", never adds the same thing twice, and grows a map of everything it finds.**

![The final page: a heatmap with one row per category and one square per entry, and the selected entry beside it](assets/report.png)

*A real `3x10` run: "every type of chart that exists". One row is a category, one square is an entry, and a lighter square is better proven. Select a square to read it.*

## How it works

You give two numbers: **how many rounds, and how many new cells each round must bring**. `10x30` is 10 rounds of 30, so 300 entries at the end.

```mermaid
flowchart LR
    Q([Your subject]) --> A[1. A fresh agent:<br/>is anything missing?<br/>how many?]
    A --> F{2. Compare with<br/>the exclusion list}
    F -->|already there| D[Dropped]
    F -->|new| G[(3. Added to the grid<br/>and to the list)]
    G -->|next round| A
    G -->|last round| R([report.html])
```

It is sampling without replacement: what was drawn, kept or rejected, never comes back. Three locks hold the exclusion list:

1. every agent receives the whole list, and is refused if it did not read all of it;
2. a script drops every name already on the list, whatever its case, accents or plural;
3. a checker drops the same thing said in other words.

When entries are dropped, the same round asks again for the ones still missing. New categories add rows, new entries add squares, and the heatmap grows while you watch.

## Is it worth it?

Measured on **version 3** (one agent per angle, 12 ideas in all), with and without the plugin, scored by judges who did not know the source. Version 4 has not been compared yet:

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
/exclusion-exploration 10x30 List every type of chart that exists.
```

A better start also says what would make an idea useful, and what you already know:

```
/exclusion-exploration 3x10 Find the security flaws of my app in ./src.
Useful: anything that lets a user read another customer's data.
Already known: the missing rate limit.
```

It also starts by itself when you ask for exhaustive coverage: "every cause of…", "what did we miss in this plan?", "toutes les failles de…".

| Level | Rounds x new cells | Agent calls |
|---|---|---|
| `quick` | 2 x 6 = 12 | 4–12 |
| `standard` (default) | 10 x 30 = 300 | 20–60 |
| your size, such as `5x20` | up to 100 rounds, up to 50 cells each | 2 per round, up to 6 |

One run was measured, the `3x10` run shown above: 30 entries, no repeat, 29 verified against a quoted source, in **3 min 48 s for $2.20** (API list price). The last round was still full, so 30 is what was asked for, not all there is. `10x30` has not been measured.

If you give no size, Claude proposes one and waits for your answer. The page is in English or French.

## What enters the grid

A flaw, a cause, a risk, a hypothesis, an algorithm, a formula, or simply one of the things to list. One "no" below rejects it:

| criterion | question |
|---|---|
| precise | One thing, clearly named? |
| new | Absent from the list, even in other words? |
| specific | An answer to this question, not something true of any subject? |
| grounded | A source you can open, or reasoning you can check? |
| useful | Would you act differently, or miss it if it were absent? |

The others get a score, **value (1 to 3) x reliability**: verified 1, probable 0.5, not verified 0.25, refuted 0.

## When it stops

After the number of rounds you gave. Rounds follow one another without a question; stop earlier, or say "3 more rounds" at any time, even after the report. A round that cannot find its cells closes short and shows it: `+30, +30, +22`. The plugin never claims to have found everything, because nobody can prove that.

## What you get

| File | Content |
|---|---|
| `report.html` | the page above: the heatmap, and for each entry what it is, what to do and the proof |
| `report.md` | the audited text and the full list |
| `grid.html` | the heatmap growing while the agents work |

<details>
<summary><b>How it stays reliable</b></summary>

- The state lives on disk, and a script applies the rules: the checker answers yes or no, the script compares, keeps, scores and counts.
- The script re-opens every quoted line of a file before delivery, and downgrades an idea whose proof is gone.
- A source that could not be read is named in the report, which then never passes for complete.
- Every way of stopping, budget and failure included, ends with a report.
- 152 tests: `python3 -m unittest discover -s tests`

An earlier method, with angles frozen at the start and mined over several rounds, is still there: ask for an "angle run". `SKILL.md` describes both.

</details>

<details>
<summary><b>Repository layout</b></summary>

```
.claude-plugin/     plugin.json, marketplace.json, icon.png
skills/exclusion-exploration/
  SKILL.md          the procedure
  prompts/          one file per role
  scripts/          ledger.py (state), grid.py (rounds, list, score), page.py (heatmap)
tests/              unit tests
evals/              claude plugin eval cases
bench/              measurements: protocol, prompts, results
runs/               the runs of the plugin on itself that led to version 2
```

</details>

## License

MIT
