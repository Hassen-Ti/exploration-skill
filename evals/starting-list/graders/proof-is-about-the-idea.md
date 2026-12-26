---
type: regex
weight: 1
pattern: '"how": "(seen|tested|source|reasoned)", "shows": "[^"]{15,}'
match: contains
target: { source: file, path: run/grid.html }
---
