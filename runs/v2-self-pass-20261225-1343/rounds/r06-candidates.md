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
