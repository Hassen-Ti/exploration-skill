# exclusion-exploration

> 🚧 **Under development.** The plugin works and is tested, but commands, prompts and the page can still change from one version to the next.

**A Claude Code plugin that keeps asking "what is missing?", never adds the same thing twice, and ends with a map and an illustrated catalogue of everything it found.**

## Inspired by sampling without replacement

The method comes from statistics: [**sampling without replacement**](https://en.wikipedia.org/wiki/Simple_random_sample). Picture a bag of 300 balls. If you put each ball back after drawing it, you soon draw the same ones again: seeing all of them takes about 1,900 draws on average. If you keep them out, 300 draws are enough.

Asking an AI the same question again and again is like putting the balls back: the obvious answers return. Here, an **exclusion list** keeps them out, so each round has to look further.

Two differences with the textbook: an agent does not draw at random, it starts with what is best known; and nobody knows how many balls are in the bag. That is why you set the number of rounds, or let the plugin [estimate the size of the bag](#when-it-stops), and why it never claims to have found everything.

## What it looks like

![Four moments of a run: the heatmap fills up from round to round, and stops at the number of rounds asked for](assets/heatmap.png)

*A real `5x30` run on "every type of chart and diagram that exists" (labels translated from French). One block is a category, one square is an entry. Pink is being checked, a white outline was added last, and a lighter square is better proven. This run was made with version 5.1: the rule for "verified" is stricter since 5.3, so expect fewer light squares.*

Under the heatmap, the same page ends with the **catalogue**, one card per entry: what it is, what it could be confused with, why it holds, how that was checked and whether it is recognised.

![The catalogue: six cards with a drawing, a short description, the closest entry, the reason it holds and who recognises it, under a search box and two filters](assets/catalogue.png)

*Cards of a trial round, version 5.3, with the optional drawings.*

## How it works

You give two numbers: **how many rounds, and how many new cells each round must bring**. `10x30` is 10 rounds of 30, so 300 entries at the end.

```mermaid
flowchart LR
    Q([Your subject]) --> A[Agent 1<br/>what is missing?]
    A --> C[Agent 2<br/>new? real? true?]
    C -->|no| D[(Set aside,<br/>with the reason)]
    C -->|yes| G[(Added to the heatmap<br/>and to the list)]
    G -->|next round| A
    G -->|last round| I[Illustrators<br/>optional]
    I --> R([Heatmap + catalogue<br/>+ list])
```

What was drawn, kept or set aside, never comes back.

- **Two fresh agents per round.** The first receives the whole exclusion list and says what is missing. The second compares each answer with that list by meaning, not by name, says what differs from the closest entry, and looks for the proof.
- **A script counts, keeps the list and draws the page.** It never decides whether two ideas are the same. It refuses an agent that did not read the whole list, and the same name twice.

When entries are dropped, the same round asks again for the ones still missing, with three agents at most. The heatmap fills up while you watch: categories sit side by side, few and broad (15 at most), and the squares get smaller as the total grows.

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

| You want to | Write |
|---|---|
| say what is useful, and what you already know | `/exclusion-exploration 3x10 Find the security flaws of my app in ./src. Useful: anything that lets a user read another customer's data. Already known: the missing rate limit.` |
| go on from a list you have, one `name — [category]` per line | `/exclusion-exploration 5x30 What is missing from my list of charts? ./charts.txt` |
| have drawings on the cards | `/exclusion-exploration 5x30 Every type of chart, with drawings for the 30 best` |
| stop when most of it is found, 10 rounds at most | `/exclusion-exploration 90% 10x30 Every type of chart` |
| go on after the end | `3 more rounds`, or `draw the 30 best` |

It also starts by itself when you ask for exhaustive coverage: "every cause of…", "what did we miss in this plan?". You can ask in any language. The page is in English, or in French when you ask in French.

| Level | Rounds x new cells | Agent calls |
|---|---|---|
| `quick` | 2 x 6 = 12 | 4–12 |
| `standard` (default) | 10 x 30 = 300 | 20–60 |
| your size, such as `5x20` | up to 100 rounds, up to 50 cells each | 2 per round, up to 6 |
| a target, such as `90%` | the rounds become the ceiling | 2 more per measure |

If you give no size, Claude proposes one and waits for your answer.

## What it costs

Measured at API list prices. Claude gives an estimate before it starts.

| Run | Time | Cost |
|---|---|---|
| `5x30`, 150 entries, no drawing (version 5.1) | 9 min | $3.49 |
| `1x6`, 6 entries with 6 drawings (version 5.2) | 7 min | $2.08 |
| 10 drawings alone | 94 s | $0.42 |

A few large rounds cost less per entry than many small ones. Drawing every card can cost more than the search. `10x30` has not been measured yet.

## What enters the grid

A flaw, a cause, a risk, a hypothesis, an algorithm, a formula, or simply one of the things to list. **You can adjust the criteria**: only `new` is fixed, and one "no" rejects an entry.

| Subject | Criteria, besides `new` |
|---|---|
| a list of things | does it really exist, under a recognised name? has it its own form or use? |
| flaws, causes, risks, ideas | precise? specific to the subject? grounded in a source or a reasoning? useful? |

## What "verified" means

**The proof is about the idea, not its name.** A page that only holds the name proves that the name exists, nothing more. Each entry answers three separate questions:

| Question | Answer |
|---|---|
| Is it true? | verified, probable, not verified or refuted |
| How do we know? | read directly, tested or computed, stated by a source, or reasoning only, with one sentence on what the proof shows |
| Is it recognised? | a reference, in common use, little known, or not known, and by whom |

- The proof need not be on the web: a test or a calculation that anyone can redo counts as much as a source.
- Reasoning alone, or a source nobody recognises, is never more than probable.
- Stars say that a thing is popular, not that it is true. Whether an idea is recognised is the word of the agent, and does not change the score.

**Score = value (1 to 3) x reliability**: verified 1, probable 0.5, not verified 0.25, refuted 0.

## When it stops

After the number of rounds you gave. Rounds follow one another without a question; stop earlier, or ask for more at any time. A round that cannot find its cells closes short and shows it: `+30, +30, +22`. The plugin never claims to have found everything, because nobody can prove that.

**Or at a target.** With `90% 10x30`, the plugin estimates how many entries the bag holds and stops when 90% of them are found, after 10 rounds at most. Ecologists count the fish of a lake this way ([capture-recapture](https://en.wikipedia.org/wiki/Mark_and_recapture)):

1. A **witness**, an agent that has not seen the list, answers your question from scratch.
2. The checking agent counts how many of its entries were already found. 12 of 30: 40% covered. With 60 entries on the list, the bag holds about 150.
3. Under the target, new rounds are asked, and the size of the bag says when to measure again. At the target, a second witness confirms before the run stops.

What a witness brings that is new enters the heatmap: a measure is never wasted. A finished run can be measured too: "how complete is it? aim for 90%".

**Read the figure as a maximum.** Agents think of the same well-known things first, so the list looks more complete than it is. On the entries of the [benchmark](tests/benchmark/README.md), taking one method as the list and another as the witness gave 35 to 52% on charts, where the true coverage was 49% at most, and 53 to 73% on causes, where it was 61% at most. In a [simulation](tests/coverage_simulation.py) where a few entries are far better known than the others, it said 93% for a true 60%. The witness is asked for rare entries as well as famous ones to reduce this. The whole loop has not been run with real agents yet.

## What you get

| File | Content |
|---|---|
| `grid.html` | One page that opens offline. During the run, the live heatmap. At the end, the heatmap, then the catalogue: search, filter by category, most useful first, what was set aside and why, and the sources that could not be read |
| `list.txt` | Everything found, one numbered line per entry |
| `drawings/` | The drawings, one SVG file per card, if you asked for them |

A script lets only plain shapes into the drawings. Nobody checks that a drawing is accurate, and the page says so.

**Another way to run it.** For an object too large for one agent to read, or causes to dig into step by step, ask for an *angle run*: 4 to 8 angles fixed at the start, each explored over several rounds, and a written report at the end.

## Is it better than asking Claude directly?

**Not for a short list.** Measured on three subjects, 30 to 60 entries each, marked by two judges who did not know the source:

| | Plugin | Claude alone, asked "what is still missing?" again and again |
|---|---|---|
| Good entries: new, true and useful | 119 of 119 | 120 of 120 |
| Defects found, of 27 hidden in a program | 27 | 27 |
| Entries that no other method found (list, code, causes) | **33, 0, 11** | 26, 1, 5 |
| Entries marked verified, and found true by both judges | **44 of 44** | no proof given |
| Price | $7.59 | $2.80 |

So the plugin does not find more. You pay for the proof of each entry, the map, and the trace of what was set aside. Whether it does better on several hundred entries, what it is made for, has not been measured. [Method, thresholds set in advance and every figure](tests/benchmark/README.md).

## How far to trust it

- **The checking agent was measured on a trapped round**: 10 duplicates under another name, 5 empty or invented entries, 3 false descriptions and 12 good entries. It got all 30 right, for $0.53. That is one run, on a well-known subject and a list of 40 names: a first sign, not a guarantee.
- The script opens every quoted line of a file again before delivery, and lowers an idea whose proof is gone. It cannot open a web page again.
- A source that could not be read is said on the page, which then never passes for complete.
- 198 tests cover the script, the page in a real browser, and the instructions given to the agents. They say that the mechanism works, not that the ideas are good.
- 7 [behaviour tests](evals/README.md) run the plugin for real: it stays quiet when it is not needed, stops at the rounds asked for, and brings back nothing already on your list.

```
python3 -m unittest discover -s tests              # the tests; the browser one needs Node and Playwright
python3 tests/traps/traps.py prepare RUN_DIR       # the trapped round, then `score RUN_DIR`
```

## Versions

| Version | What changed |
|---|---|
| 5.4 | A target: the plugin estimates how much there is to find, and stops at the coverage you ask for |
| 5.3.1 | Measured against Claude alone. Proofs were sometimes lowered by mistake: fixed. A final message of 8 lines or fewer |
| 5.3 | The proof is about the idea, not its name. The checking agent is measured. The same name is refused twice |
| 5.2 | The catalogue under the heatmap, with search, filters and optional drawings |
| 5.1 | A few broad categories. Everything in English |
| 5.0 | Two agents per round, criteria chosen for the subject, categories side by side |

<details>
<summary><b>Repository layout</b></summary>

```
.claude-plugin/     plugin.json, marketplace.json, icon.png
assets/             the two images of this page
skills/exclusion-exploration/
  SKILL.md          the procedure
  prompts/          one file per role: draw, checker, witness and illustrate for the
                    grid, five others for an angle run
  scripts/          ledger.py (state and commands), grid.py (rounds, list, proof, score),
                    page.py (the page), catalog.py (cards and drawings)
tests/              unit, browser and instruction tests; traps/ measures the checker,
                    benchmark/ compares the plugin with Claude alone,
                    coverage_simulation.py tests the estimate of the bag
evals/              claude plugin eval cases
```

</details>

## License

MIT
