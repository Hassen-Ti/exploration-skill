## Framing

- Question: Which flaws, gaps or risks in exclusion-exploration v2 (SKILL.md, prompts, ledger.py) can stop a run from delivering, every time and with the same reliability, an exhaustive, duplicate-free exploration that ends in a short report of verified insights?
- Mode: EXPLORE (decisive signal: audit my artifact and improve it (the user's goal: improve the plugin with its own method))
- Profile: quick — budget {'max_total_rounds': 12, 'max_verifications': 10, 'blind_draw': False, 'profile': 'quick', 'max_items_per_round': 10, 'max_depth': 2}
- Presence: headless
- Regulated topic: no
- Skill version: 2.0.0
- Goal criterion: every run ends with a reconciled report (all stop paths)
- Goal criterion: no duplicate items and no revisit of covered ground
- Goal criterion: the report never overstates coverage or verification
- Goal criterion: two runs on the same input follow the same procedure
- Object snapshot (locators refer to these copies): object/SKILL.md, object/prompts/angle-gap.md, object/prompts/generator.md, object/prompts/judge.md, object/prompts/verifier.md, object/prompts/writer.md, object/ledger.py

### Angles

- A1 orchestrator under real conditions: what a model following SKILL.md will likely skip or do wrong in a long run: parallel agents, compaction, rate limits, resume, mid-run messages
- A2 ledger logic and stop rule: bugs, unhandled states and wrong transitions in scripts/ledger.py: scheduling, closure, unread or blocked rounds, budget, recursion, finalize
- A3 role prompts: ways the generator, judge, verifier or writer prompt lets a role produce duplicates, filler, false verification or a long report
- A4 report honesty: ways the final report can overstate coverage or verification, or hide what was not done
- A5 interactions and combinations: failures that need two parts together: prompt with ledger, mode with profile, resume with blocked sources
