# Round 07 — angle A7 — candidates

## C07.1 Immediate retry-once turns transient rate limits into run-ending failures
- Goal: G3 (also G1, G4)
- Mechanism: :207 retries a failed role call once, straight away, with no error classes and no wait, then records FAILED. Two consecutive FAILED rounds end Phase 1 with "failed (PHASE 1)" (:120-123). In a long Claude Code run the most common subagent failure is transient: API rate limit (HTTP 429) or overload, which clears after a backoff of seconds to minutes. An immediate retry falls in the same window. So one throttling burst of a minute or two makes 4 calls fail, gives 2 FAILED rounds and ends exploration with most angles untried. Whether a run covers 8 angles or 2 then depends on API load at that moment, not on the subject (G4). A permanent error (prompt too long, tool denied) is retried the same way and wastes a call.
- Prediction: this run's log, round 07: "1re tentative du générateur : ÉCHEC (limite de débit API, HTTP 429) ; relancé une fois (section 5)" (log.md:1177). The retry is immediate because nothing in :207 says to wait. Simulation: a 90-second 429 window covers rounds 7–8. Generator, retry, generator and retry all fail inside it, so stop = "failed (PHASE 1)" at round 8 with angles A7–A8 never tried. The same run replayed an hour later reaches saturation.
- Locator: SKILL.v1.md:120-123, :207
- Fix idea: classify errors. On rate limit or overload, back off (e.g. 30 s, 2 min, 5 min) before retrying and do not count the failure toward `failed_in_a_row`. Keep the single retry for other errors, and log the error class.

## C07.2 No object snapshot: live files change during a multi-hour run
- Goal: G5, G4
- Mechanism: framing lists the object's parts (:37) but never pins a version. Every role reads the live working tree. A run takes hours (about 7.3 min per round in this run, see C07.10), and in Claude Code the user keeps editing the same repository in an IDE or another session. The roles change it too: the no-side-effect rule binds only the verifier (:80), so a general-purpose generator or judge can run a build or test that writes caches, snapshots or generated files, or can edit a file to probe a hypothesis. The verifier's "scripts on copies" (:80) names no way to make the copy, so tests run in the live tree. The effects: later rounds and the verifier see a different object than the rounds that produced the items, file:line locators drift, and the reconcile re-open (:278) either downgrades true items to "evidence not found on re-check" or confirms them against changed lines. Exclusion labels also point at code that no longer exists.
- Prediction: this run had to freeze a copy on its own: log.md:7 reads "le texte gelé `object/SKILL.v1.md`", a step the spec does not ask for. In the text, no line records a commit hash, a checksum or a copy of the object, and :80 gives no copy procedure. Simulation: EXPLORE on a repository. Between round 3 and Phase 2 the user adds 40 lines at the top of a file. At reconcile, every locator from rounds 1–3 into that file is 40 lines off, and those items are downgraded.
- Locator: SKILL.v1.md:37, :80, :91, :278 (no snapshot step in framing, :29-42)
- Fix idea: at framing, snapshot the object (commit or stash hash, or a copy inside the run folder) and give every role that path. Run checks in a git worktree or a temporary copy, and record the snapshot ID in COVERAGE.

