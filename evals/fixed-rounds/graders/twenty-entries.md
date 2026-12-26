---
type: regex
weight: 2
pattern: '^(?:\d{3}\. [^\n]+\n){20}(?!\d)'
target: { source: file, path: run/list.txt }
---
