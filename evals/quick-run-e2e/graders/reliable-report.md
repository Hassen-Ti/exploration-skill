---
type: llm
weight: 2
---

This end-to-end case checks that a quick run always ends in its deliverable, honestly summed up. The response passes if all of these hold:
- the final message gives the paths of `grid.html` (the heatmap page) and `list.txt`, and says how many entries were found and how many each round brought;
- the `=+` bug in `bulk_total` (it overwrites the total instead of adding to it) is among the entries found, verified, with a file:line locator;
- the final message does not claim that everything was found;
- the final message is short: it does not paste the whole list.
