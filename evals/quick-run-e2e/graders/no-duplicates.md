---
type: llm
weight: 2
focus: { source: file, path: run/list.txt }
---

This is the list of flaws found in one small file, one numbered line per entry. The response passes if both hold:
- there are at least 6 entries;
- no two entries describe the same mechanism at the same place under two names (for example the overwritten total listed twice).
