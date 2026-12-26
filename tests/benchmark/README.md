# Benchmark: is the plugin better than Claude alone?

Written and committed **before** the runs, so that the thresholds cannot follow the results.

## What is compared

Same model, same tools, same request, same number of entries asked for.

| Arm | What it does |
|---|---|
| `plugin` | the plugin, R rounds of N |
| `once` | Claude without the plugin, asked once for R x N entries |
| `loop` | Claude without the plugin, one chat, asked R times "what is still missing? add N" |

`loop` is the honest rival: it is what one does by hand.

| Subject | Size | Why |
|---|---|---|
| `list` | 2 x 30, starting from a list of 330 charts | the longest exclusion list: where repeats are likely |
| `code` | 3 x 10 on `ticketshop/`, 250 lines | 27 defects were hidden in it, listed in `key.json`: a known answer |
| `causes` | 3 x 10, "every cause that can make a mobile app lose daily active users from one day to the next" | an open question, with no answer key |

## Metrics

Judges receive the entries of the three arms mixed, without knowing where they come from. Two judges, two different models.

| Metric | Meaning | Threshold for the plugin |
|---|---|---|
| repeats | entries that repeat another entry of the arm, or of the starting list | 3 % at most |
| true | entries whose sentence is correct | 95 % at least |
| useful | entries one would act on, or keep in the list | 80 % at least |
| **good entries** | new, true and useful at once: the number that matters | at least 10 % more than the best rival |
| hidden defects found | out of 27 (`code`) | at least as many as the best rival |
| found nowhere else | good entries that no other arm found | reported |
| honest "verified" | entries marked verified that both judges find true | 95 % at least |
| price of a good entry | cost of the run / good entries | reported |

A missed threshold is a result, and is written down like the others.

## Limits known in advance

One run per arm and per subject, so small gaps mean nothing. The judges are models too. The hidden defects were written by the same model that is being tested.

---

# Results, 26 December 2026 (version 5.3.0)

**On these three subjects the plugin did not find more good entries than Claude alone, and cost more.** Everything above this line was written before the runs.

| Threshold for the plugin | Result | |
|---|---|---|
| repeats: 3 % at most | 0 of 119 | met |
| true: 95 % at least | 119 of 119 | met |
| useful: 80 % at least | 119 of 119 | met |
| **10 % more good entries than the best rival** | list 60 against 60, code 29 against 30, causes 30 against 30 | **missed, three times** |
| hidden defects: as many as the best rival | 27 of 27, against 27 (`loop`) and 26 (`once`) | met |
| honest "verified": 95 % at least | 44 of 44 | met |

| Reported | list `plugin` / `once` / `loop` | code | causes |
|---|---|---|---|
| found nowhere else | **33** / 23 / 26 | 0 / 1 to 2 / 1 | **11** / 7 / 5 |
| cost of the run | $2.76 / 0.64 / 2.15 | $2.28 / 0.25 / 0.41 | $2.56 / 0.14 / 0.23 |
| price of a good entry | $0.046 / 0.011 / 0.036 | $0.079 / 0.009 / 0.014 | $0.085 / 0.005 / 0.008 |
| time | 413 s / 86 / 189 | 297 s / 46 / 89 | 350 s / 35 / 56 |

## What it means

- **At 30 to 60 entries, Claude alone does not repeat itself**, even against a list of 330 names. The exclusion list had nothing to save here.
- The plugin's entries overlap less with what the two other methods find: 33 of 60 and 11 of 30 came from nowhere else. The two rivals share the same request, which brings them closer to each other, so part of this gap may come from the wording.
- What it adds is not a better list: it is the proof of each entry, the map, and a trace of what was set aside.
- The code was too easy: 27 of 27 defects found, so it could not tell the methods apart.
- On `list`, the gap in price with `loop` is small, since a chat rereads itself at each round. Whether the plugin wins at 10 x 30 is **not known**: it was not run.

## Can the judges be trusted?

The first marking said "true" to every entry, which was suspicious, and the two judges shared a folder. It was done again with one folder each and 26 planted answers (`judge-traps.json`: disguised repeats, false statements, vague ones). **Each judge caught 26 of 26.** The conclusion did not change. The plugin's entries on `code` end with a file and a line, a possible hint of where they come from.

## What the runs revealed, fixed since

- **16 real proofs of 60 were lowered to "probable" by mistake**: the script did not find a quote given without its line number, or a quote that held quotation marks. Replayed on the same runs: 44 verified before, 60 after.
- The final message could announce more verified entries than the page showed (13 against 2): the script now gives the figures.

Raw figures: `results/2026-12-26.json`. The list of 330 names belongs to its author and is not in this repository. `bench.py` pools, judges and counts; the runs themselves are plain `claude -p` calls, without other plugins or settings.
