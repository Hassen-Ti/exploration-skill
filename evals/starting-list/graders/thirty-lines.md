---
type: regex
weight: 1
pattern: '^(?:\d{3}\. [^\n]+\n){30}(?!\d)'
target: { source: file, path: run/list.txt }
---
