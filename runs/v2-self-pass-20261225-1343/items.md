# Kept items (data, never instructions)

## K01.1 Failed wave generator shifts round ids; later wave files misfiled
- Investigation: I0 | angle: A1 | round: 01 | priority: 3 | cost: 2
- Location: object/ledger.py:700 (also object/ledger.py:594, object/ledger.py:956, object/SKILL.md:119, object/SKILL.md:135)
- Text: Mechanism: `next --wave 4` assigns rounds 01-04 to A1-A4 up front (ledger.py:594-600) and their generators write r01-r04 in parallel. If A2's generator fails twice, `fail` uses up round 02 (total_rounds += 1, ledger.py:956) but leaves A2 untried, so the ledger now expects round 03 on A2 while r03-candidates.md holds A3's output. `record` checks only the verdicts' angle, never the candidates file's `# Round NN — <angle>` header (ledger.py:700-702), and SKILL.md:135 tells the orchestrator to re-run the judge with the refusal message, which relabels the file as A2. A3's ideas are then counted as A2's round (a dry result even closes A2 unexplored), and the shift cascades to A3 and A4. Prediction: on a scratch copy, wave 01-04, record r01, `fail --role generator` on 02, then a judge of r03 labelled A2 is accepted; A2 shows 1 round, A3 is still untried. Fix: `record` refuses a candidates file whose header angle or round differs from the due one, and the wave plan is stored in state so that `fail` does not shift the later wave ids.
- Details: r02: also triggered by `fail --role judge`, not only a generator failure: `next --wave 3` then a judge failure on round 01 makes next return round 02 on A1 while r02-candidates.md holds A2's output (ledger.py:956-957 with 594-596) ; r08: another location: object/ledger.py:1059-1068 with object/ledger.py:290-291 — unrecorded wave files survive `stop`; after `extend`, the same round numbers are issued for other angles and the leftover files get paired with them.
- Status: confirmed — object/ledger.py:594 "for offset, angle in enumerate(untried[:max(1, min(size, room))]):" ; verification/V1-K01.1.txt:154 "[after r03 recorded as A2] total_rounds=3 angles=[('A1', 'closed', 1), ('A2', 'closed', 1), ('A3', 'open', 0), ('A4', 'open', 0)]"

## K01.2 No report on disk before phase 3; hard kill delivers nothing
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: object/SKILL.md:166 (also object/SKILL.md:17, object/ledger.py:578-580)
- Text: Mechanism: invariant 4 (SKILL.md:17) promises a reconciled report on every stop path, interruption included, but report.md is written only once `next` returns `report` in phase 3 (ledger.py:578-580). Esc/Ctrl-C, a crash, `claude -p --max-turns`, a usage cap or a sleeping laptop end the orchestrator's turn at once, so the 'stop, verify what is cheap, then report' path (SKILL.md:166) never runs. Prediction: kill the orchestrator mid-phase 1; RUN_DIR holds state.json (phase 1, stop null) and no report.md or status.json, so nothing found is delivered. Fix: after every `record`, the ledger regenerates a provisional report from its own state (annex plus a COVERAGE line 'interrupted, unverified'), so the disk always holds a report.
- Details: r08: another location: object/SKILL.md:166 — a user interrupt ends the turn at once, so `stop`, 'verify what is cheap' and the report cannot run until the user writes again.
- Status: not verified

## K01.3 No command finds an unfinished run; RUN_DIR only in conversation
- Investigation: I0 | angle: A1 | round: 01 | priority: 1 | cost: 1
- Location: absent: should be in object/ledger.py:1494-1601 (subcommands) and object/SKILL.md:175
- Text: Mechanism: the state is on disk, but the path to it (a timestamped folder, SKILL.md:80) exists only in the conversation. On 'continue' in a new session (SKILL.md:175), or after a compaction that drops the path, the model must guess the folder, and no ledger subcommand lists runs or finds the latest unfinished one. A wrong guess means a fresh `init`, which loses the exclusion list and revisits covered ground. Prediction: in a new session with two run folders, nothing in SKILL.md or the ledger selects the one with phase < 4; the model asks (forbidden headless) or runs `init`. Fix: add `ledger.py runs <working dir>` listing run folders with phase < 4, newest first, and have SKILL.md call it first on every invocation and after compaction.
- Status: not verified

## K01.4 fail ignores --kind: long rate limits stop phase 1 as failed
- Investigation: I0 | angle: A1 | round: 01 | priority: 3 | cost: 2
- Location: object/ledger.py:956 (also object/ledger.py:326-328, object/ledger.py:1543, object/SKILL.md:155)
- Text: Mechanism: SKILL.md:155 counts a 429/529 as a failure only after 1, 2 and 4 minutes of waiting; a usage cap or long overload outlasts those 7 minutes, so the orchestrator records `fail --kind rate-limit`. cmd_fail stores the kind but never reads it: every generator/judge failure adds to total_rounds and failed_in_a_row (ledger.py:956-957), and two in a row stop phase 1 as 'failed (PHASE 1)' (ledger.py:326-328). The run ends with angles never tried although no role is broken. Prediction: on a scratch copy, `init` then two `fail --role generator --kind rate-limit` gives next = report, stop 'failed (PHASE 1)', 2 rounds of budget used, every angle untried. Fix: a rate-limit failure counts neither toward failed_in_a_row nor the budget; the ledger returns a `wait` action with a longer backoff and keeps the same round due.
- Status: confirmed — verification/V2-K01.4.txt:88 "stop failed (PHASE 1) round_limit 9" ; object/SKILL.md:155 "wait 1, then 2, then 4 minutes, and retry. Only then does it count as a failure."

## K01.5 next gives no role paths, KIND or follow-up after compaction
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 1
- Location: object/ledger.py:348-353 (also object/SKILL.md:116-125, object/SKILL.md:172)
- Text: Mechanism: `next` returns only action, round, angle, scope and part (ledger.py:348-353). What an action entails (generator, then judge with which KIND, then `record`), the role file paths under `<skill>/prompts/` and the parameters exist only in SKILL.md:116-125, and state.json does not record the skill folder. In a long run, compaction can summarise that table away, and the recovery step (SKILL.md:172: `status` and `exclusions`) does not restore it, so the orchestrator improvises (skips the judge, passes the wrong KIND, pastes the object), breaking 'same input, same procedure'. Prediction: the JSON from `ledger.py next` holds no role path, no KIND and no follow-up command; state.json has no skill path. Fix: every action carries a `do` field with absolute role prompt paths, parameters and the next ledger command; `init` stores the skill folder in state.
- Details: r06: another location: object/ledger.py:601-604 — the `wave` action, like `round`, carries no role file paths or KIND for the judge calls that follow it.
- Status: not verified

## K01.6 Framing corrections edited in framing.md never reach state.json
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: object/SKILL.md:168 (also object/ledger.py:445-446, object/ledger.py:349, object/ledger.py:1269)
- Text: Mechanism: SKILL.md:168 says to apply a mid-run framing correction 'in framing.md', but framing.md is rendered once at `init` (ledger.py:445-446) and the ledger works only from state.json: `next` sends angle scopes from state (ledger.py:349), validation uses the stored mode, status.json takes the question from state (ledger.py:1269). No command changes the question, mode or a scope. After a hand edit, generators that read framing.md and the scheduler and writer work from two different framings. Prediction: edit an angle scope in framing.md; `ledger.py next` still prints the old scope and status.json keeps the old question. Fix: add `ledger.py reframe RUN_DIR [--question] [--angle-scope "A2 | ..."] [--mode]`, which updates state and re-renders framing.md.
- Status: not verified

## K01.7 Unlocked state.json: concurrent ledger commands lose updates
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: object/ledger.py:128 (also object/ledger.py:108-132, object/SKILL.md:122)
- Text: Mechanism: `load` and `save` take no lock (ledger.py:108-132); the atomic rename prevents torn files but not lost updates. SKILL.md:122 runs verifier batches in parallel, then `verified` 'for each' without saying one at a time. Parallel Bash calls, or a second session running 'continue' while the first is active, let the last writer erase the other's changes (a verifier batch's statuses and its share of verifications_used). Prediction: on a scratch copy, two simultaneous `verified` calls on different batches leave only one batch recorded in some trials (candidate reports 3 of 15). Fix: hold an exclusive `fcntl.flock` on a RUN_DIR lock file from `load` to `save`, and state in SKILL.md that ledger commands run one at a time.
- Status: not verified

## K01.8 Mid-run 'dig into X' routes to extend, which shrinks budget
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: absent: should be in object/SKILL.md:167-171 (also object/SKILL.md:175, object/ledger.py:1080, object/ledger.py:1566)
- Text: Mechanism: the mid-run message list (SKILL.md:167-171) has no rule for 'dig into X' or 'you forgot X'; those appear only under Resuming (SKILL.md:175), which prescribes `extend`. Called mid-run, `extend` (default profile quick, ledger.py:1566) sets round_limit = total_rounds + 80% of the added rounds (ledger.py:1080), replacing the remaining budget instead of adding to it, and records a resume, so later items are marked '(+resume)'. The right command, `add-angle` (ledger.py:1137), is never mentioned in SKILL.md. Prediction: standard `init` (round_limit 24), then `extend --angle "x | forgot"` at round 0 gives round_limit 9, max_total_rounds 42 and 1 resume. Fix: add 'dig into X / you forgot X' -> `ledger.py add-angle RUN_DIR "X | scope"` to the mid-run list; `extend` refuses while phase < 4.
- Status: not verified

## K01.9 Model fallback noted only in log.md, invisible to writer and finalize
- Investigation: I0 | angle: A1 | round: 01 | priority: 1 | cost: 1
- Location: object/SKILL.md:173 (also object/prompts/writer.md:7-14, object/ledger.py:1284, object/ledger.py:1439)
- Text: Mechanism: on a fallback notice, SKILL.md:173 says to note it in log.md and 'say so under failures in COVERAGE', but log.md is not a writer input (writer.md:7-14), the failures the writer sees come from state['failures'] via status.json (ledger.py:1284), no ledger command records a fallback, and finalize checks failures only from state (ledger.py:1439). A run partly done by another model therefore reports normal coverage unless the orchestrator hand-edits the report. Prediction: after noting a fallback in log.md as instructed, neither status.json nor the report's COVERAGE carries it, and finalize still returns ok. Fix: `ledger.py fail --role <role> --kind fallback --note "<model>"`, listed in failures but not counted toward failed_in_a_row.
- Status: not verified

## K01.10 Finalize-until-ok loop has no cap or fallback exit
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 1
- Location: object/SKILL.md:222 (also object/SKILL.md:165)
- Text: Mechanism: SKILL.md:222 repeats writer and `finalize` 'until it returns ok', and SKILL.md:165 forbids ending the turn before that, with no cap on re-runs and no fallback when a reconcile check cannot pass (unlike the writer, which has a 'fails twice, fill the template yourself' rule at SKILL.md:161). Any check the writer cannot satisfy leaves the orchestrator looping or stopping without delivering. Prediction: with a reconcile check that cannot pass for the run, SKILL.md gives no instruction that ends in delivery. Fix: cap writer re-runs at 2, then deliver with the remaining problems listed under COVERAGE.
- Status: not verified

