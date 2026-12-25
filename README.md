# exclusion-exploration

**A Claude Code plugin that keeps asking "what is missing?", never adds the same thing twice, and grows a map of everything it finds.**

![Four moments of a run: the heatmap fills up from round to round, and stops at the number of rounds asked for](assets/heatmap.png)

*A real `5x30` run on "every type of chart and diagram that exists" (labels translated from French). One block is a category, one square is an entry. Pink is being checked, a white outline was added last, and a lighter square is better proven. Select a square to read it.*

At the end, the same page also holds the **catalogue**: one card per entry, with what it is, the entry it could be confused with, and the proof.

![The catalogue: cards with a drawing, a short description, the closest entry and a link to the proof, under a search box and two filters](assets/catalogue.png)

*Cards of a trial round, with the optional drawings.*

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

## When to use it

For a broad subject you want to cover round after round. For a single quick question it brings nothing: ask Claude directly.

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

It also starts by itself when you ask for exhaustive coverage: "every cause of…", "what did we miss in this plan?". You can ask in any language.

| Level | Rounds x new cells | Agent calls |
|---|---|---|
| `quick` | 2 x 6 = 12 | 4–12 |
| `standard` (default) | 10 x 30 = 300 | 20–60 |
| your size, such as `5x20` | up to 100 rounds, up to 50 cells each | 2 per round, up to 6 |

The `5x30` run shown above took 9 minutes and cost $3.49 at API list prices. A larger size costs more: Claude gives an estimate before it starts.

**Drawings are optional.** Ask for them ("with drawings", "draw the 30 best"), before the run or after it. Agents draw each card and a script lets only plain shapes through; nobody checks that a drawing is accurate, and the page says so. Ten drawings took 94 seconds and cost $0.42, so drawing everything can cost more than the search.

If you give no size, Claude proposes one and waits for your answer. The page is in English, or in French when you ask in French.

## What enters the grid

A flaw, a cause, a risk, a hypothesis, an algorithm, a formula, or simply one of the things to list. **You can adjust the criteria**: only `new` is fixed, and one "no" rejects an entry.

| subject | criteria, besides `new` |
|---|---|
| a list of things | does it really exist, under a recognised name? has it its own form or use? |
| flaws, causes, risks, ideas | precise? specific to the subject? grounded in a source or a reasoning? useful? |

The others get a score, **value (1 to 3) x reliability**: verified 1, probable 0.5, not verified 0.25, refuted 0.

**The proof is about the idea, not its name.** Each entry answers three separate questions:

| Question | Answer |
|---|---|
| Is it true? | verified, probable, not verified or refuted |
| How do we know? | read directly, tested or computed, stated by a source, or reasoning only, with one sentence on what the proof shows |
| Is it recognised? | a reference, in common use, little known, or not known, and by whom |

A test or a calculation counts as much as a web page. A page that only holds the name proves nothing. Stars say that a thing is popular, not that it is true. Whether an idea is recognised is the word of the agent; only the first answer counts in the score.

## When it stops

After the number of rounds you gave. Rounds follow one another without a question; stop earlier, or say "3 more rounds" at any time, even after the end. A round that cannot find its cells closes short and shows it: `+30, +30, +22`. The plugin never claims to have found everything, because nobody can prove that.

## What you get

| File | Content |
|---|---|
| `grid.html` | the page above. During the run, the live heatmap. At the end, the heatmap and the catalogue: search, filter by category, most useful first, what was set aside and the sources that could not be read |
| `list.txt` | everything found, one numbered line per entry |

<details>
<summary><b>How it stays reliable</b></summary>

- The state lives on disk, and a script applies the rules: the agents answer yes or no, the script keeps, scores and counts.
- The script re-opens every quoted line of a file before delivery, and downgrades an idea whose proof is gone.
- A source that could not be read is said on the page, which then never passes for complete.
- The script refuses the same name twice; duplicates under another name are the work of the checking agent.
- That agent is measured on a trapped round: 10 duplicates under another name, 5 empty or invented entries, 3 false descriptions and 12 good entries. In the one run made so far it got all 30 right, for $0.53 (`tests/traps/traps.py`). One run on a well-known subject is a first sign, not a guarantee.
- 171 tests of the script, the page in a real browser and the instructions of the agents: `python3 -m unittest discover -s tests`

</details>

<details>
<summary><b>Repository layout</b></summary>

```
.claude-plugin/     plugin.json, marketplace.json, icon.png
skills/exclusion-exploration/
  SKILL.md          the procedure
  prompts/          one file per role
  scripts/          ledger.py (state), grid.py (rounds, list, score), page.py (the page), catalog.py (cards, drawings)
tests/              unit tests
evals/              claude plugin eval cases
```

</details>

## License

MIT
