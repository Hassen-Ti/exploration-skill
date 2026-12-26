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
