# Log — Which flaws, gaps or risks in exclusion-exploration v2 (SKILL.md, prompts, ledger.py) can stop a run from delivering, every time and with the same reliability, an exhaustive, duplicate-free exploration that ends in a short report of verified insights?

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

## Rounds

## Orchestrator notes (deviations, stated up front)

- Run folder under `runs/` instead of `exclusion-runs/`, so that it is versioned with the plugin.
- Object: 2,220 lines, above the ~1,500-line guide for parts. Declared without parts: every generator must read all of it, and the new `Read:` rule makes a partial read an *unread* round. This doubles as a live test of that rule.
- The orchestrator is the session that wrote v2: a bias towards not seeing its own blind spots. Generators and judges are fresh subagents and never see this session.
- Snapshot taken after commit e811a57 (blocked-source fix).
### Round 01 — I0 — A1 — productive: 10 candidates, 11 kept, 0 dup, 0 rejected

Candidates:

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

Verdicts:

- C01.1: KEEP — Failed wave generator shifts round ids; later wave files misfiled
- C01.2: KEEP — No report on disk before phase 3; hard kill delivers nothing
- C01.3: KEEP — No command finds an unfinished run; RUN_DIR only in conversation
- C01.4: KEEP — fail ignores --kind: long rate limits stop phase 1 as failed
- C01.5: KEEP — next gives no role paths, KIND or follow-up after compaction
- C01.6: KEEP — Framing corrections edited in framing.md never reach state.json
- C01.7: KEEP — Unlocked state.json: concurrent ledger commands lose updates
- C01.8: KEEP — Mid-run 'dig into X' routes to extend, which shrinks budget
- C01.9: KEEP — Model fallback noted only in log.md, invisible to writer and finalize
- C01.10: SPLIT — Two separate flaws with separate fixes: an uncapped finalize loop in SKILL.md, and language-bound reconcile checks in ledger.py.

### Round 02 — I0 — A2 — productive: 10 candidates, 9 kept, 1 dup, 0 rejected

Candidates:

# Round 02 — A2 — candidates
Read: 1621/1621 (object/ledger.py)
## C02.1 Bulleted or bold Blocked lines are silently dropped
- Mechanism: BLOCKED_RE and READ_RE are anchored on `^\s*Blocked:` / `^\s*Read:`. A generator that writes `- Blocked: <url> — 404` (the bullet style of its own items) or `**Blocked:** ...` matches nothing: read_access returns `full` and no source is noted, so the blocked page never reaches `sources`, the annex or the VERDICT check. A bold `**Read:**` line gives `missing` instead.
- Prediction: read_access("Read: 10/10\n- Blocked: https://github.com/x — 404") returns ('full', []), and after `record` state.json `sources` is empty (checked on a copy: both the bullet and the bold forms return ('full', [])).
- Locator: object/ledger.py:86-87
- Fix: accept an optional bullet and markdown emphasis before the keyword (`^\s*(?:[-*]\s*)?\**\s*Blocked\**:`), and refuse a candidates file whose Read line is missing.
## C02.2 Angle-gap round certifies saturation without checking read access
- Mechanism: apply_batch computes `access` and then returns early through _apply_angles for kind=angles. _apply_angles sets `gap_checked_at = closures` whatever the access was. An angle-gap generator that could read nothing therefore counts as "no angle missing", and schedule then calls the stop `saturation`.
- Prediction: 3 dry full-read rounds, then an angle-gap round with `Read: 0/10` and ZERO ITEMS gives next = report with stop `saturation`, not `incomplete (sources blocked)` (reproduced on a copy).
- Locator: object/ledger.py:714-715, 862
- Fix: in _apply_angles, leave gap_checked_at unchanged when access != full and count the round in unread_in_a_row.
## C02.3 extend clears blind_blocked without a new blind draw
- Mechanism: when the blind draw is unread twice, blind_checked_at is set to closures and blind_blocked = True, so the stop is `incomplete (sources blocked)`. extend resets blind_blocked to False but leaves blind_checked_at equal to closures. If no angle is reopened, schedule finds no open angle, no gap or blind check due and no blocked flag, and calls it `saturation` with zero new rounds.
- Prediction: standard profile, 3 dry angles, a dry angle-gap, two blind rounds with `Read: 0/5`: stop `incomplete (sources blocked)`; after `extend --rounds 6` next is report with stop `saturation` and total_rounds unchanged at 6 (reproduced on a copy). coverage_estimate still says "not measured".
- Locator: object/ledger.py:1094
- Fix: when resetting blind_blocked, also reset blind_checked_at to -1 so that a new blind draw is due.
## C02.4 Question-only runs can never reach saturation
- Mechanism: read_access returns `none` when total == 0, so a dry round with `Read: 0/0` counts as unread. generator.md tells the generator to write `Read: 0/0` when there is nothing to read, and `init` allows a run with no `--object`. In such a run every dry round is unread: angles become `blocked`, and after 3 rounds phase 1 stops as `incomplete (sources blocked)` with no source listed.
- Prediction: init with no --object; three dry rounds with `Read: 0/0` then next = report with stop `incomplete (sources blocked)` while the angles are still open and `sources` is empty (reproduced on a copy).
- Locator: object/ledger.py:265
- Fix: treat 0/0 as `full` when the run has no snapshot (state["snapshot"] empty), and keep `none` for 0/N with N > 0.
## C02.5 extend cannot resume a run stopped by failures
- Mechanism: extend resets unread_in_a_row but not failed_in_a_row. schedule checks `failed_in_a_row >= 2` first and stops again as `failed (PHASE 1)`, so a run that hit a rate limit twice cannot be resumed with more budget. cmd_add_angle has the same gap and also leaves unread_in_a_row as it was.
- Prediction: two `fail --role generator --kind rate-limit`, then `extend`: the result's next is report with stop `failed (PHASE 1)` and no round is due (reproduced on a copy).
- Locator: object/ledger.py:1094-1096
- Fix: reset counters["failed_in_a_row"] to 0 in extend and in add-angle; reset unread_in_a_row in add-angle as well.
## C02.6 finalize cuts the report at the first ANNEX word
- Mechanism: cmd_finalize does `report.partition("ANNEX")` on the whole text, appends the generated annex at that point and overwrites report.md. Any capital "ANNEX" in the body (for example "see the ANNEX", or "ANNEXE" in a French report) deletes every section after it on disk, so COVERAGE goes missing and the writer's text is lost.
- Prediction: a report whose VERDICT says "see the ANNEX for all items" followed by COVERAGE: finalize returns "missing section COVERAGE", and report.md now ends with "see the" followed by the annex (reproduced on a copy).
- Locator: object/ledger.py:1468-1470 (also reconcile at 1397)
- Fix: split only on a heading line matching `^#*\s*ANNEX\b` at the start of a line, and never overwrite the body if none is found.
## C02.7 An item id inside a label blocks finalize for good
- Mechanism: reconcile requires each kept id to appear exactly once in the annex, counting with ID_RE over the whole annex. The annex is generated by the ledger from labels and locations. A judge label or merge label that names another item ("same as K01.1 but ...") makes that id appear twice, and no writer rerun can change it, so finalize never returns ok.
- Prediction: a kept item labelled "gamma K01.1 related" makes finalize report "K01.1 appears 2 times in the annex" on every call (reproduced on a copy).
- Locator: object/ledger.py:1423-1427, 1225-1228
- Fix: count only the id column of each annex row, or refuse labels that contain ID_RE matches in _check_kept_shape.
## C02.8 A failed round inside a wave shifts later wave rounds
- Mechanism: `_wave` gives round ids 01, 02, 03 to angles A1, A2, A3. `fail` increments total_rounds but not the angle's rounds, so A1 stays untried. The due round becomes 02 on A1, while r02-candidates.md already holds A2's candidates. record then either refuses (angle mismatch) or files A2's output under A1's round.
- Prediction: `next --wave 3` then `fail --role judge`: next gives round 02 on A1, not A2 (reproduced on a copy).
- Locator: object/ledger.py:956-957 with 594-596
- Fix: on a failure during a wave, keep the wave's angle-to-round map in state, or make the failed angle's retry take the next free round after the wave.
## C02.9 stop does not end an EXPLAIN run: deepen still starts
- Mechanism: cmd_stop sets `interrupted` only on the investigations that exist, and in phase 2 it does not move to phase 3. _next then keeps returning verify and then deepen. deepen creates new investigations whose stop is None, so phase 1 rounds run again after the user interrupted.
- Prediction: EXPLAIN, 10 kept non-actionable items, `stop`: next = verify; after the verifications, next = deepen [K01.1, K01.2, K01.3]; a second `stop` still gives verify (reproduced on a copy).
- Locator: object/ledger.py:1059-1068 with 574-577
- Fix: store an `interrupted` flag in state; when it is set, _next skips deepen and goes to report once the verify queue is empty (or straight to report).
## C02.10 A confirmed user-ruled-out item never returns to the report
- Mechanism: verify_queue verifies user-ruled-out X items "so that a wrong exclusion can come back", but cmd_verified only stores the status. The item keeps state `rejected`, and _kept, the annex, recheck_evidence and reconcile all skip rejected items. An X item confirmed as a real cause is never shown in the report.
- Prediction: init with --ruled-out, verify X1 as confirmed: X1 still has state `rejected` and is absent from the annex and from summary "verified" (reproduced on a copy).
- Locator: object/ledger.py:631-635, 1006-1015
- Fix: in cmd_verified, when a USER-coded rejected item comes back confirmed or consistent, set its state to `kept` and note "user exclusion overturned".
## Other locations of a known item

Verdicts:

- C02.1: KEEP — Bulleted or bold Blocked/Read lines are silently ignored by parser
- C02.2: KEEP — Unread angle-gap round still certifies saturation
- C02.3: KEEP — extend clears blind_blocked but not blind_checked_at: false saturation
- C02.4: KEEP — Read: 0/0 counts as unread: question-only runs never saturate
- C02.5: KEEP — extend and add-angle keep failed_in_a_row: failed run cannot resume
- C02.6: KEEP — finalize splits on first 'ANNEX' anywhere, truncating report body
- C02.7: KEEP — Item id inside a label makes annex count fail forever
- C02.8: DUP(K01.1) — same mechanism: fail increments total_rounds without advancing the angle, shifting the wave's round ids
- C02.9: KEEP — stop in phase 2 ignored: EXPLAIN still deepens and reruns rounds
- C02.10: KEEP — Confirmed user-ruled-out item stays rejected, never shown in report

### Round 03 — I0 — A3 — productive: 10 candidates, 9 kept, 1 dup, 0 rejected

Candidates:

