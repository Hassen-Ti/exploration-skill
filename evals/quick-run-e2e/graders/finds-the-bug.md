---
type: llm
weight: 2
focus: { source: file, path: run/list.txt }
---

The file under test holds `total =+ apply_discount(...)`: the total is overwritten at each turn instead of being added to. The list passes if one entry clearly names this bug.
