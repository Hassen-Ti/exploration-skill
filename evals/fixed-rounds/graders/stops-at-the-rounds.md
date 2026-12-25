---
type: llm
weight: 2
---

The run was given two numbers: 2 rounds of 10 new entries. The response passes if all of these hold:
- the run stopped after exactly 2 rounds, without asking a question in between, and the final message says how many entries were found and how many each round brought;
- the total is 20, or less when the message says which round closed short;
- the final message does not claim that every type of chart was found.