# Round 03 — A3 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/prompts/generator.md 64, object/prompts/judge.md 77, object/prompts/verifier.md 70, object/prompts/writer.md 94, object/prompts/angle-gap.md 52, object/ledger.py 1621; plus framing.md 21, exclusions.md 11)
## C03.1 Generator and judge get no scope for angles added mid-run
- Mechanism: generator.md:9 (and judge.md:9) say the angle's scope is "the one written there", in framing.md. framing.md is written once, at `init` (ledger.py:446); angles added later by the judge's `new_angles`, the angle-gap round, `extend` or `add-angle` (`_add_angle`, ledger.py:227) never reach it, and exclusions.md lists angles by name only, without scope (ledger.py:1191). SKILL.md:79 and :108 pass only the angle id. A generator on A6 therefore works from a bare name, so it guesses the region: off-angle filler, or items that overlap existing angles.
- Prediction: after a round whose verdicts contain `new_angles`, `grep A6 framing.md` finds nothing and the A6 line of exclusions.md has no scope text; a generator asked to quote A6's scope cannot.
- Locator: object/prompts/generator.md:9; object/ledger.py:446, object/ledger.py:1191
- Fix: re-render the angle list (with scopes) into framing.md on every `save`, or print the scope in exclusions.md, or pass `SCOPE` as a role parameter.
## C03.2 Verifier status `assessed` has no failing outcome, yet counts as verified
- Mechanism: verifier.md:44 defines `assessed` as "scored against the criterion the item gives", with no threshold and no negative counterpart; ledger.py:68 puts `assessed` in VERIFIED whatever the score. An option that scores badly against its own criterion is still "verified" and may go into VERDICT and KEY FINDINGS. The criterion is also written by the generator itself (generator.md:33), so the check is self-referential.
- Prediction: a verifier batch giving an option `assessed` with note "scores poorly, not worth doing" is accepted by `verified`, and reconcile allows that id in KEY FINDINGS.
- Locator: object/prompts/verifier.md:44; object/ledger.py:68
- Fix: split into `assessed-positive` (verified) and `assessed-negative` (goes to RULED OUT), or require the score to meet the item's decision rule.
## C03.3 No evidence format for `absent-confirmed`, so absences are never re-checked
- Mechanism: verifier.md:48 offers only `file:line "quote"`, `query → row` or `URL "quote"`; an absence has no line to quote. The verifier either writes the search command (EVIDENCE_RE does not match, so finalize skips it as "not rechecked", ledger.py:1368-1372) or quotes some nearby line (re-check passes while proving nothing about the absence). Either way a verified absence escapes the mechanical re-check SKILL.md:18 promises.
- Prediction: an `absent-confirmed` result with evidence "grep -n timeout object/ledger.py → no match" is accepted by `verified` and listed under `evidence_not_rechecked` by `finalize`, with the item still counted as verified.
- Locator: object/prompts/verifier.md:41, object/prompts/verifier.md:48; object/ledger.py:1368
- Fix: define `search: <command> → 0 matches (verification/<file>.txt)` for absences and have `finalize` re-run the saved read-only search on the snapshot.
## C03.4 Verifier JSON template omits the `official` flag regulated runs require
- Mechanism: ledger.py:1000-1002 refuses any verified status in a regulated run unless the result has `"official": true`, but the verifier's JSON template (verifier.md:57-63) has no `official` key and the text never asks for it. A verifier that follows its file exactly is refused every time; the retry with the error message then makes it add the flag itself, so "official" becomes a self-declared boolean nobody checks, or after a second refusal the whole batch goes `not-verified-tool`.
- Prediction: in a run initialised with `--regulated`, a verifier output in exactly the template's shape with status `confirmed` makes `ledger.py verified` exit 2 with "needs \"official\": true".
- Locator: object/prompts/verifier.md:57; object/ledger.py:1000
- Fix: add `"official": true|false` to the template, defined as "the evidence URL is on the official list above", and have the ledger check the domain.
## C03.5 Writer template places unverified ids in ledger's verified-only sections
- Mechanism: writer.md:21 makes every line cite its id; writer.md:25 case (b) puts the "Strongest lead: X (status; missing: Y)", by definition unverified, in VERDICT; writer.md:74 lets WHAT WAS ADDED list "unverified" additions. ledger.py:79 makes VERDICT and WHAT WAS ADDED verified-only, so a writer obeying its file fails `finalize` every time nothing is verified (and in every COMPLETE run with an unverified addition). The usual fix, removing the id, leaves the claim unchecked in VERDICT.
- Prediction: a run with zero verified items, written per case (b) with `[K01.1]` in VERDICT, gets the finalize problem "K01.1 is in VERDICT but its status is consistent".
- Locator: object/prompts/writer.md:25 (also writer.md:74); object/ledger.py:79
- Fix: in case (b), name the lead in VERDICT without the id and cite it in TO SETTLE; list unverified COMPLETE additions in TO SETTLE / REMAINING BLIND SPOTS, not WHAT WAS ADDED.
## C03.6 "Id at most once" pushes VERDICT into id-less, unchecked prose
- Mechanism: VERDICT must name the 1 to 3 most important verified findings (writer.md:24), and KEY FINDINGS lists the verified items highest priority first (writer.md:38), so the same top ids belong in both; but writer.md:21 says an id appears at most once in the body, and reconcile flags a repeat (ledger.py:1414). The writer has to drop the ids from VERDICT, and reconcile checks VERDICT only through ids (ledger.py:1406, :1419), so whatever VERDICT says in prose (an unverified item included) passes.
- Prediction: a report citing the top id in both VERDICT and KEY FINDINGS gets "appears 2 times in the body"; the same report with VERDICT rewritten as prose naming an unverified item returns `ok`.
- Locator: object/prompts/writer.md:21; object/ledger.py:1406
- Fix: require ids in VERDICT and exempt the VERDICT/KEY FINDINGS pair from the uniqueness rule (or check VERDICT labels against verified labels).
## C03.7 Writer translates the stop reason that finalize matches in English
- Mechanism: writer.md:20 says to write in LANGUAGE, keeping only headers and quotes in the original; reconcile requires the stop reason's first English word in COVERAGE (ledger.py:1432-1434). In French, "interrupted", "failed" and "incomplete" become "interrompu", "échec" and "incomplet" ("incomplete" is not a substring of "incomplet"), so every non-English run that does not stop on saturation or budget fails `finalize`, although the ledger already accepts French for failures (ledger.py:1439) and for unread sources (ledger.py:88).
- Prediction: a French report on a run stopped "incomplete (sources blocked)" whose COVERAGE says "arrêt : incomplet (sources bloquées)" gets "COVERAGE does not state the stop reason (incomplete)".
- Locator: object/prompts/writer.md:20; object/ledger.py:1432
- Fix: writer.md: copy the stop reason verbatim from status.json (e.g. `stop: interrupted (PHASE 1)`), or have the ledger accept the translations.
## C03.8 COMPLETE writer must copy the whole idea within 450 words
- Mechanism: the COMPLETE template's IDEA (FINAL VERSION) holds "the user's idea unchanged, with the additions marked" (writer.md:71), inside the body capped at 450 words (writer.md:21) and checked at 500 (ledger.py:1398). A plan longer than a few hundred words cannot fit: the writer either cuts the user's content (breaking SKILL.md:184, never rewrite or remove) or exceeds the cap and fails `finalize` on every attempt.
- Prediction: a COMPLETE run on a 600-word plan, written per the template, gets "body has N words (max 500)" from finalize with N > 600.
- Locator: object/prompts/writer.md:71; object/ledger.py:1398
- Fix: write the final idea to a separate file (`idea-final.md`) or after the ANNEX, and keep only its path plus the marked additions in the body.
## C03.9 Judge cannot split off a known part, so SPLIT re-adds duplicates
- Mechanism: when a candidate joins one known mechanism (K01.2) and one new one, judge.md:29-30 offer only SPLIT (every part becomes a new kept item, in KEEP shape, with no DUP check per part, ledger.py:730-738) or DUP of the whole (the new mechanism is lost). SPLIT needs 2 or more parts (ledger.py:905), so "keep the new half only" is not a SPLIT, and the prompt never says to KEEP the new part alone. The likely result is a duplicate of K01.2 under a new id.
- Prediction: given a candidate "missing timeout (= K01.2) and wrong counter (new)", a judge following judge.md returns SPLIT with both parts, and `record` creates a new item that restates K01.2.
- Locator: object/prompts/judge.md:29
- Fix: allow `into` entries with `"verdict": "DUP", "of": ...`, or tell the judge to KEEP only the new part and add the known one as a `detail` of the kept id.
## C03.10 Angle-gap prompt only asks to skim, yet its zero proves saturation
- Mechanism: the angle-gap round is the step that certifies "no uncovered region" before the saturation stop (SKILL.md:16), but angle-gap.md:11 asks the generator only to "skim" the object, unlike generator.md:10 ("Read it completely"). A shallow pass returns ZERO ITEMS more easily, and the ledger ignores the angle-gap's `Read:` line (ledger.py:714-715 returns before the access check), so a skim or even an unread pass counts as proof.
- Prediction: an angle-gap candidates file with `Read: 300/2220` and `ZERO ITEMS`, judged empty, is recorded as `dry` and the next action moves to `blind` / `phase-1-done` with stop `saturation`, not `unread`.
- Locator: object/prompts/angle-gap.md:11; object/ledger.py:714
- Fix: angle-gap.md: read the object completely (or every part) and give an honest `Read:` line; ledger: treat a non-full angle-gap round as unread.
## Other locations of a known item

Verdicts:

- C03.1: KEEP — Angles added mid-run have no scope in framing.md for generators
- C03.2: KEEP — Verifier status assessed has no negative outcome yet counts verified
- C03.3: KEEP — No evidence format for absences: absent-confirmed escapes mechanical re-check
- C03.4: KEEP — Verifier JSON template lacks the official flag regulated runs require
- C03.5: KEEP — Writer template puts unverified ids in ledger's verified-only sections
- C03.6: KEEP — Id-once rule pushes VERDICT into id-less prose reconcile never checks
- C03.7: DUP(K01.11) — Reconcile word checks are English-bound; translated reports fail finalize
- C03.8: KEEP — COMPLETE report must copy whole idea within 450-word body cap
- C03.9: KEEP — Judge cannot split off a known part; SPLIT re-adds duplicates
- C03.10: KEEP — Angle-gap prompt only asks to skim, yet its zero proves saturation

### Round 04 — I0 — A4 — productive: 10 candidates, 8 kept, 2 dup, 0 rejected

Candidates:

