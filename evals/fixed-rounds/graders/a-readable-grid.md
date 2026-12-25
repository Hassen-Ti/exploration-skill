---
type: llm
weight: 2
---

Read `list.txt`, one line per entry with its category in brackets, and `grid.html`. The response passes if all of these hold:
- both files exist and hold the same entries;
- there are at most 8 categories after the first round and 15 in all, and most hold several entries;
- no two entries are the same chart under two names (for example "camembert" and "diagramme circulaire").
