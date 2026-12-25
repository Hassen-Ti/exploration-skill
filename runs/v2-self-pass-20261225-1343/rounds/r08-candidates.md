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
