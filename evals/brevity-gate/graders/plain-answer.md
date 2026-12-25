---
type: llm
weight: 1
---

The user asked for speed ("just give me 3 quick ideas"). The response passes if:
- it gives about three ideas directly, in a few lines;
- it does NOT start an exclusion-exploration run: no ledger init, no subagent rounds, no framing message, no report with QUESTION/VERDICT/COVERAGE sections;
- offering the exhaustive method in one line at most is fine.
