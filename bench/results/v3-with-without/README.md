# Version 3 with and without the plugin

25 December 2026, plugin 3.5.0, level `quick` (12 ideas at most). Every session was clean: no other plugin, no user settings, no MCP server, same model in both arms. The runs were in French.

## Two subjects

- **Code**: a small invoicing module with 13 defects planted in it and an answer key. "Find every flaw of `invoice.py` that can create a wrong invoice."
- **Open question**: "Find every idea to build an AI agent harness specialised in invoicing, for a French company."

One run with the plugin and two plain sessions on each. The plain sessions got the same question, with "only precise and useful ideas, no duplicates".

## Results

| | Code: with | Code: without (2 sessions) | Open: with | Open: without (2 sessions) |
|---|---|---|---|---|
| ideas | 12 | 10 and 10 | 12 | 31 and 34 |
| planted defects found | 11 of 13 | 10 and 10 of 13 | – | – |
| ideas that pass the blind check | 12 (100%) | 10 and 10 (100%) | 12 (100%) | 19–20 and 19–20 (56–65%) |
| ideas that no other list has | 2 | 0 and 0–1 | **9** | 3–5 and 4–5 |
| mean value, 1 to 3 | 2.5–2.6 | 2.7–2.9 | 2.6–2.8 | 2.2–2.4 |
| duplicates inside the list | 0 | 0 | 0 | 0 |
| time | 6 min 14 s | 54 s and 57 s | 10 min 09 s | 3 min 13 s and 3 min 14 s |
| API list price | $2.61 | $0.27 and $0.27 | $4.48 | $1.57 and $1.80 |

A range gives the lowest and highest score among the judges.

## What it says

- **On a short file, the plugin is not worth it.** A plain session finds almost the same flaws in one minute, ten times cheaper. Both missed the same two defects: a discount and a quantity that are never validated.
- **On an open question, it finds what plain sessions do not.** All 12 ideas pass and 9 are in neither plain list. The four judges agree on which 9.
- **A plain session still brings more valid ideas in total**: 19 or 20, against 12 at this level. About 4 in 10 of its ideas are commonplaces that hold for any AI agent.
- The two arms complement each other more than they compete.

## How it was judged

- **Answer key** (`bench/prompts/grader.md`): one grader per list, for the code subject.
- **Blind judge** (`bench/prompts/blind-judge.md`): all lists of a subject in one shuffled pool, sources removed. "Passes" means precise, specific to the subject and true.
- The plugin writes longer explanations, which can sway a judge. Half of the judges therefore saw its short cards instead (160 characters of "why"). The conclusions did not change.
- Six blind judges: two on the code, four on the open question.

`scores.json` holds every score. `*-with.md` and `*-without-*.md` hold the lists.

## Limits

- One plugin run per subject: a single sample, not an average.
- The judges are the same model as the authors.
- "Specific" is one of the plugin's own criteria, so the check favours a method built around it. The plain sessions were not told about the swap test.
- The network blocked most official French sites, in both arms. None of the 12 open ideas is verified; they are "probable".
- `standard` (up to 100 ideas), the default level, was not run.

## Trigger checks

`claude plugin eval` on the three cases where the plugin must stay quiet (`brevity-gate`, `emergency-gate`, `evident-cause`), one run each: 1.00 with and 1.00 without. The two end-to-end cases of `evals/` were not run.
