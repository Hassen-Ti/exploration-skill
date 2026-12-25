# exclusion-exploration

**A Claude Code plugin that keeps asking "what is missing?", never adds the same thing twice, and grows a map of everything it finds.**

![Four moments of a run: the heatmap fills up from round to round, and stops at the number of rounds asked for](assets/heatmap.png)

*A real `5x30` run, asked in French: "every type of chart and diagram that exists". One block is a category, one square is an entry. Pink is being checked, a white outline was added last, and a lighter square is better proven. Select a square to read it.*

## How it works

You give two numbers: **how many rounds, and how many new cells each round must bring**. `10x30` is 10 rounds of 30, so 300 entries at the end.

```mermaid
flowchart LR
    Q([Your subject]) --> A[Agent 1<br/>what is missing?]
    A --> C[Agent 2<br/>already on the list?]
    C -->|yes| D[Rejected]
    C -->|no| G[(Added to the heatmap<br/>and to the list)]
    G -->|next round| A
    G -->|last round| R([Page + list])
```

It is sampling without replacement: what was drawn, kept or rejected, never comes back.

- **Two fresh agents per round.** The first receives the whole exclusion list and says what is missing. The second compares each answer with that list by meaning, not by name: it must name the closest entry and say what differs.
- **A script judges nothing.** It counts, keeps the list and draws. An agent that did not read the whole list is refused.

When entries are dropped, the same round asks again for the ones still missing. The heatmap fills up while you watch: categories sit side by side, few and broad (15 at most), and the squares get smaller as the total grows.

## Is it worth it?

Measured on **version 3** (one agent per angle, 12 ideas in all), with and without the plugin, scored by judges who did not know the source. The current version has not been compared yet:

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

You already have a list? Give the file, one `name — [category]` per line, and it goes on from there:

```
/exclusion-exploration 5x30 What is missing from my list of charts? ./charts.txt
```

It also starts by itself when you ask for exhaustive coverage: "every cause of…", "what did we miss in this plan?", "toutes les failles de…".

| Level | Rounds x new cells | Agent calls |
|---|---|---|
| `quick` | 2 x 6 = 12 | 4–12 |
| `standard` (default) | 10 x 30 = 300 | 20–60 |
| your size, such as `5x20` | up to 100 rounds, up to 50 cells each | 2 per round, up to 6 |

Measured in clean sessions, at API list prices:

| Run | Result | Time and price |
|---|---|---|
| `5x30`, every type of chart and diagram | 150 entries in 9 categories, `+30` at each of the 5 rounds, then it stopped | 9 min 10 s, $3.49 |
| the same 150, compared by hand with a separate catalogue of 450 that the agents never saw | 136 are in it, 14 are not | |
| `1x10` from a list of 330 chart types | 10 new entries | 2 min 18 s, $1.38 |
| a trap for the second agent: 10 entries prepared by hand | rejected the 6 known charts under another name ("80/20 curve" for the Pareto chart) and the invented one, kept the 3 new ones | $0.43 |

The last round was still full each time: that is what was asked for, not all there is. `10x30` has not been measured.

If you give no size, Claude proposes one and waits for your answer. The page is in English or French.

## What enters the grid

A flaw, a cause, a risk, a hypothesis, an algorithm, a formula, or simply one of the things to list. **You can adjust the criteria**: only `new` is fixed, and one "no" rejects an entry.

| subject | criteria, besides `new` |
|---|---|
| a list of things | does it really exist, under a recognised name? has it its own form or use? |
| flaws, causes, risks, ideas | precise? specific to the subject? grounded in a source or a reasoning? useful? |

The others get a score, **value (1 to 3) x reliability**: verified 1, probable 0.5, not verified 0.25, refuted 0.

## When it stops

After the number of rounds you gave. Rounds follow one another without a question; stop earlier, or say "3 more rounds" at any time, even after the end. A round that cannot find its cells closes short and shows it: `+30, +30, +22`. The plugin never claims to have found everything, because nobody can prove that.

## What you get

| File | Content |
|---|---|
| `grid.html` | the page above: live while the agents work, then for each entry what it is, what to do and the proof |
| `list.txt` | everything found, one numbered line per entry |

<details>
<summary><b>How it stays reliable</b></summary>

- The state lives on disk, and a script applies the rules: the agents answer yes or no, the script keeps, scores and counts.
- The script re-opens every quoted line of a file before delivery, and downgrades an idea whose proof is gone.
- A source that could not be read is said on the page, which then never passes for complete.
- 157 tests: `python3 -m unittest discover -s tests`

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