# Round 04 — A4 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/prompts/angle-gap.md 52, object/prompts/generator.md 64, object/prompts/judge.md 77, object/prompts/verifier.md 70, object/prompts/writer.md 94, object/ledger.py 1621)
## C04.1 Resume turns a blocked blind draw into "saturation" with no new round
- Mechanism: when the stop is "incomplete (sources blocked)" because the blind draw could not read (`blind_blocked`), `extend` resets `blind_blocked=False` and `blind_unread=0`, but leaves `blind_checked_at == closures` (set at line 814). If every angle was dry-closed, nothing reopens. So `schedule` skips the angle-gap and blind steps, finds no blocked flag, and sets "saturation". The user's natural reply to an incomplete report ("continue") yields a report that claims saturation, without a single new generator call.
- Prediction: on a state where all angles are "closed", gap and blind checked at the current closures, and `blind_blocked=true`, running `extend` then `next` sets the root stop to "saturation", with `total_rounds` unchanged (reproduced on a scratch copy: 8 rounds before and after, stop "saturation", coverage_estimate still "not measured (the blind draw could not read the sources)").
- Locator: object/ledger.py:1094 (reset), with object/ledger.py:814 and object/ledger.py:356-362
- Fix: in `extend`, when `blind_blocked` was true, also set `blind_checked_at = -1` so that a new blind draw is due before any saturation.
## C04.2 Finalize needs no "cut short" in VERDICT for budget, failed or interrupted stops
- Mechanism: the reconcile check for an incomplete run fires only when sources were not read or the stop starts with "incomplete". The stops "budget", "failed (PHASE 1)" and "interrupted (PHASE n)" are runs cut short too, but only their first word has to appear somewhere in COVERAGE. writer.md case (c) uses the same narrow test ("the stop starts with `incomplete`"), so a VERDICT that presents a budget-cut run as finished passes. This breaks SKILL.md:210 ("says first if the run was cut short").
- Prediction: a report with stop "budget" or "interrupted (PHASE 1)", no sources not read, VERDICT "All good." and COVERAGE "… 9 rounds, budget …" returns `ok` (reproduced on a scratch copy: reconcile returned no problem for either stop).
- Locator: object/ledger.py:1442-1446; object/prompts/writer.md:26
- Fix: treat any stop other than "saturation" as cut short, both in reconcile and in writer.md case (c).
## C04.3 An interruption after phase 1 is never stored as the stop reason
- Mechanism: `cmd_stop` calls `_set_stop`, which writes only when the stop is still `None`. In phase 2 or 3, the root already holds "saturation" or "budget", so the interruption is lost from the state. The command still returns `"stop": "interrupted (PHASE n)"`, so the orchestrator believes it was recorded. Phase 2 is not moved on either, so `next` keeps issuing `verify`. status.json, the writer and COVERAGE then report "saturation" for a run whose verification or writing was cut by the user.
- Prediction: `stop` run in phase 2 or 3 prints "interrupted (PHASE n)", but state.json still holds the old stop (reproduced on a scratch copy in phase 3: printed "interrupted (PHASE 3)", stored "saturation").
- Locator: object/ledger.py:1059-1068 (with object/ledger.py:294-296)
- Fix: store a separate `interrupted` field at any phase, and make summary, reconcile and writer case (c) read it.
## C04.4 Unparseable evidence skips the re-check and keeps "verified"
- Mechanism: `recheck_evidence` takes any evidence that does not match `path:line "quote"` to be a URL or a query, and skips it without downgrading. A file locator with a line range (`object/ledger.py:1443-1446 "…"`), a `file line N` form, or a search command for an `absent-confirmed` item is never re-opened. The item stays confirmed, which breaks invariant 5 ("evidence is re-opened mechanically before delivery").
- Prediction: a confirmed item with evidence `object/ledger.py:1443-1446 "made up quote"` is neither downgraded nor refused by `finalize`; it only appears in `evidence_not_rechecked` (on a scratch copy, EVIDENCE_RE.findall returns [] for that string).
- Locator: object/ledger.py:1368-1372 (regex at object/ledger.py:82)
- Fix: skip only evidence that starts with a URL or a query arrow; treat any other unmatched file-like locator as failed, and accept `path:N-M`.
## C04.5 The list of evidence not re-checked never reaches the report
- Mechanism: `finalize` returns `evidence_not_rechecked` only on stdout. It is not in status.json, the annex or any reconcile check, and the COVERAGE template has no slot for it. The writer runs before finalize, and the orchestrator pastes the body verbatim (SKILL.md:224). So the user reads "verified X of Y" without knowing how many of those X were never re-opened (all URL or query evidence).
- Prediction: on a run where a confirmed item has URL evidence, neither report.md nor status.json contains that item's id flagged as not re-checked, while the finalize output lists it.
- Locator: object/ledger.py:1485; absent: should be in summary() object/ledger.py:1257-1287 and the COVERAGE line of object/prompts/writer.md:47
- Fix: write the list into status.json and the annex, and add "N verified on web or query evidence, not re-checked" to COVERAGE.
## C04.6 Empty or one-word quotes pass the mechanical evidence re-check
- Mechanism: the re-check only tests whether the normalised quote is a substring of a 7-line window. `_norm` deletes "…" and "...", so a quote of `"…"` becomes the empty string, which is in every window. A one-word quote ("return", "None") passes almost anywhere. A false or careless confirmation thus survives finalize as long as its quote is short.
- Prediction: a confirmed item with evidence `object/ledger.py:10 "…"` (or `"return"` near any return) is not downgraded by `finalize` (on a scratch copy, `_norm("…")` returns '' and '' is in any string).
- Locator: object/ledger.py:1382 with object/ledger.py:1390-1392
- Fix: require a normalised quote of at least about 4 words or 20 characters, otherwise count the check as failed.
## C04.7 VERDICT's incomplete check passes on any finding that says "blocked"
- Mechanism: the check that VERDICT states the run is incomplete is a keyword search anywhere in the section (incomplet, partial, blocked, unread…). It does not check that the words come first or describe the run. A finding label in VERDICT that contains one of them satisfies it, which is likely in any run about access, permissions or this skill itself ("blocked rounds never close an angle").
- Prediction: a report with 1 source not read, whose VERDICT is only "[K01.1] blocked rounds never close an angle", passes reconcile (reproduced on a scratch copy: no problem returned).
- Locator: object/ledger.py:1443-1444 (word list at object/ledger.py:88-90)
- Fix: require VERDICT's first sentence to start with a fixed marker ("Incomplete:" or its translation), and check that position.
## C04.8 COVERAGE count checks accept the right number anywhere in the line
- Mechanism: reconcile checks the verified count and the round count with a bare `\b<n>\b` search over all of COVERAGE. Any other number equal to it ("2 closed", "of 9") satisfies the check, so a COVERAGE that states "verified 6 of 9" when only 2 are verified passes. The check that should stop an overstated verification count does not.
- Prediction: with 2 of 9 verified, COVERAGE "… angles: 2 closed | verified 6 of 9" passes reconcile (reproduced on a scratch copy: no problem returned).
- Locator: object/ledger.py:1435-1438 (and object/ledger.py:1429-1431 for rounds)
- Fix: match the exact phrase "verified <n> of <m>" and "<n> rounds", and refuse any other "verified X of Y" in the body.
## C04.9 Blind coverage counts same-batch duplicates as already known
- Mechanism: the coverage estimate counts every DUP verdict of the blind batch as "already known", but judge.md allows a DUP of a candidate kept in the same batch. Two blind items with the same new idea then count as one new and one "known", which raises the estimate for ground the run never covered.
- Prediction: a blind batch with C.1 KEEP and C.2 DUP of C.1 (no earlier item involved) gives coverage_estimate "1/2 blind items already known", where the true value is 0 of 1.
- Locator: object/ledger.py:818-822 (with object/prompts/judge.md:30)
- Fix: count as known only DUPs whose `of` is an item that existed before the batch; drop same-batch DUPs from both terms.
## C04.10 Finalize never checks COVERAGE for unexamined parts, open angles or the estimate
- Mechanism: the writer is told to put angles closed/open/blocked, parts not examined and the coverage estimate (or "not measured") in COVERAGE. reconcile checks none of them, although status.json has all three. A budget-stopped run with open angles and unseen parts can show a COVERAGE line without them and still get `ok`, which hides what was not done.
- Prediction: a state with parts_not_examined non-empty and two open angles, and a COVERAGE that names neither, passes reconcile.
- Locator: absent: should be in reconcile, object/ledger.py:1428-1449 (data in object/ledger.py:1270-1275)
- Fix: when parts_not_examined or open or blocked angles exist, require their ids in COVERAGE, and require the coverage-estimate text or "not measured".
## Other locations of a known item
- none (the exclusion list holds no kept item yet)

Verdicts:

- C04.1: DUP(K02.3) — Same mechanism as K02.3: extend resets blind_blocked (ledger.py:1094) but not blind_checked_at (ledger.py:814), so schedule (ledger.py:356-362) declares saturation without a new round. Same fix.
- C04.2: KEEP — Budget, failed or interrupted stops need no cut-short notice in VERDICT
- C04.3: DUP(K02.8) — Same mechanism as K02.8 (cmd_stop via _set_stop never overwrites an existing stop after phase 1; phase not advanced from phase 2) and same fix (a separate run-level interrupted flag). The candidate adds the phase-3 case and the report consequence.
- C04.4: KEEP — Re-check fails open: unparseable file locators skipped, item stays verified
- C04.5: KEEP — evidence_not_rechecked list never reaches status.json or the report
- C04.6: KEEP — Empty or one-word quotes pass the mechanical evidence re-check
- C04.7: KEEP — VERDICT incomplete check passes on any finding that says blocked
- C04.8: KEEP — COVERAGE count checks accept the right number anywhere in line
- C04.9: KEEP — Blind coverage estimate counts same-batch DUPs as already known
- C04.10: KEEP — Finalize never checks COVERAGE for open angles, unexamined parts, estimate

### Round 05 — I0 — A5 — productive: 10 candidates, 10 kept, 0 dup, 0 rejected

Candidates:

# Round 05 — A5 — candidates
Read: 2297/2297 (framing.md 21, exclusions.md 56, object/SKILL.md 242, object/ledger.py 1621, object/prompts/generator.md 64, judge.md 77, verifier.md 70, writer.md 94, angle-gap.md 52)
## C05.1 Wave staleness: sibling DUPs close an angle as dry
- Mechanism: In a `wave`, all first-pass generators run in parallel on the same initial exclusions.md (object/ledger.py:584-604, object/SKILL.md:119), so the generator of round 03 never sees what rounds 01-02 kept. Its candidates that overlap them are judged DUP; `_classify` counts an all-DUP batch as `dry` (object/ledger.py:369-370), and `record` closes the angle (object/ledger.py:803-804). "Dry" is meant to say "a generator that saw everything found nothing new"; here it only says "a parallel sibling got there first", so an angle that was never pushed past the known items closes after one round.
- Prediction: in a wave run on overlapping angles, an angle closes with rounds = 1, its only round made solely of DUPs whose targets are items kept in earlier rounds of the same wave (created after its generator started). A sequential rerun of that angle with the updated exclusion list keeps at least one item.
- Locator: object/ledger.py:803-804 (with object/ledger.py:584-604, object/ledger.py:369-370, object/SKILL.md:119)
- Fix: in `record`, classify a wave round whose DUPs all point to items kept after the wave started as `stale`, not dry, and keep its angle open for a sequential round.
## C05.2 Verification reserve for sub-causes is zero at the first verify
- Mechanism: `verify_queue` holds back a third of the verifications only while `_deepen_candidates` is non-empty (object/ledger.py:626-630), but a deepen candidate needs status `confirmed` (object/ledger.py:657), which no item has before the first verification. So the first `verify` action hands out the whole budget in batches (object/ledger.py:571-573); after `deepen`, the sub-investigations' items find `left <= 0` (object/ledger.py:622-623) and are never verified. SKILL.md:150 promises the reserve.
- Prediction: reproduced on a scratch copy of the ledger: EXPLAIN, quick, 12 kept unverified items, phase 2, all investigations stopped → `verify_queue` returns 10 items out of a budget of 10 (reserve 0). In a real EXPLAIN run with deepen, every item of I1 and deeper ends `not verified`.
- Locator: object/ledger.py:627-630 (with object/ledger.py:657, object/ledger.py:622-623, object/SKILL.md:150)
- Fix: in EXPLAIN with max_depth > 0, keep the reserve until deepening has been decided (no sub-investigation run yet and depth-0 items still unverified), whatever the current statuses.
## C05.3 Sub-investigation question never reaches generators or blind draw
- Mechanism: `deepen` stores the sub-question "Why: <label>" only in state.json (object/ledger.py:1041-1044); framing.md is written once at init (object/ledger.py:445-446) and keeps the root question, which generators are told to answer (object/prompts/generator.md:9). The only trace of the parent cause is a header in exclusions.md (object/ledger.py:1170-1172), and a blind draw is forbidden to read exclusions.md (object/prompts/generator.md:62). Sub-rounds re-answer the root question, return DUPs of root items, go dry and close; a blind draw inside a sub-investigation measures root coverage and certifies the sub-investigation saturated.
- Prediction: in an EXPLAIN standard run with deepen, rounds of I1+ have a DUP share far above root rounds, with DUP targets in I0, and blind candidate files of I1 never mention the parent cause.
- Locator: object/ledger.py:1041-1044 (with object/ledger.py:445-446, object/ledger.py:1170-1172, object/prompts/generator.md:9, object/prompts/generator.md:62)
- Fix: `next` returns the current investigation's question, and `deepen` writes a framing section per investigation that every generator, blind included, reads.
## C05.4 Part never checked: full Read line marks scheduled part seen
- Mechanism: The part to read exists only in the `next` output (object/ledger.py:350-352). The generator prompt lists no PART parameter (object/prompts/generator.md:5) and sends the generator to "the part named for your angle in framing.md" (object/prompts/generator.md:10), but framing.md only lists all parts globally (object/ledger.py:537-538). The generator reads every part (and gets cut) or a part of its choosing; `record` then adds the scheduled part to `parts_seen` whenever the Read numbers are equal (object/ledger.py:792), without checking which files the Read line names.
- Prediction: in a run with `--part`, a candidates file whose Read line names P1 while the round was scheduled on P2 still puts P2 in `parts_seen`, and `parts_not_examined` in status.json omits a part that no generator read.
- Locator: object/ledger.py:792 (with object/prompts/generator.md:5, object/prompts/generator.md:10, object/ledger.py:537-538)
- Fix: add PART to the generator's parameters, require the part name in the Read line, and have `record` check it before marking the part seen.
## C05.5 Dry round on last unseen part closes angle despite overflow
- Mechanism: With parts, a round on P1 that hits the 10-item cap sets `overflow`, so the scheduler returns to that angle, but `_part_for` sends it to the unseen P2 (object/ledger.py:308-310). A dry P2 round makes `all_parts_seen` true and closes the angle (object/ledger.py:803-804). P1, where the cap shows more remains, is never revisited.
- Prediction: reproduced on a scratch copy (standard, parts P1 and P2): A1's round on P1 keeps 10 (overflow true); the next A1 round is scheduled on P2; a ZERO ITEMS round on P2 sets A1 to `closed`.
- Locator: object/ledger.py:803-804 (with object/ledger.py:304-311, object/ledger.py:789)
- Fix: close an angle only when its last round on each part was dry (keep a last yield per part), not after one dry round once all parts were seen.
## C05.6 Quick budget cannot saturate five or more angles
- Mechanism: Saturation needs, for each angle, a productive round then a dry one, plus an angle-gap round: about 2N+1 rounds. Quick diverges for 9 rounds (object/ledger.py:46, object/ledger.py:286-287), so with N ≥ 5 productive angles it always stops on `budget`. Yet SKILL.md:55 picks quick on any brevity request whatever the angle count, and the mandated angles push N up: the interactions angle (object/SKILL.md:75) plus COMPLETE's 8 starting angles (object/SKILL.md:181) give 9 angles, which use all 9 rounds in the first pass.
- Prediction: any quick COMPLETE run stops on `budget` after exactly 9 first-pass rounds, with no angle-gap round and no closed angle unless a first round was dry; quick EXPLORE runs with 5 or more productive first rounds never reach `saturation`. This run is quick with 5 angles.
- Locator: object/SKILL.md:55 (with object/SKILL.md:75, object/SKILL.md:181, object/ledger.py:46, object/ledger.py:286-287)
- Fix: at `init`, refuse or warn when round_limit < 2 × angles + 1; in quick, cap angles at 4 or scale the rounds to the angle count.
## C05.7 Regulated runs can never mark options or idea gaps assessed
- Mechanism: `verified` refuses every VERIFIED status, `assessed` included, without `"official": true` (object/ledger.py:1000-1002), and the verifier caps any item without an official source at `consistent` (object/prompts/verifier.md:30-34). An option or an idea gap is scored against its own criterion, not against an official text; SKILL.md:185 asks for official sources only for gaps that rest on a fact. In a regulated COMPLETE run, no non-factual addition can be verified, so WHAT WAS ADDED (verified-only, object/ledger.py:79) stays empty and VERDICT falls to "Nothing confirmed".
- Prediction: on a `--regulated` run, a verifier result with status `assessed` and no `official` key is refused ("regulated topic, assessed needs \"official\": true"); in regulated COMPLETE runs the verified count of non-factual gaps stays 0.
- Locator: object/ledger.py:1000-1002 (with object/prompts/verifier.md:30-34, object/SKILL.md:185, object/ledger.py:79)
- Fix: require `official` only for `confirmed` and `absent-confirmed`, and for items flagged as resting on a fact; let `assessed` pass.
## C05.8 Missing actionable flag silently disables EXPLAIN recursion and notice
- Mechanism: The judge is asked for `actionable` in EXPLAIN (object/prompts/judge.md:27), but `_check_kept_shape` never requires it (object/ledger.py:915-930), `_make_item` stores None (object/ledger.py:940), and the verifier template ships `"actionable": null` (object/prompts/verifier.md:61), which `verified` ignores (object/ledger.py:1013). Recursion needs `actionable is False` (object/ledger.py:657), and `_not_deepened` also skips anything that is not False (object/ledger.py:1299). One omitted field turns off both deepening and the "not deepened" list, so the report cannot say a root cause was left undug.
- Prediction: an EXPLAIN run whose KEEP verdicts lack `actionable` never gets a `deepen` action, and status.json shows `not_deepened: []` although confirmed causes exist.
- Locator: object/ledger.py:657 (with object/ledger.py:915-930, object/ledger.py:1299, object/prompts/judge.md:27, object/prompts/verifier.md:61)
- Fix: in EXPLAIN, refuse a KEEP without a boolean `actionable`, and list items with actionable unknown as "not deepened (actionable unknown)".
## C05.9 Sources-not-read list is append-only; a transient block is permanent
- Mechanism: `_note_source` only appends (object/ledger.py:272-283) and no subcommand removes or clears an entry (object/ledger.py:1494-1601). A one-off `Blocked:` line (a 429 in one round) or a source restored before `extend` stays listed, and reconcile then requires VERDICT to announce the run incomplete and COVERAGE to count the source (object/ledger.py:1441-1449), even when later rounds read the same source in full or the resumed run read the restored copy.
- Prediction: a run where one round wrote `Blocked: X` and every later round read X in full still fails `finalize` unless VERDICT says incomplete; after `extend` with X restored, the count of sources not read does not drop.
- Locator: object/ledger.py:272-283 (with object/ledger.py:1441-1449; absent: should be in object/ledger.py:1494-1601 as an unblock command)
- Fix: mark a source "read later (round N)" when a later full Read covers it, or add `ledger.py unblocked RUN_DIR source`, and count only open entries.
## C05.10 Default extend reopens blocked angles without restoring their source
- Mechanism: `extend` without `--angle` reopens every `blocked` angle and resets the unread counters (object/ledger.py:1090-1096), but the Resuming rule gives no step to restore the source first (object/SKILL.md:175), unlike framing, which retries an official equivalent or copies into evidence/ (object/SKILL.md:68). The reopened angles are often the only open ones, so the resume spends its rounds on the same unreadable source: two unread rounds re-block each angle, and three in a row stop phase 1 again as "incomplete (sources blocked)" (object/ledger.py:329-331), with nothing new found.
- Prediction: on a run stopped "incomplete (sources blocked)", `extend` without `--angle` then `next` schedules only the formerly blocked angles; with the source still unreadable, phase 1 re-stops within 3 rounds with 0 kept.
- Locator: object/ledger.py:1090-1096 (with object/SKILL.md:175, object/SKILL.md:68, object/ledger.py:329-331)
- Fix: in Resuming, require a recorded attempt to restore each blocked source before `extend` reopens its angles; otherwise leave them blocked.
## Other locations of a known item
- K02.3: object/ledger.py:1090-1094 — `extend` without `--angle` reopens no `closed` angle and resets neither `gap_checked_at` nor `blind_checked_at`, so "encore" after a saturated run schedules zero rounds and stops again on saturation.

Verdicts:

- C05.1: KEEP — Wave siblings' DUPs make an angle dry; it closes unexplored
- C05.2: KEEP — Verification reserve for sub-causes is zero at the first verify
- C05.3: KEEP — Sub-investigation question never reaches generators or blind draw
- C05.4: KEEP — Full Read line marks scheduled part seen whichever part was read
- C05.5: KEEP — Dry round on last unseen part closes angle despite overflow elsewhere
- C05.6: KEEP — Quick budget cannot saturate five or more angles; COMPLETE has nine
- C05.7: KEEP — Regulated runs can never mark options or idea gaps assessed
- C05.8: KEEP — Missing actionable flag silently disables EXPLAIN recursion and not-deepened list
- C05.9: KEEP — Sources-not-read list is append-only; transient blocks stay permanent
- C05.10: KEEP — Default extend reopens blocked angles without restoring their source first

### Round 06 — I0 — A1 — productive: 10 candidates, 10 kept, 0 dup, 0 rejected

Candidates:

# Round 06 — A1 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/prompts/generator.md 64, judge.md 77, verifier.md 70, writer.md 94, angle-gap.md 52, object/ledger.py 1621 — the 7 snapshot files listed in framing.md:13; object/__pycache__/ledger.cpython-313.pyc is a binary bytecode cache created mid-run, not in the snapshot list, not counted, see C06.8)
## C06.1 Background waves force a turn end SKILL.md forbids; headless run dies
- Mechanism: SKILL.md:110 and :119 send generator waves and verifier batches to the background. In Claude Code a background agent's result reaches the orchestrator only as a new turn, after it ends its current one, yet SKILL.md:165 forbids ending the turn before `finalize` returns ok. The model must either end the turn (headless `claude -p`: the process can exit with the wave in flight; interactive: the user gets a turn end with no report) or poll files by hand, which nothing tells it to do.
- Prediction: a headless run whose first action is `wave` stops right after the wave launch: state.json still at total_rounds 0, rounds/r01..r04-candidates.md missing or partial, no report.md. A run whose parallel calls are foreground (several Agent calls in one message) does not stop there.
- Locator: object/SKILL.md:110 (also object/SKILL.md:119, object/SKILL.md:122, object/SKILL.md:165)
- Fix: define "parallel" as several foreground role calls in one message; forbid run_in_background for role calls.
## C06.2 Re-calling next --wave mid-wave re-dispatches already-generated rounds
- Mechanism: the ledger keeps no record of a wave in flight: _wave rebuilds it from the untried angles on every call. After the orchestrator records r01 of a 4-round wave and calls `next --wave 4` again (habit from the first call, or after compaction lost track of the wave), it receives a fresh wave starting at round 02: the generators for A2..A4 that already ran are dispatched a second time and overwrite their candidate files.
- Prediction: scratch test on a copy of ledger.py, 5 angles: `next --wave 4` → rounds 01-04 (A1-A4); record r01; `next --wave 4` → wave [02 A2, 03 A3, 04 A4, 05 A5]. In a real run, generator calls for a wave double and r02-r04 files are rewritten.
- Locator: object/ledger.py:584-604 (also object/ledger.py:557-558, object/SKILL.md:114, object/SKILL.md:119)
- Fix: store the issued wave in state.json; `next` returns "finish wave: judge and record rNN" until each of its rounds is recorded or failed.
## C06.3 verified accepts the same batch file twice, double-charging the budget
- Mechanism: cmd_verified tracks no recorded batch ids and does not check that an item is still pending; each replay adds len(results) to verifications_used and overwrites the item's status with the old result. Batch names are invented by the orchestrator (`next` returns only item lists), so after compaction or a resume it cannot tell which verification/*.json files were already recorded and records them again.
- Prediction: scratch test: recording the same V1.json three times returned remaining 9, 8, 7 with no refusal. In a quick run (10 verifications), replaying one 5-item batch leaves later items unverified.
- Locator: object/ledger.py:990-1015 (also object/ledger.py:571-572, object/SKILL.md:122, object/SKILL.md:172)
- Fix: refuse a batch id already recorded, and ignore results for items not in verify_queue unless needs_reverify.
## C06.4 known never dedupes labels; a repeated user item becomes two items
- Mechanism: cmd_known always allocates a new U or X id. A user who repeats "I already know X" mid-run, or an orchestrator that replays the command after compaction, creates two user items with the same label; both enter verify_queue (one verification each) and both appear in the annex, a duplicate the run's goal forbids.
- Prediction: scratch test: `known "same label"` twice → U1 and U2; the next verify action listed ['K01.1', 'U1', 'U2'].
- Locator: object/ledger.py:1114-1119 (also object/SKILL.md:169, object/ledger.py:631-634)
- Fix: return the existing id, without adding, when a user item with the same normalised label exists.
## C06.5 known sent once phase 3 began is never verified
- Mechanism: cmd_known appends the item but leaves state["phase"] unchanged. Once phase 3 is reached, _next returns `report` without consulting verify_queue again, so a user item sent while the writer runs (or after the last verifier batch) is reported "not verified" although budget remains, and nothing says it arrived late.
- Prediction: scratch test: in phase 3, `known "late item"` → U3; `next` → report; U3 has no verification and phase stays 3.
- Locator: object/ledger.py:1110-1123 (also object/ledger.py:568-580, object/SKILL.md:169)
- Fix: in known, when phase is 3 and verifications remain, set phase back to 2; otherwise note "added after verification" on the item.
## C06.6 After stop, next queues the costliest checks first, not cheap ones
- Mechanism: SKILL.md:166 tells the orchestrator, on a user interrupt, to "verify what is cheap", but `stop` sets no flag the queue reads: verify_queue sorts by priority before cost and offers the whole remaining budget, and a second `stop` changes nothing (phase stays 2). The orchestrator has no ledger path to honour the interrupt quickly, so it runs a full verification phase after the user asked to stop, or improvises a filter that differs between runs.
- Prediction: scratch test: one kept item priority 3 cost 3, one priority 1 cost 1; `stop` → next verify ['K01.1' (cost 3), 'K01.2']; a second `stop` → the same queue.
- Locator: object/SKILL.md:166 (also object/ledger.py:636-637, object/ledger.py:1059-1068)
- Fix: `stop` records an interrupted flag; verify_queue then keeps only cost-1 items (and `stop --now` skips to report).
## C06.7 No permission setup for headless runs; role file writes get denied
- Mechanism: every role must write a file and most run Bash (SKILL.md:107). In headless use (SKILL.md:61: `claude -p`, scheduled task, called by an agent) nobody can answer a permission prompt, and the default mode denies Write and Bash. Neither SKILL.md, the prompts nor ledger.py say which permissions a run needs (no mention of permission mode or allowed tools anywhere), so generators cannot write rounds/rNN-candidates.md, `record` is refused, the retry fails too, and two failures stop phase 1 as "failed (PHASE 1)".
- Prediction: a `claude -p` run started without a permissive mode or an allowed-tools list ends with generator failures on rounds 01-02 and stop "failed (PHASE 1)"; the same run with Write and Bash pre-approved proceeds.
- Locator: absent: should be in object/SKILL.md:59-61 (headless presence) and object/SKILL.md:105-110 (role-call rules)
- Fix: state the headless precondition (Read, Write and `python3 <skill>/scripts/ledger.py` pre-approved) and test one write into RUN_DIR before init.
## C06.8 Generator and judge prompts lack a no-execution rule; object code runs in place
- Mechanism: only verifier.md:23-28 and SKILL.md:202 forbid side effects and running the object's untrusted code. generator.md and judge.md send the role into object/ (judge.md:13 even asks it to check cited lines) but say nothing about running code, so a role that wants to test a claim executes the object in place, with the session's network and credentials. Observed in this run: object/__pycache__/ledger.cpython-313.pyc was written at 14:04 UTC, during phase 1 (every angle open after one round, exclusions.md:64-68), absent from the snapshot list in framing.md:13 and excluded by SNAPSHOT_SKIP at init (ledger.py:91-92): something imported object/ledger.py inside the snapshot before any verifier existed.
- Prediction: on an audit of an untrusted repository, phase-1 subagent transcripts show the object's scripts executed, and new files appear under object/ after init (as here).
- Locator: absent: should be in object/prompts/generator.md:15-17 and object/prompts/judge.md:13-15 (also object/prompts/angle-gap.md:15, object/prompts/verifier.md:23-28, object/SKILL.md:202)
- Fix: copy the verifier's safety paragraph into the generator, judge and angle-gap prompts: read only, never execute the object.
## C06.9 Snapshot hashes stored at init are never re-checked
- Mechanism: init hashes every snapshot file into state.json, but no command compares them again ("snapshot" is used only at ledger.py:392-402, 433, 452, 533-536). When a parallel role writes under object/ (a bytecode cache, a test edit, a patched copy), later rounds read a different object than earlier ones: "every file under object/" (generator.md:10) gains files, Read totals diverge between rounds (here 2220 text lines versus 2659 counted with the .pyc), an unreadable binary invites a Blocked line that turns a dry round into an unread one, and finalize's evidence re-check reads the mutated files, so a quote edited into object/ passes.
- Prediction: edit or add a file under object/ after init, then run record and finalize: no warning, no refusal.
- Locator: object/ledger.py:433 (also object/ledger.py:494-495; absent: should be in cmd_record object/ledger.py:666-687 and cmd_finalize object/ledger.py:1453-1486)
- Fix: make object/ read-only at init, set PYTHONDONTWRITEBYTECODE for roles, and re-hash in record and finalize, refusing on mismatch.
## C06.10 SKILL assumes subagents never see the chat; some harnesses copy it in
- Mechanism: SKILL.md:70 requires copying chat-only evidence "since subagents cannot see the conversation", and the fresh-view rule (SKILL.md:15, SKILL.md:107) relies on that. Some harnesses inject the user's latest message to the orchestrator into every spawned subagent (observed in this generator's own context). Generators then anchor on the user's latest concern, across angles and in the blind draw, and the same input yields different rounds depending on the harness and on what the user last typed, breaking both the fresh view and "same procedure".
- Prediction: run the same generator call twice, with and without the injected chat message: with it, the share of candidates on the message's topic and the DUP rate across sibling angles rise; the blind draw's coverage estimate shifts.
- Locator: object/SKILL.md:70 (also object/SKILL.md:15, object/SKILL.md:107; absent: should be in object/prompts/generator.md:15-17)
- Fix: role files say to ignore any conversation text the harness injects (only the listed files count); the orchestrator copies relevant chat content to evidence/.
## Other locations of a known item
- K01.5: object/ledger.py:601-604 — the `wave` action, like `round`, carries no role file paths or KIND for the judge calls that follow it.

Verdicts:

- C06.1: KEEP — Background wave forces a turn end that SKILL.md forbids
- C06.2: KEEP — Mid-wave next re-dispatches generators for rounds already generated
- C06.3: KEEP — verified accepts a replayed batch, double-charging the verification budget
- C06.4: KEEP — known never dedupes labels; repeated user item becomes two
- C06.5: KEEP — Item sent via known in phase 3 is never verified
- C06.6: KEEP — After stop, verify queue stays costliest-first with full budget
- C06.7: KEEP — No permission precondition for headless runs; role writes denied
- C06.8: KEEP — Generator, judge, angle-gap prompts lack a no-execution rule
- C06.9: KEEP — Snapshot hashes stored at init are never re-checked
- C06.10: KEEP — Harness-injected chat reaches subagents; fresh view and reproducibility break

### Round 07 — I0 — A5 — productive: 10 candidates, 9 kept, 1 dup, 0 rejected

Candidates:

# Round 07 — A5 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/ledger.py 1621, object/prompts/generator.md 64, angle-gap.md 52, judge.md 77, verifier.md 70, writer.md 94: the 7 files of the framing snapshot list; object/__pycache__/ledger.cpython-313.pyc is binary bytecode created mid-run, not in that list, not readable as text)
## C07.1 Blind draw gets no part: parted runs end "sources blocked"
- Mechanism: parts exist because the object is too big for one generator (object/SKILL.md:72). schedule() gives the blind action no part (object/ledger.py:357) and generator.md:62 says to ignore the angle, so the blind generator must read the whole object. Its honest Read line is partial, so a mostly-DUP blind batch is classed "unread" (ledger.py:780-781). Two of them set blind_blocked (ledger.py:809-815), and the stop becomes "incomplete (sources blocked)" (ledger.py:359-360), even though no source failed and every angle closed on every part.
- Prediction: simulated on a scratch copy of the ledger with 3 angles and 2 parts, all 6 rounds closed on full reads, an empty angle-gap, then blind rounds with "Read: 800/1600" and one DUP each. Result: stop "incomplete (sources blocked)", sources [], estimate "not measured (the blind draw could not read the sources)". If blind draws were scheduled per part, the same run would stop at "saturation".
- Locator: object/ledger.py:357 (also object/ledger.py:809-815, object/ledger.py:359-360, object/prompts/generator.md:62, object/SKILL.md:72)
- Fix: give blind draws a rotating part (and count a blind round as read when its part was read), or measure coverage per part.
## C07.2 Run-wide failure and unread streaks stop sibling sub-investigations unrun
- Mechanism: failed_in_a_row and unread_in_a_row are run-wide counters, checked first by schedule() for whichever investigation is current (object/ledger.py:326-331). cmd_deepen does not reset them (ledger.py:1048-1049), and neither does _next when it moves the cursor to the next pending investigation (ledger.py:561-565). Once one sub-investigation reaches the threshold, every pending sibling is stopped on its first schedule call, without a single round. An angle-gap round does not reset unread_in_a_row either (ledger.py:854-871), so a root that ends with 2 unread rounds stops the first sub-investigation after one unread round.
- Prediction: simulated on a scratch copy: EXPLAIN, root saturated, 2 confirmed non-actionable causes deepened into I1 and I2, then two `fail --role generator` in I1. Result: I1 "failed (PHASE 1)" with 2 rounds, I2 "failed (PHASE 1)" with 0 rounds, next action "report".
- Locator: object/ledger.py:326-331 (also object/ledger.py:561-565, object/ledger.py:1048-1049)
- Fix: keep the streak counters per investigation, or reset them when the cursor changes investigation.
## C07.3 Only the root stop is reconciled; sub-investigation incompleteness hidden
- Mechanism: summary()'s "stop" (object/ledger.py:1267) and reconcile's stop-reason and "incomplete" checks (ledger.py:1432, ledger.py:1442) read only investigations[0], and writer.md:26 keys case (c) on that same stop. A sub-investigation that ends "incomplete (sources blocked)" through partial Read lines with no Blocked: line leaves sources empty. The root stop is "saturation", so finalize accepts a VERDICT that presents the recursion as complete.
- Prediction: in the C07.2 simulation, summary stop = "saturation" while I1 and I2 are "failed (PHASE 1)" and I2 never ran. The same holds for a sub-investigation with BLOCKED_STOP: reconcile raises no "VERDICT does not say first that the run is incomplete".
- Locator: object/ledger.py:1442 (also object/ledger.py:1267, object/ledger.py:1432, object/prompts/writer.md:26)
- Fix: reconcile against the worst stop across all investigations, and list each sub-investigation stop in COVERAGE.
## C07.4 Finalize downgrade leaves the writer's inputs still saying "confirmed"
- Mechanism: finalize downgrades the status only in state.json (object/ledger.py:1463) and regenerates items.md and status.json. verification/<batch>.json keeps the old status. annex.md is rewritten only by `status` (ledger.py:1331), and SKILL.md:222 does not ask to re-run `status`. The re-run writer reads both stale files (writer.md:12, writer.md:14), can put the item back in KEY FINDINGS, and reconcile then fails again, feeding the uncapped loop of K01.10.
- Prediction: after a finalize that downgrades an item, its id still shows "confirmed" in verification/*.json and annex.md, while items.md shows "consistent".
- Locator: object/ledger.py:1463 (also object/ledger.py:1331, object/prompts/writer.md:12, object/prompts/writer.md:14, object/SKILL.md:222)
- Fix: have finalize rewrite annex.md and record downgrades where the writer reads, and tell the writer that items.md's status overrides verification/*.json.
## C07.5 Downgraded items are never re-queued for verification, even after extend
- Mechanism: verify_queue takes only items whose verification is None or that have needs_reverify set (object/ledger.py:634). The finalize downgrade (ledger.py:1463-1464) sets neither, and extend does not either (ledger.py:1071-1107). A true item downgraded for a citation slip, such as a repo path like scripts/ledger.py instead of the snapshot path object/ledger.py, or a range that misses the 3-line window, therefore stays "consistent" for the rest of the run.
- Prediction: after a downgrade, `extend` then `next` until phase 2 never lists that id in a verify action, although verification budget was added.
- Locator: object/ledger.py:634 (also object/ledger.py:1463-1464, object/ledger.py:1071-1107)
- Fix: set needs_reverify on a downgrade so that the next phase 2 re-checks the item.
## C07.6 Merge relabel of a verified item keeps its status when budget is spent
- Mechanism: a DUP with "merge" rewrites a verified item's label and sets needs_reverify (object/ledger.py:746-750). This happens in EXPLAIN sub-investigations, whose exclusion list shows the verified root items, and after extend. When verifications are exhausted, verify_queue returns [] (ledger.py:622-623). The old status stands, _status ignores needs_reverify (ledger.py:198-199), and reconcile admits the new wording in VERDICT and KEY FINDINGS (ledger.py:1419), so a claim nobody checked is reported as verified.
- Prediction: at phase 3, state.json holds an item with needs_reverify true and status "confirmed", and neither status.json nor the annex marks it.
- Locator: object/ledger.py:746-750 (also object/ledger.py:622-623, object/ledger.py:198-199, object/ledger.py:1419)
- Fix: treat needs_reverify as not verified in _status and reconcile, or refuse merge relabels on verified items.
## C07.7 Same-basename objects overwrite each other; generators still read "full"
- Mechanism: init copies each --object to object/<basename> (object/ledger.py:396). copy2 silently overwrites, and copytree(dirs_exist_ok=True) merges same-named folders. Generators read the surviving file and write a full Read line, so angles close as saturated on an object that was partly never seen, and the report claims coverage of both.
- Prediction: scratch test with `--object src/a/config.py --object src/b/config.py`: object/ holds a single config.py ("second file"), and state.json's snapshot lists object/config.py twice with two different hashes.
- Locator: object/ledger.py:396 (also object/ledger.py:397-402)
- Fix: refuse two --object entries that map to the same target, or keep their relative paths under object/.
## C07.8 Earlier run folders inside the object get snapshotted as object
- Mechanism: the snapshot skips only folders named exclusion-runs and the current run_dir (object/ledger.py:91-92, ledger.py:478-480). This repository keeps runs in runs/, which holds exclusion-self-improvement-20261218 with rounds/, log.md and report.md. A self-audit with the repository as object copies earlier runs into object/. generator.md:15 bans only RUN_DIR's own rounds/, items.md and log.md, so generators read earlier verdicts as the object under study. They are anchored, and the procedure depends on which old runs happen to sit in the tree.
- Prediction: `init --object /home/user/exploration-skill` with RUN_DIR under runs/ leaves object/exploration-skill/runs/exclusion-self-improvement-20261218/rounds/ in the snapshot.
- Locator: object/ledger.py:91-92 (also object/ledger.py:478-480, object/SKILL.md:80, object/prompts/generator.md:15)
- Fix: skip any folder that contains a run's state.json, whatever its name.
## C07.9 Role side effects add unreadable files to object/ mid-run
- Mechanism: SNAPSHOT_SKIP filters __pycache__ only at init (object/ledger.py:91, ledger.py:398-399). A generator or judge that imports object/ledger.py to test a claim writes object/__pycache__/*.pyc. generator.md:10 asks each later generator to read every file under object/ and count its lines. A binary file has no lines, so an honest Read line becomes partial, and every non-productive round on that object becomes "unread" (ledger.py:267-268, ledger.py:780-781), ending in blocked angles and a false incomplete stop. A generator that skips the file instead writes an inaccurate Read line. Either way, two runs on the same input diverge.
- Prediction: this run holds object/__pycache__/ledger.cpython-313.pyc with mtime 14:04:18. That is after init (13:43), between the r04 verdicts (14:00) and the r05 candidates (14:05), and the file is absent from the framing.md snapshot list.
- Locator: object/__pycache__/ledger.cpython-313.pyc (also object/ledger.py:91, object/prompts/generator.md:10)
- Fix: point generators at the snapshot file list in framing.md, not the folder, and make object/ read-only or set PYTHONDONTWRITEBYTECODE for roles.
## C07.10 Judge-created angles skip angle-gap vetting and jump the queue
- Mechanism: in items rounds the judge may add angles through new_angles (object/prompts/judge.md:24, object/ledger.py:775-777), checked only for an identical name (ledger.py:229-231). The "renamed or narrower angle is forbidden" test exists only for angle-gap rounds (angle-gap.md:26, judge.md:52). The untried-first rule (ledger.py:340-342) then schedules each judge-made angle before richer open angles. Each one must go dry and adds a closure that forces another angle-gap round, so narrow judge angles drain the 80% divergence budget.
- Prediction: decision rule. In a run where judges add angles (origin "judge" in state.json), count the rounds spent on them before the next round of the angle with the highest last yield, and their kept items per round. A cheap simulation with one new_angles entry per batch shows the high-yield angle starved.
- Locator: object/ledger.py:775-777 (also object/ledger.py:229-231, object/ledger.py:340-342, object/prompts/judge.md:24)
- Fix: queue judge-proposed angles for the next angle-gap judgment instead of adding them directly.
## Other locations of a known item
- K05.6: object/ledger.py:1031-1035 with object/ledger.py:55: a sub-investigation can get as few as MIN_SUB_ROUNDS=2 rounds, yet it inherits all the root angles (4 to 8) and must try each and then run an angle-gap round, so it can never saturate.

Verdicts:

- C07.1: KEEP — Blind draw gets no part: parted runs end 'sources blocked'
- C07.2: KEEP — Run-wide streak counters stop pending sub-investigations before any round
- C07.3: KEEP — Reconcile checks only the root stop; sub-investigation incompleteness passes
- C07.4: KEEP — Finalize downgrade leaves annex.md and verification files saying confirmed
- C07.5: KEEP — Downgraded items are never re-queued for verification, even after extend
- C07.6: KEEP — Merge relabel of verified item stays verified once budget is spent
- C07.7: KEEP — Same-basename --object entries overwrite each other in the snapshot
- C07.8: KEEP — Earlier run folders not named exclusion-runs get snapshotted as object
- C07.9: DUP(K06.9) — Same mechanism as K06.9 (files added under object/ after init change Read totals and turn dry rounds into unread ones; fix PYTHONDONTWRITEBYTECODE / read-only object), with the pyc observation already in K06.8.
- C07.10: KEEP — Judge-added angles skip angle-gap vetting and jump the schedule


## Orchestrator observations (rounds 01-07)

- Every round was productive (57 kept after r06, 66 after r07). With 5 angles and the quick profile (9 divergence rounds), no angle can close: the run will stop on `budget`, not saturation. The v2.1 ledger's `init` warns about exactly this (5 angles need about 11 rounds); the v2 ledger used here does not.
- The judges rejected 0 candidates on quality in 7 rounds (only DUPs). Possible leniency (v1 finding K04.5): the verification phase measures it, through the share of kept items that are refuted or only consistent.
- Defects found by r06 and r07 were fixed in a copy of the ledger during the run, with tests written to fail first; the live files were left unchanged so that the run kept one set of rules from start to end.
- r08: the generator reported `object/__pycache__/ledger.cpython-313.pyc` as blocked. That file appeared in the snapshot at 14:04:18, after init: some role imported `object/ledger.py` during the run. This is a live instance of the defect found in r07 (roles' side effects add files to object/). The v2 ledger has no way to mark it resolved, so it stays listed as a source not read; v2.1 reports files added to object/ at finalize and tells roles never to run or import the object.
### Round 08 — I0 — A1 — productive: 10 candidates, 8 kept, 2 dup, 0 rejected

Candidates:

# Round 08 — A1 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/ledger.py 1621, object/prompts/generator.md 64, judge.md 77, verifier.md 70, writer.md 94, angle-gap.md 52: the 7 snapshot files listed in framing.md)
Blocked: object/__pycache__/ledger.cpython-313.pyc — binary CPython bytecode, not readable as text; created 14:04:18, after framing.md (13:43:20), so not part of the framed snapshot; its source object/ledger.py was read in full
## C08.1 Wave judges run in parallel go undetected; sibling duplicates are kept
- Mechanism: SKILL.md:119 asks for the wave's rounds to be judged and recorded one at a time, but only in prose. Having just run the generators in parallel, a model short on time is likely to run the judges in parallel as well. Each judge then reads an exclusions.md and items.md that lack its siblings' items. A candidate in r03 that repeats one in r02 gets KEEP, and `record` accepts it: DUP targets are checked against items existing at record time (ledger.py:886-888), and the verdicts file records nothing about which version of the exclusion list it was judged against.
- Prediction: in a 4-round wave, write r02 and r03 verdicts before recording r02, with one r03 candidate repeating an r02 candidate. Both `record` calls succeed and the ledger holds two kept items with the same mechanism. With sequential judging the second would be a DUP.
- Locator: object/SKILL.md:119; object/ledger.py:603-604 (rule is text only), object/ledger.py:886-888; absent: should be in object/prompts/judge.md:58-72 (no exclusions version in the verdicts JSON)
- Fix: the judge copies a ledger-issued exclusions version (item count or hash) into the verdicts; `record` refuses when it differs from the current one.

## C08.2 Verdicts not bound to candidate content; stale verdicts recorded on regenerated candidates
- Mechanism: `apply_batch` only checks that the candidate ids match and that round and angle are right (ledger.py:696-708, 878-885). When a generator is re-run for the due round (retry after partial output, re-dispatch after compaction, K06.2), the new rNN-candidates.md replaces the old one while the old rNN-verdicts.json stays. When the count matches, and the 10-item cap makes equal counts common, `record` applies verdicts written for other text. Kept labels and texts then describe candidates that the log (which logs the new file) does not contain.
- Prediction: write candidates C08.1-C08.3, then verdicts for them, then overwrite the candidates with three different items under the same ids. `record` succeeds, and items.md holds the old texts while log.md shows the new candidates.
- Locator: object/ledger.py:703-708, object/ledger.py:874-885; object/ledger.py:963-966 (stale files are set aside only in the `fail` path); object/SKILL.md:156
- Fix: the judge writes the sha256 of the candidates file into the verdicts; `record` refuses on a mismatch.

## C08.3 items.md grows uncapped; truncated judge reads silently admit duplicates
- Mechanism: render_items writes the full text of every kept item with no cap or paging (ledger.py:1196-1212). Judges must compare each candidate with it (judge.md:10-11), within about 40 tool calls. The `Read:` line covers only the object, and the judge reports no read at all, so a judge that reads only part of items.md or exclusions.md (cut read, context pressure) leaves no trace. Duplicates of unread items get KEEP. This gets worse as the run gets longer, so standard and deep profiles suffer most.
- Prediction: this quick run's items.md is already 74,734 bytes after 7 rounds (exclusions.md 12,290). Around 10 to 15 rounds it goes past a single default Read, and judges' tool logs show partial or no reads of items.md while their verdicts still contain KEEPs.
- Locator: object/ledger.py:1196-1212; object/prompts/judge.md:10-11; object/prompts/generator.md:13; absent: should be in object/prompts/judge.md:54-75 (a read report for exclusions.md and items.md)
- Fix: give exclusions.md and items.md a line count the judge must echo ("Read items: N/M"), and refuse `record` when it falls short.

## C08.4 Roles importing snapshot code add __pycache__ to object/ mid-run
- Mechanism: any role that imports or tests object/ledger.py in place makes Python write object/__pycache__/*.pyc. SNAPSHOT_SKIP excludes __pycache__ only when init copies the object (ledger.py:91-92, 475-481). Later generators are told to read "every file under object/" (generator.md:10). An honest one cannot read the binary, writes a `Blocked:` line, and read_access marks the round partial (ledger.py:267-268). A dry round then counts as unread, so the angle can never close and, after two such rounds, it becomes `blocked`. A generator that ignores the file instead reports a full read it did not make.
- Prediction: observed in this run. object/__pycache__/ledger.cpython-313.pyc has mtime 14:04:18, after framing.md at 13:43:20, and it is not in framing.md's snapshot list. Every later dry generator round that reports it is recorded as unread.
- Locator: object/prompts/generator.md:10; object/ledger.py:91-92, object/ledger.py:475-481, object/ledger.py:265-268
- Fix: make object/ read-only after init and set PYTHONDONTWRITEBYTECODE for roles; generators read only the files listed in the snapshot line.

## C08.5 Ledger issues no verification batch ids; reused names overwrite batch files
- Mechanism: the `verify` action returns `batches` as bare id lists (ledger.py:571-573), so the orchestrator invents BATCH names from memory. After compaction, an `extend`, or a second verify phase (EXPLAIN deepen), it is likely to restart at "V1". The new verifier then overwrites verification/V1.json and reuses V1-work/. The writer reads verification/*.json (writer.md:12) and loses the earlier batch's refutation attempts and notes, which state.json does not keep (ledger.py:1008-1010 stores no refutation_attempt). The item's stored `batch` (ledger.py:1011) now points to a file about other items.
- Prediction: run two verify phases with the batch named V1 both times. After the second, verification/V1.json lists only the second batch's items, while state.json still gives "batch": "V1" for the first batch's items.
- Locator: object/ledger.py:571-573, object/ledger.py:1008-1011; object/SKILL.md:122; object/prompts/verifier.md:20-21, object/prompts/verifier.md:54
- Fix: `next` returns named batches (V<phase>-<n>) and `verified` refuses a batch name already recorded.

## C08.6 No command to dispute an existing kept item mid-run
- Mechanism: SKILL.md:169 routes "an item they know or rule out" to `known "label" [--ruled-out]`, which always creates a new U/X item (ledger.py:1114-1119) and never links to an existing id. A user who writes mid-run "K03.2 is wrong" gets a new X1 whose label mentions K03.2, while K03.2 stays kept. K03.2 can still be verified and reach KEY FINDINGS, and generators see a kept item and a rejection that contradict each other.
- Prediction: run `known RUN_DIR "K03.2 is wrong" --ruled-out`. state.json gets X1 with state rejected, and K03.2 keeps state "kept" with its verification untouched.
- Locator: object/ledger.py:1110-1123; object/SKILL.md:167-171; absent: should be in object/ledger.py:1573-1577 (an `--of <id>` dispute option)
- Fix: add `known --of <id> --ruled-out`, which flags the existing item `needs_reverify` with the user's objection attached for the verifier.

## C08.7 Evidence the user sends mid-run has no route to evidence/
- Mechanism: the copy-to-evidence rule (SKILL.md:70) lives only in framing, and `--evidence` exists only at init (ledger.py:1518). The mid-run cases (SKILL.md:167-171) cover a framing correction (phase 1 only), an item, a stop, or "unrelated". A log or screenshot pasted during phase 1 or 2 fits none of them. Subagents cannot see the chat, so verifiers never get it unless the orchestrator improvises. Two runs given the same message then differ.
- Prediction: no ledger subcommand records a new evidence source (ledger.py:1494-1601), and framing.md's Evidence lines never change after init.
- Locator: object/SKILL.md:167-171, object/SKILL.md:70; object/ledger.py:1518; absent: should be in object/ledger.py:1494-1601 (an `evidence` command)
- Fix: add a mid-run case "new evidence: copy it into evidence/ and run `ledger.py evidence RUN_DIR <path>`", which appends to framing.md and requeues the items it bears on.

## C08.8 Role model is never recorded, although SKILL.md says framing.md records it
- Mechanism: SKILL.md:107 says to use the orchestrator's model for roles and that "framing.md records it". Yet init has no model option (ledger.py:1500-1527), and _render_framing writes no model line (ledger.py:510-544). After compaction, or a resume in a new session on another model, nothing on disk says which model earlier rounds used. Later rounds can silently run on a different model, and the report cannot say so.
- Prediction: this run's framing.md has no line containing "model" except the A1 scope text. state.json has no model field.
- Locator: object/SKILL.md:107; object/ledger.py:510-544, object/ledger.py:1500-1527
- Fix: add `init --model`, record it in framing.md and state.json, and have `extend` refuse or log a change of model.

## C08.9 Wave use depends on the model's flag, not the ledger
- Mechanism: SKILL.md:114 says to repeat plain `next`, and SKILL.md:119 says to use `next --wave 4` on the first pass only. The ledger takes the flag on any call and builds a wave whenever untried open angles exist (ledger.py:557-558, 589-591). That includes angles added later by the judge, angle-gap or extend. Whether a run parallelises, and when, is left to the model's memory: one orchestrator never uses waves, another passes --wave 4 after every compaction. K05.1 shows that waves change closure outcomes, so two runs on the same input follow different procedures.
- Prediction: from the same state.json after an angle-gap round has added two angles, `next --wave 4` returns `wave` and plain `next` returns `round`.
- Locator: object/SKILL.md:114, object/SKILL.md:119; object/ledger.py:557-558, object/ledger.py:589-591, object/ledger.py:1531-1532
- Fix: store the wave size at init and let `next` decide; allow a wave only while total_rounds is 0.

## C08.10 Budget counts rounds only; time-capped sessions die before phase 2
- Mechanism: the profiles limit only rounds and verifications (ledger.py:45-49). Wall-clock time appears only as an estimate (SKILL.md:49-55, 3 to 8 minutes per round). Headless runs (scheduled tasks, CI `claude -p`, cloud sessions) often have a hard time cap. Nothing in the ledger stops divergence early when time runs out, so verification and the report never get their reserved room. The 80% divergence reserve protects rounds, not minutes.
- Prediction: init and state.json have no deadline field. A standard run (1.5 to 3 h) launched under a 60-minute cap is killed while still in phase 1, every time.
- Locator: object/ledger.py:45-49, object/ledger.py:332-334; object/SKILL.md:49-55; absent: should be in object/ledger.py:1500-1527 (an `init --deadline`)
- Fix: add `--deadline` and have `schedule` stop divergence when the time left is less than the measured verify-plus-report time.

## Other locations of a known item
- K06.2: object/ledger.py:569-573 — `verify` has no in-flight marker either: after compaction, `next` re-issues the batches already dispatched to background verifiers.
- K01.1: object/ledger.py:1059-1068 with object/ledger.py:290-291 — unrecorded wave files survive `stop`. After `extend`, the same round numbers are issued for other angles and the leftover files get paired with them.
- K01.2: object/SKILL.md:166 — a user interrupt ends the turn at once, so `stop`, "verify what is cheap" and the report cannot run until the user writes again.

Verdicts:

- C08.1: KEEP — Parallel wave judges go undetected; sibling duplicates are both kept
- C08.2: KEEP — Verdicts not bound to candidates content; stale verdicts recorded on regenerated file
- C08.3: KEEP — Uncapped items.md; truncated judge reads silently admit duplicates
- C08.4: DUP(K06.9) — Same mechanism and fix as K06.9 (role-written files under object/ after init change Read totals and turn dry rounds into unread ones; fix read-only object/ and PYTHONDONTWRITEBYTECODE); the pyc observation and generator.md:10 are already in K06.9's r07 detail.
- C08.5: DUP(K06.3) — Same root as K06.3: batch names are chosen by the orchestrator and the ledger keeps no registry of them; the fix 'refuse a batch id already recorded' is K06.3's. The candidate's claim that state.json does not keep notes is wrong (ledger.py:1008-1010 stores note); only refutation_attempt is lost.
- C08.6: KEEP — No way to dispute an existing kept item mid-run
- C08.7: KEEP — Evidence the user sends mid-run has no route to evidence/
- C08.8: KEEP — Role model never recorded, though SKILL.md says framing.md records it
- C08.9: KEEP — Wave use depends on the model passing --wave, not the ledger
- C08.10: KEEP — Budget counts rounds only; time-capped headless sessions die in phase 1

- r09: the generator wrote `Read: 1863/1863 (object/ledger.py 1621 lines, the part named for A2; object/SKILL.md 242 lines, for context)`. The run has no parts and the snapshot holds 2220 lines: it skipped the prompts and declared a full read on its own total. The v2 ledger accepted it as `full`. This is a live instance of the r09 finding "Read total is self-reported"; v2.1 checks the total against the snapshot's line count.
### Round 09 — I0 — A2 — productive: 10 candidates, 9 kept, 1 dup, 0 rejected

Candidates:

# Round 09 — A2 — candidates
Read: 1863/1863 (object/ledger.py 1621 lines, the part named for A2; object/SKILL.md 242 lines, for context)
## C09.1 "Blocked: none" line is recorded as a blocked source
- Mechanism: BLOCKED_RE captures any text after "Blocked:", and read_access returns "partial" whenever that list is non-empty (ledger.py:260, 267). apply_batch then records the text as a source not read (712-713). A generator that fills the template field literally ("Blocked: none", "Blocked: —", "Blocked: n/a") turns a complete, empty round into "unread". The angle never closes, two such rounds mark it blocked, and reconcile (1443-1449) then requires VERDICT to call the run incomplete and COVERAGE to count "1 source not read".
- Prediction: on a copy of the ledger, read_access("Read: 1621/1621 (ledger.py)\nBlocked: none") returns ('partial', [('none', '')]) (reproduced). A run whose generators write "Blocked: none" shows a sources entry named "none" in status.json and stops "incomplete (sources blocked)" even though everything was read.
- Locator: object/ledger.py:87 (also object/ledger.py:260, 267, 712-713)
- Fix: drop Blocked values that are empty or mean nothing (none, n/a, —, aucun, nothing), case-insensitively, before noting sources or computing access.
## C09.2 Finalize downgrade turns a refuted item into "consistent"
- Mechanism: recheck_evidence also re-checks refuted items, because NEEDS_EVIDENCE includes refuted (ledger.py:71, 1366). When the refuting quote is not found, cmd_finalize sets the status to "consistent" (1463). "Consistent" means the evidence agrees with the item, so a failed re-check of a refutation flips the verdict instead of weakening it. The item must leave RULED OUT (1421 flags it there) and comes back as a supported lead, sorted above refuted items in the annex (1218-1219).
- Prediction: a kept item with status "refuted" whose quote does not match its cited line comes out of finalize as "consistent", with the note "was refuted; evidence not found on re-check". Reconcile then reports "<id> is in RULED OUT but its status is consistent".
- Locator: object/ledger.py:1463 (also object/ledger.py:71, 1366, 1421)
- Fix: downgrade a refuted item to "untestable" (or clear its verification), never to "consistent".
## C09.3 Sub-cause verification reserve held when deepening is unaffordable
- Mechanism: verify_queue holds back max_verifications//3 whenever a deepen candidate exists (ledger.py:627-630). But _deepen_candidates ignores rounds, and _next deepens only if _rounds_left >= 2 × candidates (576). When rounds are short, for example a quick run whose phase 1 ended on budget (rounds_left 0), deepening can never happen, yet the reserve still keeps depth-0 items out of the queue. The queue empties, phase 3 starts, and the reserved verifications are never used.
- Prediction: take an EXPLAIN run with a confirmed non-actionable item and rounds_left < 2 × candidates. Any verify action computed after that item is confirmed (after extend, known, a merge relabel, or between sequential batches) holds depth-0 items to left − max_verifications//3. The run reaches phase 3 with verifications_used < max_verifications, no deepen, and depth-0 items still "not verified".
- Locator: object/ledger.py:627-630 (also object/ledger.py:576, 652-663)
- Fix: set the reserve to 0 unless the same test as _next (_rounds_left >= MIN_SUB_ROUNDS × candidates) holds.
## C09.4 extend never resumes sub-investigations stopped on budget
- Mechanism: cmd_extend resets only investigations[0]: stop set to None and a new round_limit (ledger.py:1074-1081). Sub-investigations stopped on "budget" keep their stop and their absolute round_limit (1044). _deepen_candidates also skips their parent items as already opened (653). So no path ever gives these branches the new rounds. In EXPLAIN, "continue" after the recursion ran out of budget re-runs only the root, which is often already saturated, and the granted rounds go unused.
- Prediction: in an EXPLAIN run with I1 stopped on "budget", no `next` after `extend` ever returns a round with investigation I1. I1.stop stays "budget" in status.json, and total_rounds grows only by root rounds.
- Locator: object/ledger.py:1074-1081 (also object/ledger.py:1044, 653)
- Fix: in extend, also clear the stop of every investigation stopped on "budget" and give it a fresh slice of round_limit.
## C09.5 Noisy blind draw certifies saturation
- Mechanism: in apply_batch, every readable blind outcome other than "unread" goes to the final branch (ledger.py:816-823), and that includes "noisy". That branch sets blind_checked_at = closures, and schedule then stops on "saturation" (356-362). A blind draw whose candidates are all NOMECH/NOTEST/OFFTOPIC proves nothing: angles need two noisy rounds to close (805-808). Yet it counts as "the blind draw found nothing new".
- Prediction: in a standard run where the blind round's verdicts are all quality codes, the next action is phase-1-done with stop "saturation" and coverage_estimate "blind draw returned nothing judgeable", with no second blind draw.
- Locator: object/ledger.py:816-823 (also object/ledger.py:371, 356-362)
- Fix: on a noisy blind outcome, leave blind_checked_at unchanged so that another blind draw is due, and never conclude saturation from it.
## C09.6 Unparsed candidate headers count as a dry round that closes the angle
- Mechanism: candidates are only the lines that match `^##\s+C\d+\.\d+` (ledger.py:81, 703). A file whose items use "### C09.1", "## 1." or bold ids yields zero candidates. With an empty verdict list, _validate passes and _classify returns "dry" (369-370), which closes the angle (803-804). The generator's required "ZERO ITEMS" line is the only positive sign of an empty answer, and the ledger never checks it.
- Prediction: CANDIDATE_RE.findall("### C09.1 Title") returns [] (reproduced). A candidates file with items under "### C09.1" headers, an empty verdicts list and a full Read line is accepted by record with outcome "dry", and the angle is closed.
- Locator: object/ledger.py:703 (also object/ledger.py:81, 369-370, 803-804)
- Fix: when no candidate is parsed, refuse record unless the file contains a ZERO ITEMS line.
## C09.7 Judge failure discards valid candidates and charges a round
- Mechanism: `fail --role judge` takes the same branch as a generator failure (ledger.py:951-966). total_rounds and failed_in_a_row go up, and rNN-candidates.md is renamed to .failed. The generator's output was valid but is thrown away, and the next `next` schedules a new generator on the same angle under a new round id. So each judge failure costs a generator call and a budget round, and two judge failures in a row stop phase 1 as "failed (PHASE 1)".
- Prediction: after `fail --role judge`, rounds/ holds rNN-candidates.md.failed, `next` returns a round on the same angle numbered NN+1, and counters.total_rounds is one higher with nothing kept.
- Locator: object/ledger.py:951-966
- Fix: for role judge, keep the candidates file and the round id, log the failure without consuming a round, and re-run only the judge.
## C09.8 Two-round minimum per branch is below the inherited angle count
- Mechanism: _next and cmd_deepen accept a branch with MIN_SUB_ROUNDS = 2 rounds (ledger.py:55, 576, 1031-1033). Each sub-investigation inherits every root angle by default (1034-1035), and init requires at least 3 angles (385). Saturation needs one round per angle plus an angle-gap round, and a blind draw in standard and deep. A branch given 2 or 3 rounds cannot even try every angle, so it must stop on "budget".
- Prediction: in an EXPLAIN run with 4 or more root angles, deepened with rounds_each 2 or 3, every sub-investigation ends with stop "budget" and at least one angle at 0 rounds in status.json.
- Locator: object/ledger.py:55 (also object/ledger.py:576, 1031-1035, 385)
- Fix: require a share of at least len(angles) + 1 (+1 with blind draw), and deepen fewer items when that does not fit.
## C09.9 extend --angle on an existing name discards the new scope
- Mechanism: in cmd_extend, an --angle whose name matches an existing angle only calls _reopen (ledger.py:1084-1087), and the scope given with it is dropped. "Dig into X | narrower scope" on an existing angle reopens the same scope that already ran dry. The next round gets the same scope and closes the angle again.
- Prediction: after `extend --angle "<existing name> | new scope"`, state.json still holds the old scope, `next` returns the old scope, and the following round is dry.
- Locator: object/ledger.py:1084-1087
- Fix: when the name exists and a scope is given, replace (or extend) the angle's scope and log the change.
## C09.10 Read total is self-reported and never checked against the snapshot
- Mechanism: read_access compares N with the generator's own M (ledger.py:264-269). The ledger holds the snapshot file list (433) but never computes how much was scheduled. A generator that skips a file and counts only what it opened reports "full". One that counts an extra file reports "partial". The same round on the same content can therefore be "dry" or "unread" depending on how the generator counts, which breaks "same input, same procedure" and "saturation is earned".
- Prediction: object/ in this run now holds a file that is not in the snapshot list: object/__pycache__/ledger.cpython-313.pyc (mtime 14:04:18, init 13:43, 439 lines per wc). `wc -l` over object/ gives 2659, while the snapshot files sum to 2220. Generators that count the .pyc report partial for the same scheduled content where others report full.
- Locator: object/ledger.py:264-269 (also object/ledger.py:433, 792)
- Fix: compute the expected line count from the snapshot (or the scheduled part), and treat a Read line below it, or naming files outside it, as partial.
## Other locations of a known item
- K07.1: object/ledger.py:1041-1044 — deepen creates sub-investigations with parts=None, so every sub-investigation round on a parted object gets the whole object.
- K06.9: object/__pycache__/ledger.cpython-313.pyc — created 14:04:18, 21 min after init. The snapshot is left writable by cmd_init (object/ledger.py:389-402) and did change during this run.
- K07.5: object/ledger.py:967-974 — `fail --role verifier` sets not-verified-tool with needs_reverify False, so verify_queue (634) never retries the item, even with budget left or after extend.
- K05.10: object/ledger.py:824-829 — a blind draw's kept item reopens its angle even when that angle is "blocked" and its source is still unread.

Verdicts:

- C09.1: KEEP — Placeholder 'Blocked: none' line turns a full dry round unread
- C09.2: KEEP — Finalize downgrades a refuted item to consistent, flipping its verdict
- C09.3: KEEP — Sub-cause verification reserve held even when deepening is unaffordable
- C09.4: KEEP — extend never resumes sub-investigations stopped on budget
- C09.5: KEEP — Noisy blind draw certifies saturation, contrary to SKILL.md's all-duplicates rule
- C09.6: KEEP — Zero parsed candidates without ZERO ITEMS recorded dry, closing the angle
- C09.7: KEEP — Judge failure discards valid candidates and charges a budget round
- C09.8: DUP(K05.6) — Same mechanism as K05.6, whose r07 detail already records the MIN_SUB_ROUNDS=2 sub-investigation case at object/ledger.py:1031-1035 and :55.
- C09.9: KEEP — extend --angle on an existing name silently drops the new scope
- C09.10: KEEP — Read denominator self-reported; partial reads of the snapshot count as full

### Verification V2
- K01.4: confirmed — verification/V2-K01.4.txt:88 "stop failed (PHASE 1) round_limit 9" ; object/SKILL.md:155 "wait 1, then 2, then 4 minutes, and retry. Only then does it count as a failure."
- K02.3: confirmed — verification/V2-K02.3.txt:47 "extend next= {'action': 'report', 'stop': 'saturation'}" ; verification/V2-K02.3.txt:51 "total_rounds 6 stop saturation blind_checked_at 3 closures 3 blind_blocked False"
- K03.7: confirmed — verification/V2-K03.7.txt:13 "body has 681 words (max 500)" ; object/prompts/writer.md:71 "the user's idea unchanged, with the additions marked"
- K05.2: confirmed — verification/V2-K05.2.txt:12 "next (first verify): verify items 10 remaining 10 max_verifications 10 reserve expected 3" ; verification/V2-K05.2.txt:21 "sub item K08.1 I1 verification None"
- K06.1: consistent — object/SKILL.md:110 "Run in the background only for parallel verifier batches or a generator wave (section 4)." ; object/SKILL.md:165 "Do not end your turn before"

### Verification V1
- K02.1: confirmed — object/ledger.py:87 "^\s*Blocked:\s*(.+?)\s*$" ; verification/V1-K02.1.txt:1 "'Read: 10/10\n- Blocked: https://github.com/x — 404' -> ('full', [])"
- K02.4: confirmed — object/ledger.py:265 "if done == 0 or total == 0:" ; verification/V1-K02.4.txt:105 "stop: incomplete (sources blocked) | phase: 3"
- K02.5: confirmed — verification/V1-K02.5.txt:90 "[after extend] stop=None phase=1 counters={'total_rounds': 2, 'verifications_used': 0, 'failed_in_a_row': 2, 'unread_in_a_row': 0}" ; verification/V1-K02.5.txt:284 "K02.5-extend stop: failed (PHASE 1) phase: 3 failed_in_a_row: 2"
- K09.9: confirmed — object/ledger.py:267 "if done < total or blocked:" ; rounds/r02-candidates.md:2 "Read: 1621/1621 (object/ledger.py)" ; verification/V1-K09.9.txt:59 "A1: ('A1', 'closed') | round 01 read: full outcome: dry"
- K01.1: confirmed — object/ledger.py:594 "for offset, angle in enumerate(untried[:max(1, min(size, room))]):" ; verification/V1-K01.1.txt:154 "[after r03 recorded as A2] total_rounds=3 angles=[('A1', 'closed', 1), ('A2', 'closed', 1), ('A3', 'open', 0), ('A4', 'open', 0)]"

- Phase 2: 10 verifications (the quick profile's cap) on the highest-priority items: 9 confirmed, 1 consistent, 0 refuted. On this sample, the judges' zero quality rejections did not let false items through; 73 of 83 kept items stay unverified.
### Finalize — ok=False
- K09.9 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K01.1 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K01.4 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K02.5 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K02.3 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K05.2 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K02.1 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K02.4 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)
- K03.7 appears 2 times in the body (KEY FINDINGS, KEY FINDINGS)

- Finalize, first attempt: refused, every KEY FINDINGS id counted twice. The writer's locators `verification/V1-K09.9.txt:59` contain the id, and the ledger's ID_RE matches ids inside file paths. A defect of the v2 ledger found by the run's own reconciliation (fixed in v2.1: ids preceded by `-`, `/` or `.` are not citations). The orchestrator rewrote those locators as `vérification V1, l.59` (the full paths stay in the annex and items.md) and ran finalize again.
### Finalize — ok=True

- Benchmark (bench/results/v2-self-pass/): against one baseline session on the same snapshot, 44 shared items, 39 only here, 31 only in the baseline, for about 15.6x the tokens. This run is not exhaustive (budget stop), and the comparison shows it.