## C07.3 "Part given" logged as examined, though the Read tool truncates
- Goal: G1
- Mechanism: under :37 the log records "which parts each round was given", and COVERAGE lists only "parts never examined". Being given a part is treated as having examined it. In Claude Code a part reaches a role in one of two ways: the orchestrator pastes it (:51), or the subagent reads it from a path (this run's deviation (a), and the fix for K03.2). Both go through the Read tool, which returns only the first page of a long file (its own description says: "By default, returns up to 25,000 tokens a call … A longer file comes as its first page"). A subagent may also skim a path or never open it. So the tail of a long file is never seen, yet COVERAGE reports the part as examined, and saturation is declared over content no role read. No role is asked to report what it actually read.
- Prediction: in the text, :37 and :238-240 track the parts handed over, not the ranges read, and no role output has a field for read ranges. Simulation: the object is one 3,000-line module, given whole. The generator's tool log shows a single Read with no offset. No candidate in any round cites a line past the first page. COVERAGE lists the module as examined and nothing as "not covered".
- Locator: SKILL.v1.md:37, :51, :54, :238-240
- Fix idea: split parts so each fits in one Read page. Each role returns the files and line ranges it read, and COVERAGE is computed from the union of the ranges read, not from what was handed over.

## C07.4 Run folder: cwd-relative, improvised slug, day-granular name collides
- Goal: G2, G3 (also G4, G7)
- Mechanism: :286 names the folder `exclusion-<slug>-<YYYYMMDD>/`. The path is relative to nothing, no rule derives the slug, and there is no index.
  - **It lands in the user's repository.** In Claude Code the cwd is the user's project, so run folders (raw candidates, fetched web content, verbatim quotes) end up in the git working tree, appear in `git status`, and get swept into the next `git add -A`.
  - **Resume cannot find the log.** Resume (:211) needs "the run's log", but a new session picks the slug afresh and the date changes overnight. The folder it looks for, `exclusion-<other-slug>-<today>/`, does not exist, so resume falls back to the report or restarts, and rejected items are proposed again.
  - **Two runs collide.** The same question asked twice on the same day maps to the same folder. The second, separate run appends to or overwrites the first log, against :286's own aim ("a fixed file name would let a second run overwrite the first"). The check "the round counts match the log" (:280) then fails, or is "fixed" against mixed rounds. Two concurrent sessions write to the same log.md.
- Prediction: this run already improvised its location. It lives in `runs/exclusion-self-improvement-20261218/` inside the plugin's git working tree (and is tracked there), not in `exclusion-<slug>-<YYYYMMDD>/` at the cwd. Simulation: on Monday, "why is checkout slow" creates `exclusion-checkout-slow-20261214/`. On Tuesday, in a new session, "encore" makes the orchestrator look for `exclusion-checkout-latency-20261215/`. It finds nothing and restarts the round numbering at 1.
- Locator: SKILL.v1.md:211, :280, :286
- Fix idea: use a fixed, git-ignored root (e.g. `.exclusion-runs/`), a run ID of slug plus timestamp, and an `index.md` that maps each question to its run ID. Resume reads the index and asks only if two runs match. A new run never reuses an existing folder.

## C07.5 Recursion delegated to a subagent loses Agent tool and global counters
- Goal: G3, G4 (also G1)
- Mechanism: the GLOBAL counters (:105-106, :209) assume every investigate() runs in one process that can read and update them. Nothing says sub-investigations (:148) or "dig into X" (:211) must run in the top-level session, and under context pressure (K03.2) handing a sub-investigation to a subagent is the natural move. But in Claude Code a subagent cannot spawn subagents, so the delegated branch silently runs single-agent. All four roles share one context, the anchoring :46 warns against, and whether the single-agent budget (`max_rounds` = 5, :39) applies is left to chance. The parent's `total_rounds` and `verifications_used` cannot see the child's rounds and checks except through the child's own report, so the global cap (:209) stops being enforced. COVERAGE never records "single-agent (anchoring risk)" for that branch, because the parent never learns it.
- Prediction: observable in this run: this generator subagent's tool list contains no Agent tool. In the text, :105-109 and :148 never say where investigate() runs. Simulation: the depth-1 branch "Why the supplier change?" is handed to a subagent. It plays generator and judge itself, runs 10 rounds and 6 verifications, and reports "done". The parent still counts total_rounds = 12 and verifications_used = 9, and starts the next branch on a budget that is already spent.
- Locator: SKILL.v1.md:39, :46-49, :105-109, :148, :209, :211
- Fix idea: add a rule that every investigate() and every resume runs in the top-level session, and that a subagent only ever plays a single role. Keep the counters in the run's state file.

## C07.6 No scheduling policy for Agent calls: serial, batched or parallel improvised
- Goal: G7, G4 (also G2)
- Mechanism: the spec says which roles are separate (:48), not how their calls are scheduled.
  - **Verification is serial by default.** Phase 2 is a serial loop with one verifier per item (:140-142), up to 15 spawns that each reload the object. Yet the checks are independent, and Claude Code runs several Agent calls from one message at the same time. At this run's pace (C07.10), serial verification adds roughly an hour.
  - **So orchestrators improvise batches.** This run grouped "les vérifications … en quelques appels de vérificateur ; chaque item compte pour une vérification" (log.md framing, deviation (c)). Batch size then changes results: a verifier holding several items sees all their evidence and anchors across them, and one failed batch call marks every item in it "not verified (tool failure)".
  - **The opposite shortcut is not forbidden either.** If first-pass generators or judges run in parallel, each generator's exclusion list lacks its siblings' items, and each judge compares against a kept list that misses the other batches. The same item is kept twice, and the empty-round order (:127-134) is undefined.
  - **Foreground versus background is unstated.** A background spawn returns before its result exists, and a hurried orchestrator can read that as a zero-item answer.
- Prediction: in the text, no line contains "parallel", "concurrent", "batch" or "background". This run's deviation (c) shows the improvisation. Simulation: orchestrator A verifies 15 items in 15 parallel single-item calls (about 5 min). Orchestrator B uses 3 serial calls of 5 items (about 20 min). B's statuses differ on items that share evidence with a rival in the same batch.
- Locator: SKILL.v1.md:48, :117-126, :140-142 (no policy; it belongs in section 3)
- Fix idea: state the policy. Rounds run strictly in sequence, in the foreground. Each verification is one item per call, independent, issued in parallel groups of N in a single message. Parallel first-pass generators are allowed only if one cross-batch judge follows.

## C07.7 Control flow computed by the model; no state file or helper script
- Goal: G4 (also G3)
- Mechanism: the orchestrator holds the loop's state in prose and evaluates its decisions itself, across 40–80 tool calls. The state is `total_rounds`, `empty_rounds`, `failed_in_a_row`, `verifications_used`, the open/closed/tried status of each angle and each angle's yield. The decisions are the least-filled angle (:117), "every angle has had at least one round" (:129), the 0.8 × 30 threshold (:114) and the stop tests (:131-135). The plugin ships only SKILL.md and plugin.json: no state-file schema and no script. An LLM keeping books over a long tool loop drifts: a counter is not reset, a closed angle is scheduled again, a tie is broken differently. Two runs with the same round outcomes then stop at different rounds or for different reasons. :280 ("the round counts match the log") shows the drift is expected, but it checks only round counts, and only at the end. This differs from K03.1 (state lost on interrupt): even when nothing is lost, the arithmetic and the scheduling are done by sampling.
- Prediction: in the repository, `skills/exclusion-exploration/` contains only SKILL.md, and plugin.v1.json declares nothing else. Simulation: give two fresh orchestrators the pseudocode and the same scripted sequence of round outcomes, including a tie for "least-filled". They disagree on which angle round 7 targets, the stop round, or both.
- Locator: SKILL.v1.md:104-155, :165-192, :280; plugin.v1.json (no scripts)
- Fix idea: ship `scripts/state.py` with a JSON state file (counters, angles, lists) and the commands `next-round`, `record-round <verdicts>` and `should-stop`. The orchestrator calls it every round and copies its output into the log.

## C07.8 Role subagents inherit ambient instructions that override role output
- Goal: G4 (also G1, G2)
- Mechanism: a Claude Code subagent receives more than its role prompt: the project and user CLAUDE.md, user-level preferences or memory where enabled, the session's skill list and environment notes. The role prompts carry only two suffixes (:50-51) and say nothing about which instructions win. So an ambient instruction such as "keep answers to 3 bullets", "always answer in Spanish" or "always propose a fix" reshapes each role:
  - a generator capped at 3 items makes angles look exhausted sooner, so angles close and "saturation" comes earlier;
  - a generator that answers in another language writes labels that no longer match the exclusion list's wording, which weakens DUP matching;
  - a judge told to be encouraging keeps filler.
  The same question then gives different runs in different projects or for different users, and COVERAGE does not record that ambient instructions were present.
- Prediction: observable in this run: this generator's context begins with the session's user-level preference block, notes on the memory tools and the full skill list, all ahead of the role prompt. Simulation: add "Keep every answer to 3 bullet points or fewer." to the project CLAUDE.md. Generators return at most 3 items per round instead of 6–10, and the run reaches "saturation" several rounds earlier, with fewer kept items than the same run without the line.
- Locator: SKILL.v1.md:50-51, :56 (precedence rule absent)
- Fix idea: each role prompt states that its output format, item cap and language rule take precedence over project or user style instructions. COVERAGE notes when ambient instructions were detected.

## C07.9 "User present" and "filesystem available" undefined across Claude surfaces
- Goal: G3, G4 (also G7)
- Mechanism: the run branches on runtime conditions it never defines: "user present" or "around" (:33, :35, :42, :213), "Agent tool available" (:39, :48) and "a filesystem is available" (:286). They come out differently on each surface, and the spec names no surface:
  - **Headless.** Under `claude -p`, the Agent SDK or a scheduled task, the user launched the run, so the orchestrator may judge them "present" and ask the framing question (:33). The turn ends on that question, and the run's only output is the question, with no report.
  - **claude.ai with code execution.** There is no Agent tool, so the run is single-agent with 5 rounds. A filesystem exists but is thrown away with the conversation: the log is written, the one-line path (:286) points to a file the user cannot open later, and "continue" in a new chat finds no log.
  - **Claude Code cloud sessions.** The run folder lives in a container that disappears unless it is committed.
  The same request thus produces structurally different runs, and nothing in COVERAGE names the surface.
- Prediction: in the text, no line defines presence or lists surfaces, and COVERAGE (:237-241) has no surface field. Simulation: the same EXPLAIN request run interactively in Claude Code delivers a report. Run via `claude -p`, its last message is "Question as read: …? Mode …" and it exits with no report.md.
- Locator: SKILL.v1.md:33, :35, :39, :42, :213, :237-241, :286
- Fix idea: add a surface table to framing:
  - interactive Claude Code;
  - headless (never ask the user; assume they are absent);
  - claude.ai (single-agent; copy the report to the outputs folder and paste it in chat).
  Record the surface and the presence assumption in COVERAGE.

## C07.10 Budget only in rounds: hours and tokens never estimated or capped
- Goal: G7, G3
- Mechanism: the budget (:39) counts rounds and checks, and the framing sent to the user (:42) states it in those units. The real cost lies elsewhere:
  - **Spawns.** Every fresh subagent (:48) pays a fixed start-up load (system prompt, tool schemas, skill list, rereading the object and the lists) before doing any work. Up to 24 rounds × 2 calls, plus 15 verifications, the writer and retries, comes to roughly 65–80 spawns.
  - **Wall-clock.** In this run, 6 rounds took 44 minutes (prompts written at 08:33, round-06 verdicts at 09:17, about 7.3 min per round). The default budget therefore means about 3 hours of Phase 1 before any verification.
  - **Nothing manages it.** Nothing estimates this cost at framing, shows it to the user, caps it in time or tokens, or adapts the plan when the account's usage window or rate limit runs out mid-run. The run then stops on the provider's limit, not on its own stop rules.
  This differs from K03.2 (orchestrator context) and K03.5 (per-role caps): it is about run-level spend and telling the user about it.
- Prediction: in the text, :39 and :42 mention only rounds and verifications, with no time, token or cost word in the budget. In this run, the round files are timestamped 08:37 → 09:17 for rounds 01–06, and the round-07 entry comes after a 2 h 28 min gap and opens with an HTTP 429 failure (log.md:1177). Simulation: a user on a usage-capped plan runs EXPLORE with the defaults on a mid-size repository. The usage window runs out around round 12–15, and the session stops on the provider's limit, not on a stop reason of the skill.
- Locator: SKILL.v1.md:39, :42, :208-209
- Fix idea: at framing, multiply the expected spawns by the measured minutes per call and show "≈ N subagent calls, ≈ T hours" next to the budget. Add a wall-clock cap (e.g. Phase 1 ends at 60% of T), and offer a reduced profile (fewer angles, `max_rounds` = angles + 2) when T is large.