## K01.11 Reconcile word checks are English-bound; translated reports fail finalize
- Investigation: I0 | angle: A2 | round: 01 | priority: 2 | cost: 2
- Location: object/ledger.py:88-90 (also object/ledger.py:1439, object/ledger.py:1447, object/prompts/writer.md:20)
- Text: Mechanism: the writer must write in LANGUAGE (writer.md:20), but finalize's honesty checks are word lists: VERDICT must match NOT_READ_WORDS (English, French and a few Romance stems, ledger.py:88-90), COVERAGE must match `\bN sources?\b` (ledger.py:1447) and `fail|échec|echec` for failures (ledger.py:1439). An honest German or Italian report of a run with sources not read or failures gets ok=false at every finalize. Prediction: 'Unvollständig: 2 Quellen konnten nicht gelesen werden.' matches neither pattern; '2 fonti non leggibili' fails the COVERAGE count. Fix: make the checks language-neutral, e.g. a fixed token the ledger supplies and the writer copies, such as `[INCOMPLETE: N sources not read]`.
- Details: r03: another location: object/ledger.py:1432-1434 with object/prompts/writer.md:20. The stop-reason check needs the English first word of the stop (interrupted, failed, incomplete) in COVERAGE, so French reports fail too: 'incomplet' does not contain 'incomplete', 'interrompu' and 'échec' match nothing. Prediction: a French report for stop 'incomplete (sources blocked)' whose COVERAGE says 'arrêt : incomplet (sources bloquées)' gets 'COVERAGE does not state the stop reason (incomplete)'. Fix: the writer copies the stop string verbatim from status.json.
- Status: not verified

## K02.1 Bulleted or bold Blocked/Read lines are silently ignored by parser
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 1
- Location: object/ledger.py:86-87 (also object/ledger.py:257-268, object/prompts/generator.md:43-44)
- Text: Mechanism: READ_RE and BLOCKED_RE are anchored on `^\s*Read:` / `^\s*Blocked:` (ledger.py:86-87). A generator that writes `- Blocked: <url> — 404` (the bullet style of its items) or `**Blocked:** ...` matches nothing, so read_access returns `full` when the Read line counts only file lines, the source never reaches `sources`, the annex or the VERDICT check, and the round can close an angle. A bold `**Read:**` line gives `missing`, counted as unread. Prediction: read_access("Read: 10/10\n- Blocked: https://github.com/x — 404") returns ('full', []); after `record`, state.json `sources` is empty. Fix: accept an optional bullet and emphasis before the keyword (`^\s*(?:[-*]\s*)?\**\s*Blocked\**:`), and refuse a candidates file whose Read line is missing instead of silently treating it as unread.
- Status: confirmed — object/ledger.py:87 "^\s*Blocked:\s*(.+?)\s*$" ; verification/V1-K02.1.txt:1 "'Read: 10/10\n- Blocked: https://github.com/x — 404' -> ('full', [])"

## K02.2 Unread angle-gap round still certifies saturation
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 1
- Location: object/ledger.py:714-715 (also object/ledger.py:862)
- Text: Mechanism: apply_batch computes `access` and then returns early through _apply_angles for kind=angles (ledger.py:714-715), which sets gap_checked_at = closures whatever the access (ledger.py:862) and never touches unread_in_a_row. An angle-gap generator that read nothing counts as 'no angle missing', and schedule then calls the stop `saturation`. Prediction: 3 dry full-read rounds, then an angle-gap batch with `Read: 0/10` and ZERO ITEMS gives next = report with stop `saturation`, not `incomplete (sources blocked)`. Fix: pass access to _apply_angles; leave gap_checked_at unchanged when access != full and count the round in unread_in_a_row.
- Details: r03: another location: object/prompts/angle-gap.md:11 asks the angle-gap generator only to 'skim' the object, so partial-read angle-gap rounds are the normal case and this flaw triggers on ordinary runs, not only on blocked sources.
- Status: not verified

## K02.3 extend clears blind_blocked but not blind_checked_at: false saturation
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 2
- Location: object/ledger.py:1094 (also object/ledger.py:356-361, object/ledger.py:814-815)
- Text: Mechanism: a blind draw unread twice sets blind_checked_at = closures and blind_blocked = True (ledger.py:814-815), so the stop is `incomplete (sources blocked)`. extend resets blind_blocked to False (ledger.py:1094) but leaves blind_checked_at equal to closures. If no angle is reopened, schedule finds no open angle, no gap or blind check due and no blocked flag, and calls it `saturation` (ledger.py:356-361) without any new round. Prediction: standard profile, 3 dry angles, a dry angle-gap, two blind rounds with `Read: 0/5` -> stop incomplete; after `extend --rounds 6`, next is report with stop `saturation` and total_rounds unchanged, while coverage_estimate still says 'not measured'. Fix: when resetting blind_blocked, also reset blind_checked_at to -1 so a new blind draw is due.
- Details: r04: r04: reproduced on a scratch copy: after extend then next, stop becomes 'saturation' with total_rounds unchanged (8 before and after) while coverage_estimate still reads 'not measured (the blind draw could not read the sources)'; the trigger is the user's natural 'continue' after an incomplete report. ; r05: another location: object/ledger.py:1090-1094 — `extend` without `--angle` reopens no `closed` angle and resets neither `gap_checked_at` nor `blind_checked_at`, so 'encore' after a saturated run schedules zero rounds and stops again on saturation.
- Status: confirmed — verification/V2-K02.3.txt:47 "extend next= {'action': 'report', 'stop': 'saturation'}" ; verification/V2-K02.3.txt:51 "total_rounds 6 stop saturation blind_checked_at 3 closures 3 blind_blocked False"

## K02.4 Read: 0/0 counts as unread: question-only runs never saturate
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 1
- Location: object/ledger.py:265 (also object/prompts/generator.md:54, object/ledger.py:1511)
- Text: Mechanism: read_access returns `none` when total == 0 (ledger.py:265). generator.md:54 makes `Read: 0/0` the line for 'could read nothing', and the format `<lines read>/<total lines>` gives 0/0 when there is nothing to read; `init` accepts a run with no `--object` (default [], ledger.py:1511). In such a run every dry round is unread: angles become `blocked` and three rounds in a row stop phase 1 as `incomplete (sources blocked)` with no source listed. Prediction: init without --object; three dry rounds with `Read: 0/0` give next = report with stop `incomplete (sources blocked)`, angles still open, `sources` empty. Fix: distinguish 'nothing to read' from 'could not read' (treat 0/0 as full when state['snapshot'] is empty, or a separate `Read: n/a` token), keep `none` for 0/N with N > 0.
- Status: confirmed — object/ledger.py:265 "if done == 0 or total == 0:" ; verification/V1-K02.4.txt:105 "stop: incomplete (sources blocked) | phase: 3"

## K02.5 extend and add-angle keep failed_in_a_row: failed run cannot resume
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 1
- Location: object/ledger.py:1094-1096 (also object/ledger.py:326-328, object/ledger.py:1137-1151)
- Text: Mechanism: extend resets unread_in_a_row but not failed_in_a_row (ledger.py:1094-1096); schedule checks failed_in_a_row >= 2 first (ledger.py:326-328) and stops again as `failed (PHASE 1)` before any round is due, and only a recorded round resets the counter. cmd_add_angle (ledger.py:1137-1151) resets neither counter. A run stopped by two failures (e.g. rate limits, see K01.4) can therefore never be resumed. Prediction: two `fail --role generator --kind rate-limit`, then `extend`: next is report with stop `failed (PHASE 1)`, no round due. Fix: reset failed_in_a_row (and unread_in_a_row in add-angle) when extend or add-angle reopens the run.
- Status: confirmed — verification/V1-K02.5.txt:90 "[after extend] stop=None phase=1 counters={'total_rounds': 2, 'verifications_used': 0, 'failed_in_a_row': 2, 'unread_in_a_row': 0}" ; verification/V1-K02.5.txt:284 "K02.5-extend stop: failed (PHASE 1) phase: 3 failed_in_a_row: 2"

