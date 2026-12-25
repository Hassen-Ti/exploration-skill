# Round 01 — A1 — candidates
Read: 2220/2220 (object/SKILL.md, object/prompts/angle-gap.md, object/prompts/generator.md, object/prompts/judge.md, object/prompts/verifier.md, object/prompts/writer.md, object/ledger.py)
## C01.1 Failed wave member shifts round ids; later wave files misfiled
- Mechanism: `next --wave 4` assigns rounds 01–04 to A1–A4 up front, and their generators write r01–r04 in parallel (ledger.py:594-600). If A2's generator fails twice, `fail` uses up round 02 but leaves A2 at rounds=0 (ledger.py:956-957), so the ledger now expects round 03 on A2. But r03-candidates.md holds A3's output. `record` checks only the verdicts' angle, never the candidates header (ledger.py:700-702), and SKILL.md:135 says to re-run the judge with the refusal message, which in practice relabels the file as A2. A3's ideas are then counted as A2's round: a dry result closes A2 although nobody explored A2. The same shift then hits A3 and A4.
- Prediction: reproduced on a scratch copy of ledger.py. Wave 01–04, record r01, `fail --role generator` on 02, then judge the r03 file (A3's output) with angle A2: `record` accepts it, A2 shows "closed, 1 round(s)" and A3 is still untried. Without the flaw, `record` would refuse the r03 file.
- Locator: object/ledger.py:700 (also object/ledger.py:594, object/ledger.py:956, object/SKILL.md:119)
- Fix: `record` refuses a candidates file whose `# Round NN — <angle>` header does not match the due round and angle, and the wave plan is stored in state so that `fail` does not shift the later wave ids.
## C01.2 No report exists before phase 3; an abrupt end leaves none
- Mechanism: invariant 4 (SKILL.md:17) promises a reconciled report on every stop path, interruption included. But report.md is only written once `next` returns `report` (ledger.py:578-580). In Claude Code, Esc/Ctrl-C, a crash, `claude -p --max-turns`, a usage cap or a laptop going to sleep ends the orchestrator's turn at once, so "If the user interrupts: `ledger.py stop` …, then report" (SKILL.md:166) can never run. Runs of 30 min to 6 h (SKILL.md:51-53) are very exposed.
- Prediction: kill the orchestrator mid-phase 1. RUN_DIR then holds state.json with phase 1 and stop null, and no report.md or status.json, so nothing found so far is delivered.
- Locator: object/SKILL.md:166
- Fix: after every `record`, the ledger regenerates a provisional report from its own state (annex plus a COVERAGE line saying "interrupted, unverified"), so that the disk always holds a report.
## C01.3 RUN_DIR lives only in memory; no command finds an unfinished run
- Mechanism: invariant 1 keeps the state on disk, but the path to it (a timestamped folder, SKILL.md:80) exists only in the conversation. After compaction (SKILL.md:172 says to run `status RUN_DIR`), or in a new session on "continue" (SKILL.md:175), the model has to guess the folder. SKILL.md:80 even says to add `-2` when the folder exists, which pushes towards starting a new run rather than resuming. The ledger has no subcommand that lists runs or finds the latest one (ledger.py:1494-1601).
- Prediction: in a new session with two run folders, nothing in SKILL.md or the ledger picks the unfinished one (phase < 4). The model either asks, which is forbidden in headless mode, or runs a new `init`.
- Locator: absent: should be in object/ledger.py:1494 (subcommands) and object/SKILL.md:175
- Fix: add `ledger.py runs <working dir>`, which lists run folders with phase < 4, newest first, and make SKILL.md call it first on every invocation and on compaction.
## C01.4 `fail` ignores --kind: long rate limits stop phase 1 as failed
- Mechanism: SKILL.md:155 counts a 429/529 as a failure only after waiting 1, 2 and 4 minutes. A usage cap or a long overload outlasts those 7 minutes, so the orchestrator records `fail --kind rate-limit` twice. cmd_fail stores the kind but never reads it: every failure adds to total_rounds and failed_in_a_row (ledger.py:956-957), and two in a row stop phase 1 as "failed (PHASE 1)" (ledger.py:326-328). The run ends with angles never tried, although no role is broken.
- Prediction: on a scratch copy, `init` (standard) followed by two `fail --role generator --kind rate-limit` gives next = `report`, stop "failed (PHASE 1)", 2 rounds of budget used and every angle untried.
- Locator: object/ledger.py:956
- Fix: a `rate-limit` failure counts neither toward failed_in_a_row nor toward the budget. The ledger returns a `wait` action with a longer backoff and keeps the same round due.
## C01.5 `next` names the action but not the procedure that follows
- Mechanism: `next` returns only `action`, round, angle and scope (ledger.py:348-353). What "round" means (generator, then judge KIND=items, then `record`), the paths of the role files under `<skill>/prompts/` and the parameters to pass exist only in SKILL.md:116-125. Compaction can summarise that text away. SKILL.md:172 then asks only for `status` and `exclusions`, which do not restore it. The orchestrator improvises (it skips the judge, passes the wrong KIND or pastes the object), which breaks "two runs on the same input follow the same procedure".
- Prediction: the JSON from `ledger.py next` has no role file path, no KIND and no follow-up command, and state.json does not record the skill folder.
- Locator: object/ledger.py:348
- Fix: every action gets a `do` field that lists the absolute role prompt paths, the parameters and the next ledger command, and `init` stores the skill folder in state.
## C01.6 Mid-run framing corrections in framing.md never reach state.json
- Mechanism: SKILL.md:168 says to apply a framing correction "in `framing.md`". But framing.md is rendered once, at `init` (ledger.py:445-446), and the ledger works only from state.json. `next` sends angle scopes from state (ledger.py:349), validation uses the stored mode (OPPOSITE, ledger.py:895), and status.json takes the question from state (ledger.py:1269). No command changes the question, the mode or a scope. After a hand edit, the generators (which read framing.md) and the scheduler and writer work from two different framings.
- Prediction: edit an angle's scope in framing.md, and `ledger.py next` still prints the old scope, while status.json keeps the old question.
- Locator: object/SKILL.md:168
- Fix: add `ledger.py reframe RUN_DIR [--question] [--angle-scope "A2 | ..."] [--mode]`, which updates state and renders framing.md again.
## C01.7 Concurrent ledger commands race on state.json; a verifier batch vanishes
- Mechanism: `load` and `save` take no lock (ledger.py:108-132). The atomic rename prevents torn files but not lost updates. SKILL.md:122 runs verifier batches in parallel, then `verified` "for each". A model that sends these as parallel Bash calls, or a second session that runs "continue" while the first is still going, lets the last writer erase the other batch's statuses and its share of the verification count.
- Prediction: on a scratch copy, two `verified` calls for different batches were launched at the same time. In 3 of 15 trials only one batch survived (verifications_used = 1).
- Locator: object/ledger.py:128
- Fix: hold an exclusive `fcntl.flock` on a RUN_DIR lock file from `load` to `save`, and state in SKILL.md that ledger commands run one at a time.
## C01.8 Mid-run "dig into X" has no rule; extend then cuts budget
- Mechanism: the list of mid-run messages (SKILL.md:167-171) covers corrections, known or ruled-out items, stop requests and unrelated messages. "dig into X" and "you forgot X" appear only under Resuming (SKILL.md:175), which prescribes `extend`. Called mid-run, `extend` sets round_limit = total_rounds + 80% of the added profile (ledger.py:1080), which replaces the remaining budget instead of adding to it. It also records a resume, so every later item is marked "(+resume)". The right command, `add-angle` (ledger.py:1137), is not mentioned anywhere in SKILL.md.
- Prediction: on a scratch copy, a standard `init` (round_limit 24) followed at round 0 by `extend --angle "x | forgot"` gives round_limit 9, max_total_rounds 42 and 1 resume.
- Locator: absent: should be in object/SKILL.md:167-171 (mid-run messages)
- Fix: add to the mid-run list: "dig into X / you forgot X" → `ledger.py add-angle RUN_DIR "X | scope"`. `extend` refuses while phase < 4.
## C01.9 Model fallback logged only in log.md, which the writer never reads
- Mechanism: on a fallback notice, SKILL.md:173 says to note it in log.md and to "say so under failures in COVERAGE". But log.md is not among the writer's inputs (writer.md:7-14), and the failures it reports come from status.json, which is built from state["failures"] (ledger.py:1284). No ledger command records a fallback. A run that was partly done by another model therefore reports normal coverage.
- Prediction: after a fallback is noted in log.md as SKILL.md says, neither status.json nor the report's COVERAGE carries any trace of it.
- Locator: object/SKILL.md:173
- Fix: add `ledger.py fail --role <role> --kind fallback --note "<model>"`, which is listed in failures but does not count toward failed_in_a_row.
## C01.10 "Finalize until ok" has no exit when a check cannot pass
- Mechanism: SKILL.md:222 repeats writer and `finalize` "until it returns `ok`", and SKILL.md:165 forbids ending the turn before that. Some reconcile checks cannot pass in the user's language. When sources were not read, the VERDICT must match NOT_READ_WORDS, which holds only English, French and Romance stems (ledger.py:88-90), and COVERAGE must match `\bN sources?\b` (ledger.py:1447). Yet the writer must write in LANGUAGE (writer.md:20). With no cap and no fallback, the orchestrator loops on the writer or stops without delivering a report.
- Prediction: on a scratch copy, "Unvollständig: 2 Quellen konnten nicht gelesen werden." matches neither pattern, and the Italian "2 fonti non leggibili" fails the COVERAGE count. A German report on a run with sources not read gets `ok=false` at every `finalize`.
- Locator: object/SKILL.md:222
- Fix: cap the writer at 2 re-runs, then deliver with the remaining problems listed under COVERAGE. Make the checks language-neutral, for example with a fixed token that the ledger inserts, such as `[INCOMPLETE: N sources not read]`.
## Other locations of a known item
- none