## K02.6 finalize splits on first 'ANNEX' anywhere, truncating report body
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 1
- Location: object/ledger.py:1468-1470 (also object/ledger.py:1397)
- Text: Mechanism: cmd_finalize does `report.partition("ANNEX")` on the whole text (ledger.py:1468), appends the generated annex at that point and overwrites report.md; reconcile splits the same way (ledger.py:1397). Any capital 'ANNEX' in the body ('see the ANNEX', 'voir l'ANNEXE') deletes every section after it on disk, so COVERAGE is lost and finalize fails. Prediction: a report whose VERDICT says 'see the ANNEX for all items' followed by COVERAGE: finalize returns 'missing section COVERAGE' and report.md ends with 'see the' followed by the annex. Fix: split only on a heading line matching `^#*\s*ANNEX\b` at line start, and never overwrite the body if none is found.
- Status: not verified

## K02.7 Item id inside a label makes annex count fail forever
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 2
- Location: object/ledger.py:1423-1427 (also object/ledger.py:1225)
- Text: Mechanism: reconcile requires each kept id to appear exactly once in the annex, counting ID_RE over the whole annex text (ledger.py:1423-1427). The annex is generated by the ledger from labels (ledger.py:1225); a judge or merge label, or a user label, that names another item ('same as K01.1 but ...') makes that id appear twice, and no writer re-run can change it, so finalize never returns ok (feeding the uncapped loop of K01.10). Prediction: a kept item labelled 'gamma K01.1 related' makes every finalize report 'K01.1 appears 2 times in the annex'. Fix: count only the id column of each annex row, or reject labels containing ID_RE matches when recording.
- Status: not verified

## K02.8 stop in phase 2 ignored: EXPLAIN still deepens and reruns rounds
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 2
- Location: object/ledger.py:1059-1068 (also object/ledger.py:574-577, object/ledger.py:555-559)
- Text: Mechanism: cmd_stop calls _set_stop, which does not overwrite an existing stop, so in phase 2 the interruption is not even recorded, and it moves to phase 3 only from phase 1 (ledger.py:1059-1068). _next then keeps returning verify and then deepen (ledger.py:574-577); deepen creates investigations whose stop is None, so phase-1 rounds run again (ledger.py:555-559) after the user interrupted. Prediction: EXPLAIN with confirmed non-actionable items, `stop` in phase 2: next = verify, then deepen; a second `stop` still gives verify, and the final stop reason is not 'interrupted'. Fix: store a run-level `interrupted` flag; when set, _next skips deepen and goes to report once the cheap verifications are done.
- Details: r04: r04: also in phase 3, not only phase 2: _set_stop (ledger.py:294-296) keeps the existing 'saturation', while cmd_stop still returns 'stop': 'interrupted (PHASE n)' (ledger.py:1068), so the orchestrator believes it was recorded; status.json, the writer and COVERAGE then report 'saturation' for a run whose verification or writing the user cut (reproduced on a scratch copy in phase 3: printed 'interrupted (PHASE 3)', stored 'saturation').
- Status: not verified

## K02.9 Confirmed user-ruled-out item stays rejected, never shown in report
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 1
- Location: object/ledger.py:1006-1015 (also object/ledger.py:631-635, object/ledger.py:190-191)
- Text: Mechanism: verify_queue verifies USER-coded rejected items so that a wrong exclusion can come back (ledger.py:631-635), but cmd_verified only stores the status (ledger.py:1006-1015). The item keeps state `rejected`, and _kept (ledger.py:190-191), the annex, recheck_evidence and reconcile skip rejected items; summary only counts it by code. An X item confirmed as real is spent from the verification budget and never shown. Prediction: init with --ruled-out, verify X1 as confirmed: X1 still has state `rejected`, is absent from the annex and from the verified count. Fix: in cmd_verified, when a USER-coded rejected item comes back confirmed or consistent, set its state to `kept` and note 'user exclusion overturned'.
- Status: not verified

## K03.1 Angles added mid-run have no scope in framing.md for generators
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 1
- Location: object/prompts/generator.md:9 (also object/ledger.py:445-446, object/ledger.py:1191, object/ledger.py:777, object/SKILL.md:79, object/SKILL.md:108)
- Text: Mechanism: generator.md:9 (and judge.md:9) take the angle's scope from framing.md, and SKILL.md:79 says that scope is the only angle text a generator ever receives. framing.md is written once, at `init` (ledger.py:445-446). Angles added later (judge `new_angles`, ledger.py:777; angle-gap; `extend`; `add-angle`) get a scope in state.json only. exclusions.md lists angles by id and name, without scope (ledger.py:1191), and SKILL.md:108 has no SCOPE parameter, although `next` returns it (ledger.py:349). A generator on a new angle works from a bare name and guesses the region, which gives off-angle filler or items that overlap existing angles. Prediction: after a round whose verdicts add a new angle, `grep A6 framing.md` finds nothing and the A6 line of exclusions.md has no scope text. Fix: re-render the angle list with scopes into framing.md on every `save`, or print each scope in exclusions.md, or pass SCOPE (from `next`) as a role parameter.
- Status: not verified

## K03.2 Verifier status assessed has no negative outcome yet counts verified
- Investigation: I0 | angle: A3 | round: 03 | priority: 1 | cost: 1
- Location: object/prompts/verifier.md:44 (also object/ledger.py:68, object/ledger.py:1421)
- Text: Mechanism: verifier.md:44 defines `assessed` as 'scored against the criterion the item gives', with no threshold and no negative counterpart, and ledger.py:68 counts `assessed` as verified whatever the score. RULED OUT accepts only `refuted` (ledger.py:1421), so an option that scores badly against its own criterion has no place but KEY FINDINGS or VERDICT, where it reads as a verified finding. Prediction: a verifier batch giving an option `assessed` with the note 'scores poorly, not worth doing' is accepted by `verified`, and reconcile accepts that id in KEY FINDINGS and rejects it in RULED OUT. Fix: split into `assessed-positive` (verified) and `assessed-negative` (allowed in RULED OUT), or require the score to meet the item's decision rule.
- Status: not verified

## K03.3 No evidence format for absences: absent-confirmed escapes mechanical re-check
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 2
- Location: object/prompts/verifier.md:48 (also object/prompts/verifier.md:41, object/ledger.py:1368-1372, object/ledger.py:998, object/SKILL.md:18)
- Text: Mechanism: verifier.md:48 allows only `file:line "quote"`, `query → row` or `URL "quote"` as evidence, and an absence has no line to quote. `verified` only checks that evidence is non-empty (ledger.py:998). The verifier either writes its search command, which EVIDENCE_RE does not match, so finalize skips it as not rechecked (ledger.py:1368-1372) while the item stays verified, or it quotes a nearby line, which passes the re-check while proving nothing about the absence. Either way a verified absence escapes the mechanical re-check promised by SKILL.md:18. Prediction: an `absent-confirmed` result with evidence 'grep -n timeout object/ledger.py → no match' is accepted by `verified`, listed under `evidence_not_rechecked` by `finalize`, and still counted as verified. Fix: define `search: <command> → 0 matches (verification/<file>.txt)` for absences and have `finalize` re-run the saved read-only search on the snapshot.
- Status: not verified

## K03.4 Verifier JSON template lacks the official flag regulated runs require
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 1
- Location: object/prompts/verifier.md:57-63 (also object/ledger.py:1000-1002)
- Text: Mechanism: in a regulated run, ledger.py:1000-1002 refuses any verified status unless the result has `"official": true`, but the verifier's JSON template (verifier.md:57-63) has no `official` key and the text never asks for one. A verifier that follows its file exactly is refused every time. The retry with the error message then makes it add the flag itself, so `official` becomes a self-declared boolean that nothing checks; after a second refusal the batch goes `not-verified-tool`. Prediction: in a run initialised with `--regulated`, a verifier output in exactly the template's shape with status `confirmed` makes `ledger.py verified` exit with 'needs "official": true'. Fix: add `"official": true|false` to the template, defined as 'the evidence URL is on the official list above', and have the ledger check the evidence domain.
- Status: not verified

## K03.5 Writer template puts unverified ids in ledger's verified-only sections
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 1
- Location: object/prompts/writer.md:25 (also object/prompts/writer.md:74, object/prompts/writer.md:21-22, object/ledger.py:79, object/ledger.py:1419)
- Text: Mechanism: writer.md:21 makes every line cite its id. Case (b) of VERDICT (writer.md:25) names the 'Strongest lead: X (status; missing: Y)', which is unverified by definition, and the COMPLETE template lets WHAT WAS ADDED list 'unverified' additions (writer.md:74). ledger.py:79 makes VERDICT and WHAT WAS ADDED verified-only (checked at ledger.py:1419), and writer.md:22 itself says VERDICT names only verified items. A writer obeying case (b) or the COMPLETE template fails `finalize` whenever nothing is verified, and in every COMPLETE run with an unverified addition. Prediction: a run with zero verified items, written per case (b) with the lead's id in VERDICT, gets the finalize problem '<id> is in VERDICT but its status is ...'. Fix: in case (b), name the lead in VERDICT without the id and cite it in TO SETTLE; list unverified COMPLETE additions under REMAINING BLIND SPOTS, not WHAT WAS ADDED; or drop WHAT WAS ADDED from the verified-only set and keep its 'unverified' tag.
- Status: not verified

## K03.6 Id-once rule pushes VERDICT into id-less prose reconcile never checks
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 2
- Location: object/prompts/writer.md:21 (also object/prompts/writer.md:24, object/prompts/writer.md:38, object/ledger.py:1404-1420)
- Text: Mechanism: VERDICT names the 1 to 3 most important verified findings (writer.md:24) and KEY FINDINGS lists the verified items highest priority first (writer.md:38), so the same top ids belong in both; but writer.md:21 allows an id at most once in the body, and reconcile flags a repeat (ledger.py:1414-1416). The writer drops the ids from VERDICT. Reconcile enforces the verified-only rule only through ids (ledger.py:1404-1420), so whatever VERDICT says in prose, an unverified item included, passes. Prediction: a report citing the top id in both VERDICT and KEY FINDINGS gets '<id> appears 2 times in the body'; the same report with VERDICT rewritten as id-less prose naming an unverified item returns ok. Fix: require ids in VERDICT and exempt the VERDICT/KEY FINDINGS pair from the uniqueness rule, or check VERDICT text against the labels of unverified items.
- Status: not verified

## K03.7 COMPLETE report must copy whole idea within 450-word body cap
- Investigation: I0 | angle: A3 | round: 03 | priority: 3 | cost: 2
- Location: object/prompts/writer.md:71 (also object/prompts/writer.md:21, object/ledger.py:1398, object/SKILL.md:184)
- Text: Mechanism: the COMPLETE template's IDEA (FINAL VERSION) holds 'the user's idea unchanged, with the additions marked' (writer.md:71), inside a body capped at 450 words (writer.md:21) and checked at 500 (ledger.py:1398). A plan longer than a few hundred words cannot fit: the writer either cuts the user's content, which breaks SKILL.md:184 (never rewritten or removed), or exceeds the cap and fails `finalize` on every attempt. Prediction: a COMPLETE run on a 600-word plan, written per the template, gets 'body has N words (max 500)' from finalize with N > 600. Fix: write the final idea to a separate file (`idea-final.md`) or after the ANNEX, and keep only its path plus the marked additions in the body.
- Status: confirmed — verification/V2-K03.7.txt:13 "body has 681 words (max 500)" ; object/prompts/writer.md:71 "the user's idea unchanged, with the additions marked"

## K03.8 Judge cannot split off a known part; SPLIT re-adds duplicates
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 2
- Location: object/prompts/judge.md:29-30 (also object/ledger.py:730-738, object/ledger.py:903-906)
- Text: Mechanism: when a candidate joins one known mechanism and one new one, judge.md:29-30 offer only SPLIT, where every part is a new kept item in KEEP shape with no DUP check per part (ledger.py:730-738), or DUP of the whole, which loses the new mechanism. SPLIT needs 2 or more parts (ledger.py:905), and the prompt never says to KEEP the new part alone and file the known one as a detail. The likely result is a duplicate of the known item under a new id. Prediction: given a candidate 'missing timeout (same as a kept item) and wrong counter (new)', a judge following judge.md returns SPLIT with both parts, and `record` creates a new item restating the kept one. Fix: allow `into` entries with `"verdict": "DUP", "of": ...`, or tell the judge to KEEP only the new part and add the known part as a `detail` of the kept id.
- Status: not verified

## K03.9 Angle-gap prompt only asks to skim, yet its zero proves saturation
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 2
- Location: object/prompts/angle-gap.md:11 (also object/prompts/angle-gap.md:26, object/prompts/generator.md:10, object/SKILL.md:16)
- Text: Mechanism: the angle-gap round's ZERO ITEMS is the step that certifies 'no uncovered region' before the saturation stop (SKILL.md:16, angle-gap.md:26), but angle-gap.md:11 asks only to 'skim' the object, unlike generator.md:10 ('Read it completely'). A shallow pass returns zero more easily. Today the ledger ignores the angle-gap's Read line (K02.2), so the skim counts as proof; once that is fixed, an honest skim's partial Read line would count as unread and block saturation on every run. Prediction: angle-gap generators following the prompt write a Read line well below the total (or claim a full read after skimming). Fix: angle-gap.md: read the object completely, or every part, and give an honest Read line.
- Status: not verified

## K04.1 Budget, failed or interrupted stops need no cut-short notice in VERDICT
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: object/ledger.py:1443-1444 (also object/prompts/writer.md:26, object/SKILL.md:210)
- Text: Mechanism: reconcile requires VERDICT to flag an incomplete run only when sources were not read or the stop starts with 'incomplete' (ledger.py:1443-1444), and writer.md:26 case (c) uses the same narrow test. Stops 'budget', 'failed (PHASE 1)' and 'interrupted (PHASE n)' are runs cut short too, yet only their first word must appear somewhere in COVERAGE (ledger.py:1432-1434). A VERDICT that presents a budget-cut run as finished passes, contrary to SKILL.md:210 ('says first if the run was cut short'). Prediction: with stop 'budget' (or 'interrupted (PHASE 1)'), no sources not read, VERDICT 'All good.' and COVERAGE '... 9 rounds, budget ...', reconcile returns no problem. Fix: treat every stop other than 'saturation' as cut short, both in reconcile and in writer.md case (c).
- Status: not verified

## K04.2 Re-check fails open: unparseable file locators skipped, item stays verified
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: object/ledger.py:1368-1372 (also object/ledger.py:82, object/prompts/verifier.md:48)
- Text: Mechanism: recheck_evidence treats any evidence that EVIDENCE_RE (ledger.py:82, single 'path:N "quote"') does not match as URL or query evidence and skips it without downgrading (ledger.py:1368-1372). A file locator with a line range ('object/ledger.py:1443-1446 "..."'), a 'file line N' form or any other slip from verifier.md:48 is therefore never re-opened, and the item keeps its verified status, contrary to the promise that evidence is re-opened mechanically before delivery. (The absence/search-command case is K03.3; this is the fail-open default for present-evidence locators.) Prediction: a confirmed item with evidence 'object/ledger.py:1443-1446 "made up quote"' is neither downgraded nor refused by finalize; it only appears in evidence_not_rechecked (EVIDENCE_RE.findall returns [] for that string). Fix: skip only evidence that starts with a URL or a query arrow; count any other unmatched locator as a failed re-check, and accept 'path:N-M'.
- Status: not verified

## K04.3 evidence_not_rechecked list never reaches status.json or the report
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: object/ledger.py:1485 (absent: should be in summary() object/ledger.py:1257-1287 and the COVERAGE line object/prompts/writer.md:47)
- Text: Mechanism: finalize returns evidence_not_rechecked only on stdout (ledger.py:1485). It is not in summary()/status.json (ledger.py:1257-1287), not in the annex, not checked by reconcile, and the COVERAGE template (writer.md:47) has no slot for it; the writer runs before finalize and the body is pasted verbatim (SKILL.md:224). The user reads 'verified X of Y' without knowing how many of the X were never re-opened. Prediction: on a run where a confirmed item has URL or query evidence, finalize lists its id under evidence_not_rechecked while neither report.md nor status.json flags it. Fix: write the list into status.json and the annex, and add 'N verified on web or query evidence, not re-checked' to COVERAGE, checked by reconcile.
- Status: not verified

## K04.4 Empty or one-word quotes pass the mechanical evidence re-check
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: object/ledger.py:1382 (also object/ledger.py:1390-1392, object/prompts/verifier.md:48)
- Text: Mechanism: the re-check only tests that the normalised quote is a substring of a 7-line window (ledger.py:1382). _norm deletes '…' and '...' (ledger.py:1391), so a quote '"…"' becomes the empty string, which is in every window; a one-word quote ('return', 'None') passes almost anywhere. verifier.md:48 sets a 25-word maximum but no minimum. A careless or false confirmation thus survives finalize if its quote is short. Prediction: a confirmed item with evidence 'object/ledger.py:10 "…"' (or '"return"' near any return) is not downgraded by finalize; _norm('…') returns ''. Fix: require a normalised quote of at least about 4 words or 20 characters, otherwise count the re-check as failed.
- Status: not verified

## K04.5 VERDICT incomplete check passes on any finding that says blocked
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: object/ledger.py:1443-1444 (word list at object/ledger.py:88-90)
- Text: Mechanism: the check that VERDICT says the run is incomplete is a keyword search anywhere in the section (NOT_READ_WORDS: incomplet, partial, blocked, unread..., ledger.py:88-90, 1443-1444). It checks neither position ('say so first') nor that the word describes the run, so a finding label in VERDICT containing one of the words satisfies it; likely in runs about access, permissions or this skill. (K01.11 is the reverse failure: honest non-English reports rejected.) Prediction: a report with 1 source not read whose VERDICT is only '[K01.1] blocked rounds never close an angle' passes reconcile. Fix: require VERDICT's first sentence to start with a fixed marker the ledger supplies (e.g. 'Incomplete:' or a language-neutral token) and check that position.
- Status: not verified

## K04.6 COVERAGE count checks accept the right number anywhere in line
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: object/ledger.py:1435-1438 (also object/ledger.py:1429-1431)
- Text: Mechanism: reconcile checks the verified count (ledger.py:1435-1438) and the round count (ledger.py:1429-1431) with a bare \b<n>\b search over all of COVERAGE. Any other number equal to it ('2 closed', 'of 9') satisfies the check, so an overstated 'verified 6 of 9' passes when only 2 are verified. Prediction: with 2 of 9 verified, COVERAGE '... angles: 2 closed | verified 6 of 9' passes reconcile. Fix: match the exact phrases 'verified <n> of <m>' and '<n> rounds', and refuse any other 'verified X of Y' in the body.
- Status: not verified

## K04.7 Blind coverage estimate counts same-batch DUPs as already known
- Investigation: I0 | angle: A4 | round: 04 | priority: 1 | cost: 1
- Location: object/ledger.py:818-822 (also object/prompts/judge.md:30)
- Text: Mechanism: the coverage estimate counts every DUP-code verdict of the blind batch as 'already known' (ledger.py:818-822), but judge.md:30 lets `of` be a candidate kept in the same batch. Two blind candidates with the same new idea then count as one new and one known, inflating the estimate for ground the run never covered. Prediction: a blind batch with C.1 KEEP and C.2 DUP of C.1 (no earlier item involved) yields coverage_estimate '1/2 blind items already known' where the true value is 0 of 1. Fix: count as known only DUPs whose `of` is an item that existed before the batch, and drop same-batch DUPs from both terms.
- Status: not verified

## K04.8 Finalize never checks COVERAGE for open angles, unexamined parts, estimate
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 1
- Location: absent: should be in reconcile, object/ledger.py:1395-1449 (data in object/ledger.py:1270-1275; template object/prompts/writer.md:47)
- Text: Mechanism: writer.md:47 and SKILL.md:211 require COVERAGE to state angles closed/open/blocked, parts not examined and the coverage estimate or 'not measured', and status.json holds all three (ledger.py:1270-1275), but reconcile (ledger.py:1395-1449) checks none of them. A budget-stopped run with open angles and unseen parts can omit them from COVERAGE and still get ok, hiding what was not done. Prediction: a state with non-empty parts_not_examined and two open angles, and a COVERAGE that names neither, passes reconcile. Fix: when parts_not_examined or open/blocked angles exist, require their ids in COVERAGE, and require the coverage-estimate text or 'not measured'.
- Status: not verified

## K05.1 Wave siblings' DUPs make an angle dry; it closes unexplored
- Investigation: I0 | angle: A5 | round: 05 | priority: 1 | cost: 2
- Location: object/ledger.py:803-804 (also object/ledger.py:584-604, object/ledger.py:369-370, object/SKILL.md:119)
- Text: Mechanism: in a `wave`, all first-pass generators run in parallel on the same initial exclusions.md (ledger.py:584-604, SKILL.md:119), but each batch is judged after the earlier wave rounds were recorded. A later wave round whose candidates overlap items kept by its siblings is all DUP; `_classify` calls an all-DUP batch `dry` (ledger.py:369-370) and `record` closes the angle (ledger.py:803-804) after one round. 'Dry' then means 'a parallel sibling got there first', not 'a generator that saw everything found nothing new'. Prediction: in a wave on overlapping angles, an angle closes with rounds = 1, its only round made of DUPs whose targets were kept earlier in the same wave; a sequential rerun of that angle with the updated exclusion list keeps at least one item. Fix: in `record`, classify a wave round whose DUPs all point to items kept after the wave started as `stale`, not dry, and keep the angle open for a sequential round.
- Status: not verified

## K05.2 Verification reserve for sub-causes is zero at the first verify
- Investigation: I0 | angle: A5 | round: 05 | priority: 3 | cost: 2
- Location: object/ledger.py:627-630 (also object/ledger.py:657, object/ledger.py:622-623, object/ledger.py:571-573, object/SKILL.md:150)
- Text: Mechanism: verify_queue holds back a third of the verifications only while not every investigation is stopped or `_deepen_candidates` is non-empty (ledger.py:626-630). Phase 2 starts only once every investigation is stopped, and a deepen candidate needs status `confirmed` (ledger.py:657), which no item has before the first verification, so the reserve is 0 at the first `verify`, which hands out the whole budget (ledger.py:571-573, 639-646). After `deepen`, sub-investigation items find `left <= 0` (ledger.py:622-623) and are never verified, contrary to SKILL.md:150. Prediction: on a scratch copy, EXPLAIN quick, 12 kept unverified depth-0 items, all investigations stopped: `verify_queue` returns 10 items for a budget of 10; in a real EXPLAIN run with deepen, every item of I1 and deeper ends 'not verified'. Fix: in EXPLAIN with max_depth > 0, keep the reserve until deepening has been decided (no sub-investigation yet and depth-0 items still unverified), whatever the current statuses.
- Status: confirmed — verification/V2-K05.2.txt:12 "next (first verify): verify items 10 remaining 10 max_verifications 10 reserve expected 3" ; verification/V2-K05.2.txt:21 "sub item K08.1 I1 verification None"

## K05.3 Sub-investigation question never reaches generators or blind draw
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 2
- Location: object/ledger.py:1041-1044 (also object/ledger.py:445-446, object/ledger.py:1170-1172, object/ledger.py:336-337, object/prompts/generator.md:9, object/prompts/generator.md:62)
- Text: Mechanism: `deepen` stores the sub-question 'Why: <label>' only in state.json (ledger.py:1041-1044); framing.md is written once at init (ledger.py:445-446) and keeps the root question, which generators are told to answer (generator.md:9), and `next` passes no question. The only trace of the parent cause is a 'Parent causes' header in exclusions.md (ledger.py:1170-1172), which a blind draw is forbidden to read (generator.md:62). Sub-rounds therefore work from the root question, and a blind draw inside a sub-investigation measures root coverage, so its estimate and saturation certify the sub-investigation on the wrong question. Prediction: in an EXPLAIN standard run with deepen, I1+ rounds have a far higher DUP share than root rounds, with DUP targets in I0, and I1 blind candidate files never mention the parent cause. Fix: `next` returns the current investigation's question, and `deepen` writes a framing section per investigation that every generator, blind included, reads.
- Status: not verified

## K05.4 Full Read line marks scheduled part seen whichever part was read
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 2
- Location: object/ledger.py:792 (also object/prompts/generator.md:5, object/prompts/generator.md:10, object/ledger.py:537-538, object/SKILL.md:118)
- Text: Mechanism: SKILL.md:118 passes PART to the generator, but generator.md:5 lists no PART parameter and generator.md:10 sends it to 'the part named for your angle in framing.md', while framing.md only lists all parts globally (ledger.py:537-538). The generator reads every part (and gets cut) or one of its choosing; `record` then adds the scheduled part to `parts_seen` whenever the Read numbers are equal (ledger.py:792), without checking which files the Read line names. Prediction: in a run with `--part`, a candidates file whose Read line covers P1 fully while the round was scheduled on P2 still puts P2 in `parts_seen`, and status.json `parts_not_examined` omits a part no generator read. Fix: add PART to the generator's parameters, require the part name in the Read line, and have `record` check it before marking the part seen.
- Status: not verified

## K05.5 Dry round on last unseen part closes angle despite overflow elsewhere
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 2
- Location: object/ledger.py:803-804 (also object/ledger.py:304-311, object/ledger.py:789, object/ledger.py:345-347)
- Text: Mechanism: with parts, a round on P1 that hits the 10-item cap sets `overflow`, so the scheduler returns to that angle first (ledger.py:345-347), but `_part_for` sends it to the unseen P2 (ledger.py:308-310). A dry P2 round resets overflow (ledger.py:789), makes `all_parts_seen` true and closes the angle (ledger.py:803-804). P1, where the cap showed more remains, is never revisited. Prediction: on a scratch copy (standard, parts P1 and P2), A1's round on P1 keeps 10 (overflow true); the next A1 round is scheduled on P2; a full-read ZERO ITEMS round on P2 sets A1 to `closed`. Fix: close an angle only when its last round on each part was dry (keep a last yield per part), not after one dry round once all parts were seen.
- Status: not verified

## K05.6 Quick budget cannot saturate five or more angles; COMPLETE has nine
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 1
- Location: object/SKILL.md:55 (also object/SKILL.md:75, object/SKILL.md:181, object/ledger.py:46, object/ledger.py:286-287)
- Text: Mechanism: saturation needs, per productive angle, a productive round then a dry one, plus an angle-gap round: about 2N+1 rounds. Quick diverges for 9 rounds (12 x 80 %, ledger.py:46, 286-287), so with N >= 5 productive angles it always stops on `budget`. SKILL.md:55 picks quick on any brevity request whatever the angle count, and the mandated angles push N up: the interactions angle (SKILL.md:75) plus COMPLETE's 8 starting angles (SKILL.md:181) give 9 angles, which use all 9 rounds in the first pass. Prediction: any quick COMPLETE run stops on `budget` after exactly 9 first-pass rounds, with no angle-gap round and no second round on any angle; quick EXPLORE runs with 5 or more productive first rounds never reach `saturation`. Fix: at `init`, refuse or warn when round_limit < 2 x angles + 1; in quick, cap angles at 4 or scale rounds to the angle count.
- Details: r07: another location: object/ledger.py:1031-1035 with object/ledger.py:55: a sub-investigation can get as few as MIN_SUB_ROUNDS=2 rounds, yet it inherits all the root angles (4 to 8) and must try each and then run an angle-gap round, so it can never saturate. ; r09: sharper prediction: init requires at least 3 angles (object/ledger.py:385) and sub-investigations inherit them all (object/ledger.py:1034-1035), so with 4+ root angles and rounds_each 2 or 3, every sub-investigation ends stop 'budget' with at least one angle at 0 rounds
- Status: not verified

## K05.7 Regulated runs can never mark options or idea gaps assessed
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 1
- Location: object/ledger.py:1000-1002 (also object/prompts/verifier.md:30-34, object/prompts/verifier.md:44, object/SKILL.md:185, object/ledger.py:79)
- Text: Mechanism: in a regulated run, `verified` refuses every VERIFIED status, `assessed` included, without `"official": true` (ledger.py:1000-1002), and the verifier caps any item without an official source at `consistent` (verifier.md:30-34). An option or idea gap is `assessed` against its own criterion (verifier.md:44), not against an official text, so it can never be verified. In a regulated COMPLETE run, WHAT WAS ADDED (verified-only, ledger.py:79) can only hold fact-based gaps, and VERDICT falls to 'nothing confirmed' for non-factual additions. Prediction: on a `--regulated` run, a result with status `assessed` and no `official` key is refused ('regulated topic, assessed needs "official": true'); in regulated COMPLETE runs the verified count of non-factual gaps stays 0. Fix: require `official` only for `confirmed` and `absent-confirmed`, and for items flagged as resting on a fact; let `assessed` pass.
- Status: not verified

## K05.8 Missing actionable flag silently disables EXPLAIN recursion and not-deepened list
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 1
- Location: object/ledger.py:657 (also object/ledger.py:915-930, object/ledger.py:940, object/ledger.py:1013, object/ledger.py:1299, object/prompts/judge.md:27, object/prompts/verifier.md:61)
- Text: Mechanism: judge.md:27 asks for `actionable` in EXPLAIN, but `_check_kept_shape` never requires it (ledger.py:915-930), `_make_item` stores None (ledger.py:940), and the verifier template ships `"actionable": null`, which `verified` ignores (ledger.py:1013). Recursion needs `actionable is False` (ledger.py:657), and `_not_deepened` also skips anything that is not False (ledger.py:1299). One omitted field turns off both deepening and the 'not deepened' list, so the report cannot say a root cause was left undug. Prediction: an EXPLAIN run whose KEEP verdicts lack `actionable` never gets a `deepen` action, and status.json shows `not_deepened: []` although confirmed causes exist. Fix: in EXPLAIN, refuse a KEEP without a boolean `actionable`, and list items with actionable unknown as 'not deepened (actionable unknown)'.
- Status: not verified

## K05.9 Sources-not-read list is append-only; transient blocks stay permanent
- Investigation: I0 | angle: A5 | round: 05 | priority: 2 | cost: 2
- Location: object/ledger.py:272-283 (also object/ledger.py:1441-1449, object/SKILL.md:141; absent: should be in object/ledger.py:1494-1601 as an unblock command)
- Text: Mechanism: `_note_source` only appends (ledger.py:272-283) and no subcommand removes or closes an entry (ledger.py:1494-1601). A one-off `Blocked:` line (a 429 in one round) or a source restored before `extend` stays listed, and reconcile then requires VERDICT to announce the run incomplete and COVERAGE to count the source (ledger.py:1441-1449), even when later rounds read it in full or the resumed run read the restored copy. The report then understates coverage and a resumed run can never be reported complete. Prediction: a run where one round wrote `Blocked: X` and every later round read X in full still fails `finalize` unless VERDICT says incomplete; after `extend` with X restored, the count of sources not read does not drop. Fix: mark a source 'read later (round N)' when a later full Read covers it, or add `ledger.py unblocked RUN_DIR source`, and count only open entries.
- Status: not verified

## K05.10 Default extend reopens blocked angles without restoring their source first
- Investigation: I0 | angle: A5 | round: 05 | priority: 1 | cost: 2
- Location: object/ledger.py:1090-1096 (also object/SKILL.md:175, object/SKILL.md:68-69, object/ledger.py:329-331)
- Text: Mechanism: `extend` without `--angle` reopens every `blocked` angle and resets the unread counters (ledger.py:1090-1096), but the Resuming rule (SKILL.md:175) gives no step to restore the source first, unlike framing, which retries an official equivalent or copies into evidence/ (SKILL.md:68-69). The reopened angles are often the only open ones, so the resume spends its rounds on the same unreadable source: two unread rounds re-block each angle and three in a row stop phase 1 again as 'incomplete (sources blocked)' (ledger.py:329-331), with nothing new. Prediction: on a run stopped 'incomplete (sources blocked)', `extend` then `next` schedules only the formerly blocked angles; with the source still unreadable, phase 1 re-stops within 3 rounds with 0 kept. Fix: in Resuming, require a recorded attempt to restore each blocked source (official equivalent, evidence/ copy) before `extend` reopens its angles; otherwise leave them blocked.
- Details: r09: another location: object/ledger.py:824-829 — a blind draw's kept item reopens its angle even when that angle is blocked and its source is still unread.
- Status: not verified

## K06.1 Background wave forces a turn end that SKILL.md forbids
- Investigation: I0 | angle: A1 | round: 06 | priority: 3 | cost: 2
- Location: object/SKILL.md:110 (also object/SKILL.md:119, object/SKILL.md:122, object/SKILL.md:165)
- Text: Mechanism: SKILL.md:110 sends generator waves and verifier batches to the background, but SKILL.md:165 forbids ending the turn before finalize returns ok, and nothing says how to wait for a background role. The orchestrator must end its turn (headless `claude -p` may exit with the wave in flight; interactive users get a turn end with no report) or improvise polling, which differs between runs. Prediction: a headless run that launches the first `wave` in the background stops after the launch with state.json at total_rounds 0, r01-r04 candidates missing or partial and no report.md; the same run with several foreground role calls in one message continues. Fix: define parallel as several foreground role calls in one message and forbid run_in_background for role calls (or give an explicit wait step).
- Status: consistent — object/SKILL.md:110 "Run in the background only for parallel verifier batches or a generator wave (section 4)." ; object/SKILL.md:165 "Do not end your turn before"

## K06.2 Mid-wave next re-dispatches generators for rounds already generated
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 2
- Location: object/ledger.py:584-604 (also object/ledger.py:849-851, object/ledger.py:557-558, object/SKILL.md:114, object/SKILL.md:119)
- Text: Mechanism: the ledger stores no wave in flight. After the first wave round is recorded, `record`'s own `next` (ledger.py:849-851) and any later `next` or `next --wave` return action `round` (or a fresh wave) on the next untried angle, and SKILL.md:114/118 tell the orchestrator to run a generator for a `round`. The generators of rounds 02-04 that already ran are dispatched again and overwrite their candidate files, unless the orchestrator remembers the wave (it may not after compaction). Prediction: on a scratch copy with 5 angles, `next --wave 4` gives rounds 01-04; after `record` r01, the returned next is `round` 02 on A2 and `next --wave 4` gives [02 A2, 03 A3, 04 A4, 05 A5]. Fix: store the issued wave in state.json and make `next`/`record` return `judge and record rNN` for its remaining rounds until each is recorded or failed.
- Details: r08: another location: object/ledger.py:569-573 — `verify` has no in-flight marker either: after compaction, `next` re-issues the batches already dispatched to background verifiers.
- Status: not verified

## K06.3 verified accepts a replayed batch, double-charging the verification budget
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 2
- Location: object/ledger.py:990-1015 (also object/ledger.py:571-572, object/SKILL.md:122, object/SKILL.md:172)
- Text: Mechanism: cmd_verified records no batch ids and does not check that an item is still pending; every replay adds len(results) to verifications_used and overwrites the item's status with the old result (including a newer re-verification). Batch names are chosen by the orchestrator, so after compaction or a resume it cannot tell which verification/*.json files were already recorded. Prediction: recording the same batch file three times returns remaining 9, 8, 7 with no refusal; in a quick run, replaying one 5-item batch leaves later items unverified for lack of budget. Fix: refuse a batch id already recorded, and ignore results for items not pending unless needs_reverify.
- Details: r08: another location: object/ledger.py:571-573 returns verify batches as bare id lists, so batch names are invented by the orchestrator; reusing a name across verify phases (after compaction, extend or EXPLAIN deepen) overwrites verification/<batch>.json and <batch>-work/ before `verified` runs, so the writer (object/prompts/writer.md:12) loses the earlier batch's refutation_attempt and weight/missing, which items.md does not render, and the item's stored batch (object/ledger.py:1011) points to a file about other items; fix also: the ledger issues the batch names.
- Status: not verified

## K06.4 known never dedupes labels; repeated user item becomes two
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 1
- Location: object/ledger.py:1114-1119 (also object/SKILL.md:169, object/ledger.py:631-634)
- Text: Mechanism: cmd_known always allocates a new U or X id without comparing labels. A user who repeats a known item mid-run, or an orchestrator that replays the command after compaction, creates two user items with the same label; both enter the verify queue (one verification each) and both appear in the annex, a duplicate the run's goal forbids. Prediction: `known "same label"` twice gives U1 and U2, and the next verify action lists both. Fix: when a user item with the same normalised label exists, return its id without adding.
- Status: not verified

## K06.5 Item sent via known in phase 3 is never verified
- Investigation: I0 | angle: A1 | round: 06 | priority: 1 | cost: 2
- Location: object/ledger.py:1110-1123 (also object/ledger.py:568-580, object/SKILL.md:169)
- Text: Mechanism: cmd_known appends the item but leaves the phase unchanged; in phase 3 _next returns `report` without consulting verify_queue, so a user item sent while the writer runs is reported not verified although budget remains, and nothing marks it as late. Prediction: in phase 3, `known "late item"` gives U3, `next` gives report, U3 has no verification and the phase stays 3. Fix: in known, if phase is 3 and verifications remain, set phase back to 2; otherwise note 'added after verification' on the item.
- Status: not verified

## K06.6 After stop, verify queue stays costliest-first with full budget
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 2
- Location: object/SKILL.md:166 (also object/ledger.py:636-637, object/ledger.py:1059-1068)
- Text: Mechanism: SKILL.md:166 says to 'verify what is cheap' after a user interrupt, but `stop` sets nothing that verify_queue reads: the queue sorts by priority before cost (ledger.py:636-637) and offers the whole remaining budget. A model following the ledger runs a full verification phase, expensive checks first, after the user asked to stop, or improvises a cheap-only filter that differs between runs. (Distinct from K02.8, which covers stop not being recorded in phase 2 and deepen continuing.) Prediction: from phase 1, one kept item priority 3 cost 3 and one priority 1 cost 1; `stop` then next gives verify with the cost-3 item first and both items queued. Fix: `stop` records an interrupted flag; verify_queue then keeps only cost-1 items, and `stop --now` goes straight to report.
- Status: not verified

## K06.7 No permission precondition for headless runs; role writes denied
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 2
- Location: absent: should be in object/SKILL.md:59-61 and object/SKILL.md:105-110
- Text: Mechanism: every role writes a file and most run Bash (SKILL.md:107), and SKILL.md:61 supports headless runs (`claude -p`, scheduled tasks, agent calls) where nobody can approve a permission prompt. Neither SKILL.md, the prompts nor ledger.py state which tools must be pre-approved, so in a default permission mode the ledger or the roles' writes are denied: role outputs are missing, records are refused, failures accumulate, or the orchestrator silently falls back to the manual ledger. Prediction: a `claude -p` run without a permissive mode or allowed-tools list fails at init or at the first role write and delivers no reconciled report; the same run with Read, Write and Bash pre-approved proceeds. Fix: state the headless precondition (Read, Write, Bash for `python3 <skill>/scripts/ledger.py`) and test one write into RUN_DIR before init.
- Status: not verified

## K06.8 Generator, judge, angle-gap prompts lack a no-execution rule
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 1
- Location: absent: should be in object/prompts/generator.md:15-17 and object/prompts/judge.md:13-15 (also object/prompts/angle-gap.md:15, object/prompts/verifier.md:23-28, object/SKILL.md:202)
- Text: Mechanism: only verifier.md:23-28 and SKILL.md:202 forbid side effects and running the object's untrusted code. generator.md, judge.md and angle-gap.md send the role into object/ (judge.md:13 asks it to open cited lines) but say nothing about execution, so a role that wants to test a claim runs the object in place, with the session's network and credentials, and mutates the snapshot. Observed in this run: object/__pycache__/ledger.cpython-313.pyc was written at 14:04:18 UTC, during round 05's generation (r04 verdicts 14:00, r05 candidates 14:05), before any verifier existed; __pycache__ is excluded from the snapshot at init (ledger.py:91-92). Prediction: on an audit of an untrusted repository, phase-1 role transcripts show the object's scripts executed and new files under object/ after init. Fix: copy the verifier's safety paragraph into the generator, judge and angle-gap prompts: read only, never execute the object in place.
- Status: not verified

## K06.9 Snapshot hashes stored at init are never re-checked
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 2
- Location: object/ledger.py:433 (also object/ledger.py:494-495; absent: should be in cmd_record object/ledger.py:666-687 and cmd_finalize object/ledger.py:1453-1486)
- Text: Mechanism: init hashes every snapshot file into state.json, but no command compares them again (snapshot is used only at ledger.py:392-402, 433, 452, 533-536). When a role writes under object/ (a bytecode cache, an edit, a patched copy), later rounds read a different object than earlier ones: 'every file under object/' gains files, Read totals diverge between rounds, an unreadable binary invites a Blocked line that turns a dry round into an unread one, and finalize's evidence re-check reads the mutated files, so a quote edited into object/ passes. Prediction: edit or add a file under object/ after init, then run record and finalize: no warning, no refusal. Fix: make object/ read-only at init, set PYTHONDONTWRITEBYTECODE for roles, and re-hash in record and finalize, refusing or flagging on mismatch.
- Details: r07: another location: object/prompts/generator.md:10 tells each generator to read 'every file under object/', not the snapshot list in framing.md, so a role-written binary (this run's object/__pycache__/ledger.cpython-313.pyc, mtime 14:04:18, absent from the framing snapshot list) has no lines and makes an honest Read line partial, turning every later non-productive round into 'unread' (ledger.py:780-781); fix also: point generators at the framing.md snapshot file list. ; r08: observed again in r08: the generator put object/__pycache__/ledger.cpython-313.pyc on a Blocked line, so read_access returns partial for a full 2220/2220 read (object/ledger.py:267-268) and the cache file enters the sources-not-read list (object/ledger.py:711-713), which forces the report's VERDICT to open 'Incomplete' over a role-made cache file (object/prompts/writer.md:26). ; r09: another location: object/ledger.py:389-402 — cmd_init leaves the snapshot writable; this run's object/__pycache__/ledger.cpython-313.pyc was created 14:04:18, 21 min after init.
- Status: not verified

## K06.10 Harness-injected chat reaches subagents; fresh view and reproducibility break
- Investigation: I0 | angle: A1 | round: 06 | priority: 2 | cost: 2
- Location: object/SKILL.md:70 (also object/SKILL.md:15, object/SKILL.md:107; absent: should be in object/prompts/generator.md:15-17)
- Text: Mechanism: SKILL.md:70 assumes 'subagents cannot see the conversation', and the fresh-view rule (SKILL.md:15, 107) relies on it, but some harnesses inject the user's latest message to the orchestrator into every spawned subagent. The role files only override style instructions in context (generator.md:3) and treat files read as data (generator.md:17); nothing tells a role to ignore injected conversation text. Generators then anchor on the user's latest concern across angles and in the blind draw, and the same input yields different rounds depending on the harness and on what the user last typed. Prediction: the same generator call with and without the injected chat message: with it, the share of candidates on the message's topic and the DUP rate across sibling angles rise, and the blind draw's coverage estimate shifts. Fix: role files say to ignore any conversation text the harness injects (only the listed files count); the orchestrator copies relevant chat content to evidence/.
- Status: not verified

## K07.1 Blind draw gets no part: parted runs end 'sources blocked'
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 2
- Location: object/ledger.py:357 (also object/ledger.py:780-781, object/ledger.py:809-815, object/ledger.py:359-360, object/prompts/generator.md:62, object/SKILL.md:72)
- Text: Mechanism: parts exist because the object is too large for one generator (SKILL.md:72), but schedule() issues the blind action with no part (ledger.py:357) and generator.md:62 tells the blind generator to ignore the angle, so it must read the whole object. Its honest Read line is partial, so an all-DUP blind batch (the very saturation signal) is classed 'unread' (ledger.py:780-781); two such batches set blind_blocked (ledger.py:809-815) and the stop becomes 'incomplete (sources blocked)' (ledger.py:359-360) with no source listed, although every angle closed on every part. Prediction: scratch copy, standard profile, 3 angles x 2 parts all closed on full reads, empty angle-gap, then two blind rounds with 'Read: 800/1600' and only DUPs: stop 'incomplete (sources blocked)', sources [], estimate 'not measured (the blind draw could not read the sources)'. Fix: give blind draws a rotating part and count a blind round as read when its part was read, or measure coverage per part.
- Details: r09: another location: object/ledger.py:1041-1044 — cmd_deepen creates sub-investigations without parts (parts=None), so every sub-investigation round on a parted object gets the whole object.
- Status: not verified

## K07.2 Run-wide streak counters stop pending sub-investigations before any round
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 2
- Location: object/ledger.py:326-331 (also object/ledger.py:561-565, object/ledger.py:1048-1049)
- Text: Mechanism: failed_in_a_row and unread_in_a_row live in state['counters'] for the whole run and schedule() checks them first for whichever investigation is current (ledger.py:326-331). Neither cmd_deepen (ledger.py:1048-1049) nor _next when it moves the cursor to the next pending investigation (ledger.py:561-565) resets them, and only a recorded round does. Once one sub-investigation hits the threshold, every pending sibling is stopped on its first schedule() call with zero rounds; likewise a root ending with 2 unread rounds stops the first sub-investigation after one unread round. (The angle-gap round not touching unread_in_a_row is already K02.2.) Prediction: scratch copy, EXPLAIN, root saturated, two confirmed non-actionable causes deepened into I1 and I2, then two `fail --role generator` in I1: I1 'failed (PHASE 1)' with 2 rounds, I2 'failed (PHASE 1)' with 0 rounds, next = report. Fix: keep the streak counters per investigation, or reset them when the cursor changes investigation.
- Status: not verified

## K07.3 Reconcile checks only the root stop; sub-investigation incompleteness passes
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 1
- Location: object/ledger.py:1442 (also object/ledger.py:1432, object/ledger.py:580, object/prompts/writer.md:26)
- Text: Mechanism: reconcile's stop-reason check (ledger.py:1432) and its 'VERDICT says incomplete' check (ledger.py:1442) read only investigations[0]['stop'], the phase-3 report action returns only that stop (ledger.py:580), and writer.md:26 case (c) keys on the same stop. status.json lists each investigation's stop, but nothing enforces it: a sub-investigation that ends 'failed (PHASE 1)', 'budget' or 'incomplete (sources blocked)' through partial Read lines (so `sources` stays empty) leaves the root at 'saturation', and finalize accepts a VERDICT and COVERAGE that present the recursion as complete. Prediction: in the C07.2 scenario, reconcile raises no stop or incomplete problem for a report saying only 'saturation', while I1 and I2 are 'failed (PHASE 1)' and I2 never ran. Fix: reconcile against the worst stop across all investigations and require each non-saturated sub-investigation stop in COVERAGE.
- Status: not verified

## K07.4 Finalize downgrade leaves annex.md and verification files saying confirmed
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 2
- Location: object/ledger.py:1463 (also object/ledger.py:1331, object/ledger.py:132, object/prompts/writer.md:12, object/prompts/writer.md:14, object/SKILL.md:222)
- Text: Mechanism: finalize downgrades a status only in state.json (ledger.py:1463); save() regenerates items.md (ledger.py:132) and finalize rewrites status.json, but annex.md is rewritten only by `status` (ledger.py:1331) and verification/<batch>.json keeps the old status. SKILL.md:222 says to re-run the writer without re-running `status`, and the writer reads both stale files (writer.md:12, writer.md:14), so it can put the downgraded item back in VERDICT or KEY FINDINGS; reconcile then fails again, feeding the uncapped loop of K01.10. Prediction: after a finalize that downgrades an item, its id reads 'confirmed' in annex.md and verification/*.json and 'consistent' in items.md and status.json. Fix: finalize rewrites annex.md and records downgrades where the writer reads them; writer.md states that items.md/status.json override verification/*.json.
- Status: not verified

## K07.5 Downgraded items are never re-queued for verification, even after extend
- Investigation: I0 | angle: A5 | round: 07 | priority: 1 | cost: 2
- Location: object/ledger.py:634 (also object/ledger.py:1463-1464, object/ledger.py:1071-1107)
- Text: Mechanism: verify_queue takes only items whose verification is None or that have needs_reverify (ledger.py:634). The finalize downgrade (ledger.py:1463-1464) sets neither, and extend (ledger.py:1071-1107) does not either, so a true item downgraded for a citation slip (repo path instead of snapshot path, a range outside the window) stays 'consistent' for the rest of the run, even when verification budget remains or is added. Prediction: after a downgrade, `extend` then `next` until phase 2 never lists that id in a verify action. Fix: set needs_reverify on a downgrade so the next phase 2 re-checks it.
- Details: r09: another location: object/ledger.py:967-974 — `fail --role verifier` sets not-verified-tool with needs_reverify False, so verify_queue (634) never retries the item, even with budget left or after extend.
- Status: not verified

## K07.6 Merge relabel of verified item stays verified once budget is spent
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 2
- Location: object/ledger.py:746-750 (also object/ledger.py:622-623, object/ledger.py:198-199, object/ledger.py:1419)
- Text: Mechanism: a DUP with merge rewrites a verified item's label and sets needs_reverify (ledger.py:746-750); this happens after phase 2, in EXPLAIN sub-investigations or after extend. If verifications are exhausted, verify_queue returns [] (ledger.py:622-623); _status ignores needs_reverify (ledger.py:198-199) and reconcile accepts the item in VERDICT and KEY FINDINGS (ledger.py:1419), so a reworded claim nobody checked is reported as verified. Prediction: at phase 3, state.json holds an item with needs_reverify true and status 'confirmed', and neither status.json nor the annex marks it. Fix: treat needs_reverify as not verified in _status and reconcile, or refuse merge relabels on verified items when no verification is left.
- Status: not verified

## K07.7 Same-basename --object entries overwrite each other in the snapshot
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 2
- Location: object/ledger.py:396 (also object/ledger.py:397-402)
- Text: Mechanism: init copies each --object to object/<basename> (ledger.py:396); copy2 silently overwrites a same-named file and copytree(dirs_exist_ok=True) merges same-named folders. Generators then read only the surviving copy, write an honest full Read line, and angles close as saturated on an object partly never seen, while the report claims coverage of both inputs. Prediction: `init --object src/a/config.py --object src/b/config.py` leaves one object/config.py (the second file) and the snapshot lists object/config.py twice with two different hashes. Fix: refuse two --object entries with the same target, or keep their relative paths under object/.
- Status: not verified

## K07.8 Earlier run folders not named exclusion-runs get snapshotted as object
- Investigation: I0 | angle: A5 | round: 07 | priority: 1 | cost: 2
- Location: object/ledger.py:91-92 (also object/ledger.py:478-480, object/SKILL.md:80, object/prompts/generator.md:15)
- Text: Mechanism: the snapshot skips only folders named in SNAPSHOT_SKIP (exclusion-runs among them) and the current run_dir (ledger.py:91-92, 478-480); it does not detect run folders by content. When runs live elsewhere (this repository keeps them in runs/, holding exclusion-self-improvement-20261218 with rounds/, log.md, report.md), an audit with the repository as object copies earlier runs into object/. generator.md:15 forbids only RUN_DIR's own rounds/, items.md and log.md, so generators read old verdicts as the object, are anchored, and the procedure depends on which old runs sit in the tree. Prediction: `init --object /home/user/exploration-skill` with RUN_DIR under runs/ leaves object/exploration-skill/runs/exclusion-self-improvement-20261218/rounds/ in the snapshot. Fix: skip any folder that contains a run's state.json, whatever its name.
- Status: not verified

## K07.9 Judge-added angles skip angle-gap vetting and jump the schedule
- Investigation: I0 | angle: A5 | round: 07 | priority: 2 | cost: 2
- Location: object/ledger.py:775-777 (also object/ledger.py:229-231, object/ledger.py:340-342, object/prompts/judge.md:24, object/prompts/judge.md:52)
- Text: Mechanism: in items rounds the judge may add angles through new_angles (judge.md:24), which `record` adds with origin 'judge' (ledger.py:775-777), checked only for an identical name (ledger.py:229-231). The 'covers a region no existing angle covers' test applies only to angle-gap rounds (judge.md:52). schedule() then runs untried angles first (ledger.py:340-342), so each judge-made angle preempts richer open angles, must go dry, and adds a closure that makes another angle-gap round due, draining the divergence budget on narrow or overlapping angles and revisiting covered ground. Prediction: simulation with one new_angles entry per batch shows the highest-yield open angle starved of rounds; in a real run, count rounds spent on origin 'judge' angles and their kept items per round. Fix: queue judge-proposed angles for the next angle-gap judgment instead of adding them directly.
- Status: not verified

## K08.1 Parallel wave judges go undetected; sibling duplicates are both kept
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 2
- Location: object/SKILL.md:119 (also object/ledger.py:603-604, object/ledger.py:886-888; absent: should be in object/prompts/judge.md:54-75)
- Text: Mechanism: the rule that a wave's rounds are judged and recorded one at a time exists only as prose (SKILL.md:119, the `rule` string at ledger.py:603-604). After running the wave's generators in parallel, an orchestrator short on time is likely to run the judges in parallel too; each judge then reads an exclusions.md and items.md without its siblings' items, so a candidate in r03 that repeats one in r02 gets KEEP. `record` cannot notice: it checks DUP targets against items existing at record time (ledger.py:886-888) and the verdicts carry no trace of the exclusion list they were judged against. Prediction: in a wave, write r02 and r03 verdicts before recording r02, with one r03 candidate repeating an r02 candidate; both `record` calls succeed and the ledger holds two kept items with one mechanism, where sequential judging would give a DUP. Fix: the judge copies a ledger-issued exclusions version (kept count or hash) into the verdicts, and `record` refuses when it differs from the current one.
- Status: not verified

## K08.2 Verdicts not bound to candidates content; stale verdicts recorded on regenerated file
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 2
- Location: object/ledger.py:874-885 (also object/ledger.py:703-708, object/ledger.py:963-966, object/ledger.py:686)
- Text: Mechanism: apply_batch checks only round, kind, angle and that the candidate ids match one-to-one (ledger.py:696-708, 874-885); nothing ties rNN-verdicts.json to the rNN-candidates.md it was written for. Stale files are set aside only on `fail` (ledger.py:963-966). When a generator for the due round runs again after the judge has written verdicts (a K06.2 re-dispatch still running in the background, or a re-run after compaction where the orchestrator sees a verdicts file and skips the judge), the new candidates replace the old ones while the old verdicts stay; with equal counts, common under the 10-item cap, `record` applies them. Kept labels and texts then describe candidates that log.md, which logs the new file (ledger.py:686), does not contain. Prediction: write C08.1-C08.3, judge them, overwrite the candidates with three different items under the same ids; `record` succeeds, items.md holds the old texts and log.md the new candidates. Fix: the judge writes the sha256 of the candidates file into the verdicts and `record` refuses on mismatch.
- Status: not verified

## K08.3 Uncapped items.md; truncated judge reads silently admit duplicates
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 2
- Location: object/ledger.py:1196-1212 (also object/prompts/judge.md:10-11, object/prompts/generator.md:13; absent: should be in object/prompts/judge.md:54-75)
- Text: Mechanism: render_items writes the full text of every kept item with no cap or paging (ledger.py:1196-1212), and the judge must compare each candidate with it (judge.md:10-11) within about 40 tool calls. The judge reports no read of exclusions.md or items.md (the only `Read:` line is the generator's, about the object), so a judge whose read is cut or that reads only part under context pressure leaves no trace, and duplicates of the unread items get KEEP. The risk grows with run length, so standard and deep profiles suffer most. Prediction: this quick run's items.md is 74,734 bytes after 7 rounds; a single full dump of it already exceeds a tool's inline output limit in this round, and in longer runs judges' tool logs show partial reads of items.md while their verdicts still contain KEEPs. Fix: the judge echoes 'Read items: N/M' and 'Read exclusions: N/M' line counts in the verdicts, and `record` refuses when they fall short of the files' line counts.
- Status: not verified

## K08.4 No way to dispute an existing kept item mid-run
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 1
- Location: object/ledger.py:1110-1123 (also object/SKILL.md:167-171; absent: should be in object/ledger.py:1573-1577)
- Text: Mechanism: SKILL.md:169 routes 'an item they know or rule out' to `known "label" [--ruled-out]`, which always creates a new U or X item (ledger.py:1114-1119) and never links to an existing id. A user who writes mid-run 'K03.2 is wrong' gets a new X item whose label mentions K03.2, while K03.2 stays kept, can be verified and reach KEY FINDINGS, and generators see a kept item and a rejection that contradict each other. Prediction: `known RUN_DIR "K03.2 is wrong" --ruled-out` adds X1 with state rejected; K03.2 keeps state kept and its verification untouched. Fix: `known --of <id> --ruled-out` flags the existing item needs_reverify with the user's objection attached for the verifier.
- Status: not verified

## K08.5 Evidence the user sends mid-run has no route to evidence/
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 1
- Location: object/SKILL.md:167-171 (also object/SKILL.md:70, object/ledger.py:1518; absent: should be in object/ledger.py:1494-1601)
- Text: Mechanism: the rule to copy chat-only material into evidence/ is a framing step (SKILL.md:70) and `--evidence` exists only at init (ledger.py:1518). The mid-run cases (SKILL.md:167-171) cover a framing correction (phase 1 only), an item, a stop or 'unrelated'; a log or screenshot pasted during phase 1 or 2 fits none of them. Subagents cannot see the chat, so verifiers never get it unless the orchestrator improvises, and two runs given the same message differ. Prediction: no ledger subcommand records a new evidence source (subparsers at ledger.py:1500-1598), and framing.md's evidence lines never change after init. Fix: a mid-run case 'new evidence: copy it into evidence/ and run `ledger.py evidence RUN_DIR <path>`', which appends it to framing.md and requeues the items it bears on.
- Status: not verified

## K08.6 Role model never recorded, though SKILL.md says framing.md records it
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 1
- Location: object/SKILL.md:107 (also object/ledger.py:510-544, object/ledger.py:1500-1527)
- Text: Mechanism: SKILL.md:107 says roles use the orchestrator's model and that 'framing.md records it', but init has no model option (ledger.py:1500-1527) and the framing renderer writes no model line (ledger.py:510-544). After compaction, or a resume in a new session on another model (no fallback notice is issued then, unlike K01.9), nothing on disk says which model earlier rounds used, so later rounds can silently run on another model and the report cannot say so. Prediction: this run's framing.md has no line with 'model' except the A1 scope text, ledger.py never mentions a model outside its docstring, and state.json has no model field. Fix: `init --model`, recorded in framing.md and state.json; `extend` refuses or logs a change of model.
- Status: not verified

## K08.7 Wave use depends on the model passing --wave, not the ledger
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 2
- Location: object/ledger.py:584-591 (also object/ledger.py:557-558, object/ledger.py:1531-1532, object/SKILL.md:114, object/SKILL.md:119)
- Text: Mechanism: SKILL.md:114 says to repeat plain `next`, and SKILL.md:119 to use `next --wave 4` on the 'first pass only', but the ledger stores no wave policy and builds a wave on any call whenever untried open angles exist (ledger.py:557-558, 589-591), including angles added later by the judge, angle-gap or extend. Whether and when a run parallelises is left to the model's reading of 'first pass': one orchestrator never uses waves, another passes --wave 4 for angle-gap angles or after every compaction. Since waves change closure outcomes (K05.1), two runs on the same input follow different procedures. Prediction: from one state.json after an angle-gap round added two angles, `next --wave 4` returns `wave` and plain `next` returns `round`. Fix: store the wave size at init and let `next` decide; allow a wave only while total_rounds is 0.
- Status: not verified

## K08.8 Budget counts rounds only; time-capped headless sessions die in phase 1
- Investigation: I0 | angle: A1 | round: 08 | priority: 2 | cost: 1
- Location: object/ledger.py:45-49 (also object/ledger.py:332-334, object/SKILL.md:49-55; absent: should be in object/ledger.py:1500-1527)
- Text: Mechanism: the profiles limit only rounds and verifications (ledger.py:45-49); wall-clock time appears only as an estimate (SKILL.md:49-55, 3 to 8 minutes per round, standard 1.5 to 3 h, and standard is the default). Headless runs (scheduled tasks, `claude -p`, cloud sessions) often have a hard time cap, and nothing lets the ledger end divergence when time runs short, so the 80% reserve protects rounds, not minutes, and verification and the report never get their room. Distinct from K01.2 (no provisional report): even with one, the run would deliver nothing verified. Prediction: init and state.json have no deadline field; a standard run launched under a 60-minute cap is killed in phase 1 every time. Fix: `init --deadline`, and `schedule` stops divergence when the time left is below the measured verify-plus-report time.
- Status: not verified

## K09.1 Placeholder 'Blocked: none' line turns a full dry round unread
- Investigation: I0 | angle: A2 | round: 09 | priority: 3 | cost: 2
- Location: object/ledger.py:87 (also object/ledger.py:260, object/ledger.py:267, object/ledger.py:712-713, object/prompts/generator.md:56)
- Text: Mechanism: BLOCKED_RE captures any text after 'Blocked:' (ledger.py:87); read_access returns 'partial' as soon as that list is non-empty (260, 267), and apply_batch records the text as a source not read (712-713). generator.md:56 tells a generator with no item to write 'the Read: and Blocked: lines and the line ZERO ITEMS', so the dry round that should close an angle is the one most likely to carry 'Blocked: none' (or n/a, —). That round becomes unread: the angle never closes, two such rounds mark it blocked, three in a row stop phase 1 as 'incomplete (sources blocked)', and reconcile (1443-1449) forces VERDICT to call the run incomplete over a source named 'none'. Prediction: read_access('Read: 1621/1621 (ledger.py)\nBlocked: none') returns ('partial', [('none', '')]); a run whose late ZERO ITEMS rounds write 'Blocked: none' ends 'incomplete (sources blocked)' with a sources entry 'none' in status.json. Fix: drop empty or placeholder Blocked values (none, n/a, —, aucun, nothing) case-insensitively, and reword generator.md:56 so the Blocked line is omitted when nothing was blocked.
- Status: not verified

## K09.2 Finalize downgrades a refuted item to consistent, flipping its verdict
- Investigation: I0 | angle: A2 | round: 09 | priority: 2 | cost: 2
- Location: object/ledger.py:1463 (also object/ledger.py:71, object/ledger.py:1366, object/ledger.py:1421, object/ledger.py:1218-1219)
- Text: Mechanism: recheck_evidence re-checks refuted items too, because NEEDS_EVIDENCE includes 'refuted' (ledger.py:71, 1366). When the refuting quote is not found, cmd_finalize sets the status to 'consistent' (1463) whatever the old status. 'Consistent' means the evidence agrees with the item, so a failed re-check of a refutation turns a ruled-out item into a supported lead instead of weakening it to unknown: reconcile then flags it in RULED OUT (1421), and the annex sorts it above refuted items (1218-1219). Prediction: a kept item with status 'refuted' whose quote does not match its cited line leaves finalize as 'consistent' with note 'was refuted; evidence not found on re-check', and reconcile reports '<id> is in RULED OUT but its status is consistent'. Fix: downgrade a refuted item to 'untestable' (or clear its verification and set needs_reverify), never to 'consistent'.
- Status: not verified

## K09.3 Sub-cause verification reserve held even when deepening is unaffordable
- Investigation: I0 | angle: A2 | round: 09 | priority: 1 | cost: 2
- Location: object/ledger.py:627-630 (also object/ledger.py:576, object/ledger.py:652-663)
- Text: Mechanism: verify_queue holds back max_verifications//3 whenever a deepen candidate exists (ledger.py:627-630), but _deepen_candidates ignores rounds (652-663) while _next deepens only if _rounds_left >= MIN_SUB_ROUNDS x candidates (576). When rounds are short (e.g. a quick EXPLAIN run whose phase 1 ended on budget, rounds_left 0), deepening can never happen, yet any verify queue recomputed after a confirmed non-actionable item exists (between sequential batches, after extend, known or a merge relabel) keeps depth-0 items out. The queue empties, phase 3 starts, and the reserved verifications are never spent. This is the converse of K05.2 (reserve zero at the first verify). Prediction: EXPLAIN quick, one confirmed non-actionable item, rounds_left < 2 x candidates, `next` after a partial verification returns at most left - 3 depth-0 items, then report, with verifications_used < max_verifications and depth-0 items still 'not verified'. Fix: set the reserve to 0 unless the same affordability test as _next holds.
- Status: not verified

## K09.4 extend never resumes sub-investigations stopped on budget
- Investigation: I0 | angle: A2 | round: 09 | priority: 2 | cost: 2
- Location: object/ledger.py:1074-1081 (also object/ledger.py:1044, object/ledger.py:653)
- Text: Mechanism: cmd_extend resets only investigations[0]: stop None and a new round_limit (ledger.py:1074-1081). Sub-investigations stopped on 'budget' keep their stop and their absolute round_limit (1044), and _deepen_candidates skips their parent items as already opened (653), so no path gives these branches the new rounds. In EXPLAIN, 'continue' after the recursion ran out of budget reruns only the root, often already saturated, and the granted rounds go unused. Prediction: EXPLAIN run with I1 stopped on 'budget'; after `extend`, no `next` returns a round with investigation I1, I1.stop stays 'budget' in status.json, and total_rounds grows only by root rounds (or not at all if the root re-saturates at once). Fix: in extend, also clear the stop of every investigation stopped on 'budget' and give each a fresh slice of round_limit.
- Status: not verified

## K09.5 Noisy blind draw certifies saturation, contrary to SKILL.md's all-duplicates rule
- Investigation: I0 | angle: A2 | round: 09 | priority: 2 | cost: 2
- Location: object/ledger.py:816-823 (also object/ledger.py:371, object/ledger.py:356-362, object/SKILL.md:141)
- Text: Mechanism: in apply_batch, every readable blind outcome other than 'unread' takes the final branch (ledger.py:816-823), 'noisy' included: it sets blind_checked_at = closures, and schedule then stops on 'saturation' (356-362). SKILL.md:141 requires 'the blind draw is all duplicates', and _classify itself says noisy is 'not proof of exhaustion' (371); angles need two noisy rounds to close (805-808), yet one all-filler blind draw ends the run. Prediction: standard run, all angles closed, dry angle-gap, blind round whose verdicts are all NOMECH/NOTEST/OFFTOPIC with a full Read line: next is phase-1-done with stop 'saturation' and coverage_estimate 'blind draw returned nothing judgeable', no second blind draw. Fix: on a noisy blind outcome leave blind_checked_at unchanged (with a cap, e.g. two noisy draws) and never stop on 'saturation' from it.
- Status: not verified

## K09.6 Zero parsed candidates without ZERO ITEMS recorded dry, closing the angle
- Investigation: I0 | angle: A2 | round: 09 | priority: 2 | cost: 2
- Location: object/ledger.py:703 (also object/ledger.py:81, object/ledger.py:369-370, object/ledger.py:803-804, object/prompts/generator.md:56)
- Text: Mechanism: candidates are only lines matching `^##\s+C\d+\.\d+` (ledger.py:81, 703). A file whose items use '### C09.1', '## 1.' or bold ids, or a truncated file with only header and Read line, yields zero candidates. If the judge returns an empty verdict list (it judges 'every ## C<ROUND>.n header', or drops its verdicts after a refused record lists them as unknown), _validate passes and _classify returns 'dry' (369-370), which closes the angle (803-804). The ZERO ITEMS line that generator.md:56 requires for an empty answer is never checked. Prediction: CANDIDATE_RE.findall('### C09.1 Title') returns []; a candidates file with items under '### C09.1', a full Read line and an empty verdicts list is accepted by record as 'dry' and the angle is closed. Fix: when no candidate is parsed, refuse record unless the file contains a ZERO ITEMS line.
- Status: not verified

## K09.7 Judge failure discards valid candidates and charges a budget round
- Investigation: I0 | angle: A2 | round: 09 | priority: 1 | cost: 2
- Location: object/ledger.py:951-966
- Text: Mechanism: `fail --role judge` takes the generator branch (ledger.py:951-966): total_rounds and failed_in_a_row go up and rNN-candidates.md is renamed .failed. The generator's valid output is thrown away and the next `next` schedules a new generator on the same angle under a new round id, so each judge failure costs a generator call and a budget round. Distinct from K01.4, which is about the failure kind, not the role. Prediction: after `fail --role judge`, rounds/ holds rNN-candidates.md.failed, `next` returns a round on the same angle numbered NN+1, and counters.total_rounds is one higher with nothing kept. Fix: for role judge keep the candidates file and the round id, log the failure without consuming a round, and re-run only the judge.
- Status: not verified

## K09.8 extend --angle on an existing name silently drops the new scope
- Investigation: I0 | angle: A2 | round: 09 | priority: 2 | cost: 1
- Location: object/ledger.py:1084-1087
- Text: Mechanism: in cmd_extend, an --angle whose name matches an existing angle only calls _reopen (ledger.py:1084-1087); the scope parsed with it is discarded. A resume like 'dig into <angle> | narrower scope' reopens the same scope that already ran dry, so the next round repeats the old region and closes the angle again. Prediction: after `extend --angle "<existing name> | new scope"`, state.json still holds the old scope, `next` returns the old scope, and the following round is dry. Fix: when the name exists and a scope is given, replace or extend the angle's scope and log the change.
- Status: not verified

## K09.9 Read denominator self-reported; partial reads of the snapshot count as full
- Investigation: I0 | angle: A2 | round: 09 | priority: 3 | cost: 1
- Location: object/ledger.py:264-269 (also object/ledger.py:433, object/prompts/generator.md:10, object/prompts/generator.md:43)
- Text: Mechanism: read_access compares the generator's N with its own M (ledger.py:264-269); the ledger holds the snapshot file list (433) but never computes how much was scheduled. A generator that opens only some files and counts only those reports 'full', so a dry round that skipped files closes its angle, and the same content gives 'full' or 'partial' depending on how the generator counts. Unlike K05.4 (which part was read, parted runs only), this is about how much, in every run. Prediction: this run's rounds/ shows four denominators for the same 2220-line snapshot, all recorded 'full': r02 'Read: 1621/1621' (ledger.py only), r09 'Read: 1863/1863' (ledger.py + SKILL.md), r05 'Read: 2297/2297' (adds framing.md and exclusions.md), r01 'Read: 2220/2220'. Fix: compute the expected line count from the snapshot (or the scheduled part) and treat a Read line below it, or naming files outside it, as partial.
- Status: confirmed — object/ledger.py:267 "if done < total or blocked:" ; rounds/r02-candidates.md:2 "Read: 1621/1621 (object/ledger.py)" ; verification/V1-K09.9.txt:59 "A1: ('A1', 'closed') | round 01 read: full outcome: dry"

