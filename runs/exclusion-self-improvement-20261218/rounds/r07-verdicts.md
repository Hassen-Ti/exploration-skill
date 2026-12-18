# Round 07 — verdicts

## Kept

### K07.1 Retry-once with no error classes or backoff: a transient rate-limit burst ends Phase 1 [A3]
- From: C07.1
- Goal: G3, G4 (also G1)
- Mechanism: :207 retries a failed role call once, straight away, whatever the error, then records FAILED; two consecutive FAILED rounds stop Phase 1 with "failed (PHASE 1)" (:120-123). In a long Claude Code run the most common failure is transient (API rate limit HTTP 429, overload). An error that reaches the orchestrator has usually already outlasted the client's own retries, so an immediate retry lands in the same window. A throttling burst of a minute or two fails generator, retry, generator and retry, and the run stops with most angles untried. Coverage then depends on API load at run time, not on the subject. Permanent errors (prompt too long, tool denied) get the same useless retry. Distinct from K03.10 (which calls the failure consequences cover) and K03.5 (per-role caps): here the retry policy itself has no error classes and no wait.
- Prediction: this run's log.md:1177 records "1re tentative du générateur : ÉCHEC (limite de débit API, HTTP 429) ; relancé une fois (section 5)"; :207 sets no wait. Simulation: a 90-second 429 window over rounds 7–8 makes all four calls fail → stop = "failed (PHASE 1)" at round 8 with A7–A8 untried; the same run replayed an hour later reaches saturation.
- Locator: SKILL.v1.md:120-123, :207
- Fix idea: classify errors. On rate limit or overload, back off (e.g. 30 s, 2 min, 5 min) before retrying and do not count it toward `failed_in_a_row`. Keep the single retry for other errors. Log the error class.

### K07.2 No object snapshot: the live object changes during a multi-hour run and locators drift [A5]
- From: C07.2
- Goal: G5, G4
- Mechanism: framing lists the object's parts (:37) but never pins a version, so every role reads the live working tree for hours. The user (IDE, another session) can change it, and so can the roles: the no-side-effect rule binds only the verifier (:80), so a generator or judge may run a build or test that writes files, and "scripts on copies" (:80) gives no way to make the copy, so checks run in the live tree. Later rounds and the verifier then see a different object than the rounds that produced the items. File:line locators drift, the reconcile re-open (:278) downgrades true items as "evidence not found on re-check" or confirms them against changed lines, and exclusion labels point at code that no longer exists.
- Prediction: text: no framing line (:29-42) records a commit hash, checksum or copy, and :80 gives no copy procedure; this run froze its own copy unprompted (log.md:7, "le texte gelé `object/SKILL.v1.md`"). Simulation: EXPLORE on a repository; between round 3 and Phase 2 the user inserts 40 lines at the top of a file; at reconcile every round 1–3 locator into that file is 40 lines off and those items are downgraded.
- Locator: SKILL.v1.md:29-42 (no snapshot step), :37, :80, :91, :278
- Fix idea: snapshot the object at framing (commit or stash hash, or a copy in the run folder) and give every role that path; run checks in a git worktree or temporary copy; record the snapshot ID in COVERAGE.

### K07.3 "Given" is logged as "examined": content no role read (Read paging, skimming) counts as covered [A1]
- From: C07.3
- Goal: G1
- Mechanism: the log records "which parts each round was given" and COVERAGE lists only parts "never examined" (:37, :238-240), so handing a part over counts as examining it. In Claude Code a role sees a part through the Read tool, which by default returns only a first page of a long file (up to about 25,000 tokens per call), and a subagent may skim a path or never open it. No role reports which files and line ranges it actually read. The tail of a long file can thus go unseen while COVERAGE calls the part examined and saturation is declared over unread content. Distinct from K01.7 (tracking granularity, angle vs angle × part, and convergence on salient elements): even a full angle × part matrix filled from "given" would mark unread ranges as covered.
- Prediction: text: :37 and :238-240 track parts handed over; no role output has a field for ranges read. Simulation: one 3,000-line module given whole; the generator's tool log shows a single Read with no offset; no candidate in any round cites a line past the first page; COVERAGE lists the module as examined and nothing as "not covered".
- Locator: SKILL.v1.md:37, :51, :54, :238-240
- Fix idea: split parts so each fits one Read page; each role returns the files and line ranges it read; COVERAGE is computed from the union of ranges read, not from what was handed over.

### K07.4 Run folder identity undefined: cwd-relative path, improvised slug, day-granular name [A7]
- From: C07.4
- Goal: G2, G3 (also G4, G7)
- Mechanism: :286 names the folder `exclusion-<slug>-<YYYYMMDD>/` with no root, no rule that derives the slug and no index.
  - In Claude Code the cwd is the user's project, so run folders (raw candidates, fetched web content, verbatim quotes) land in the git working tree and get swept into the next `git add -A`.
  - Resume (:211) needs "the run's log", but a new session re-derives the slug and the date changes overnight. It looks for a folder that does not exist, falls back to the report or restarts, and rejected items come back.
  - The same question asked twice on the same day maps to the same folder. The second run appends to or overwrites the first log, against :286's own aim; the :280 round-count check fails or is "fixed" against mixed rounds; two concurrent sessions write one log.md.
  Distinct from K02.9 (which state is persisted) and K06.8 (report overwritten by a resume of the same run).
- Prediction: this run improvised its location (`runs/exclusion-self-improvement-20261218/`, tracked in the plugin's git tree), not `exclusion-<slug>-<YYYYMMDD>/` at the cwd. Simulation: Monday, "why is checkout slow" creates `exclusion-checkout-slow-20261214/`; Tuesday, in a new session, "encore" looks for `exclusion-checkout-latency-20261215/`, finds nothing and restarts the numbering at round 1.
- Locator: SKILL.v1.md:211, :280, :286
- Fix idea: a fixed, git-ignored root (e.g. `.exclusion-runs/`), a run ID of slug + timestamp, and an `index.md` mapping each question to its run ID; resume reads the index and asks only if two runs match; a new run never reuses an existing folder.

### K07.5 Recursion or resume handed to a subagent silently runs single-agent and escapes the global counters [A7]
- From: C07.5
- Goal: G3, G4 (also G1)
- Mechanism: the GLOBAL counters (:105-106, :209) assume every investigate() runs where it can read and update them, but nothing says sub-investigations (:148) or "dig into X" (:211) must run in the top-level session, and under context pressure (K03.2) delegating a branch to a subagent is the natural move. A Claude Code subagent has no Agent tool, so the delegated branch plays all four roles in one context (the anchoring :46 warns against), with or without the single-agent budget (:39). Its rounds and checks reach the parent only through its own report, so the global caps (:209) stop being enforced, and COVERAGE never records "single-agent (anchoring risk)" for that branch.
- Prediction: observable: role subagents in this run have no Agent tool; text: :105-109 and :148 never say where investigate() runs. Simulation: the depth-1 branch is delegated to a subagent, which runs 10 rounds and 6 verifications as generator and judge itself; the parent still counts total_rounds = 12 and verifications_used = 9 and starts the next branch on a budget already spent.
- Locator: SKILL.v1.md:39, :46-49, :105-109, :148, :209, :211
- Fix idea: every investigate() and every resume runs in the top-level session; a subagent only ever plays one role; the counters live in the run's state file.

### K07.6 No scheduling policy for role calls: serial, batched, parallel or background improvised [A7]
- From: C07.6
- Goal: G7, G4 (also G2, G5)
- Mechanism: the spec says which roles are separate (:48), not how their calls are scheduled.
  - Phase 2 is a serial loop of up to 15 independent single-item spawns (:140-142), although Claude Code runs several Agent calls from one message in parallel. Orchestrators therefore improvise batches, and batch size changes results: a verifier holding several items anchors across their evidence, and one failed batch call marks all its items "not verified (tool failure)".
  - Parallel first-pass generators or judges are not forbidden: each one's exclusion and kept lists miss its siblings' items, the same item is kept twice, and the empty-round order (:127-134) is undefined.
  - Foreground vs background is unstated: a background spawn returns before its result exists and can be read as a zero-item answer.
- Prediction: text: no line sets a scheduling policy ("batch" appears only as the round's set of candidates, :60, :157; no "parallel", "concurrent" or "background"); this run's deviation (c) (log.md framing) batched verifications. Simulation: orchestrator A verifies 15 items in 15 parallel single-item calls, B in 3 serial calls of 5; B takes several times longer and its statuses differ on items that share evidence with a batch-mate.
- Locator: SKILL.v1.md:48, :117-126, :140-142 (policy absent; belongs in section 3)
- Fix idea: rounds run strictly in sequence, in the foreground; each verification is one item per call, issued in parallel groups of N in a single message; parallel first-pass generators only if one cross-batch judge follows.

### K07.7 Loop control is computed by the model each round; no state file or helper script [A4]
- From: C07.7
- Goal: G4 (also G3)
- Mechanism: the orchestrator holds the counters (total_rounds, empty_rounds, failed_in_a_row, verifications_used), the angle statuses and yields in prose, and evaluates the scheduling and stop tests itself (:114, :117, :129, :131-135) across 40–80 tool calls; the plugin ships no state schema and no script. Bookkeeping by sampling drifts (a counter not reset, a closed angle scheduled again), so identical round outcomes give different stop rounds or reasons. :280 ("the round counts match the log") shows drift is expected but checks only round counts, and only at the end. Detail: "untried first" and "least-filled" have no tie-break (:117, :174), a second source of divergence that a script would also remove. Distinct from K03.1 and K02.9 (state lost or not persisted): here nothing is lost; the arithmetic and scheduling themselves are unreliable.
- Prediction: repository: `skills/exclusion-exploration/` holds only SKILL.md, and plugin.v1.json declares nothing else. Simulation: give fresh orchestrators the pseudocode and the same scripted round outcomes (no ties); across replays a counter or angle status diverges, so the targeted angle, the stop round or the stop reason differs.
- Locator: SKILL.v1.md:104-155, :165-192, :280; plugin.v1.json (no scripts)
- Fix idea: ship `scripts/state.py` with a JSON state file (counters, angles, lists) and the commands `next-round`, `record-round <verdicts>` and `should-stop`; the orchestrator calls it every round and copies its output into the log.

### K07.8 Role subagents inherit ambient instructions (CLAUDE.md, preferences, memory) that override role rules [A4]
- From: C07.8
- Goal: G4 (also G1, G2)
- Mechanism: a Claude Code subagent receives more than its role prompt: project and user CLAUDE.md, user-level preferences or memory where enabled, the skill list and environment notes. Role prompts carry only the two suffixes (:50-51) and no precedence rule, so an ambient "keep answers to 3 bullets", "answer in Spanish" or "be encouraging" reshapes the roles: a capped generator makes angles look exhausted sooner (earlier "saturation"), another language weakens label matching for DUP, an encouraging judge keeps filler. The same question gives different runs in different projects or for different users, and COVERAGE does not record it. Distinct from K04.1 (prompt wording improvised) and K04.2 (agent type and model): a verbatim template on a pinned model is still overridden.
- Prediction: observable: role subagents in this run receive a user-level preference block, memory-tool notes and the skill list alongside the role prompt. Simulation: add "Keep every answer to 3 bullet points or fewer." to the project CLAUDE.md; generators return at most 3 items per round instead of 6–10, and the run reaches "saturation" several rounds earlier with fewer kept items.
- Locator: SKILL.v1.md:50-51, :56 (precedence rule absent)
- Fix idea: each role prompt states that its output format, item cap and language rule override project or user style instructions; COVERAGE notes when ambient instructions were detected.

### K07.9 Runtime conditions ("user present", Agent tool, filesystem) undefined across surfaces: a headless run ends on a question [A7]
- From: C07.9
- Goal: G3, G4 (also G7)
- Mechanism: the run branches on "user present / around" (:33, :35, :42, :213), "Agent tool available" (:39, :48) and "a filesystem is available" (:286), defines none of them and names no surface.
  - Headless (`claude -p`, Agent SDK, scheduled task): the user launched the run, so the orchestrator may judge them present and ask the framing question (:33). The turn ends there, and the run's only output is the question.
  - claude.ai with code execution: no Agent tool (single-agent, 5 rounds), and a filesystem discarded with the conversation, so the log path (:286) is dead and "continue" in a new chat finds no log.
  - Cloud sessions: the run folder vanishes with the container unless committed.
  COVERAGE has no surface field. Distinct from K03.4 (status messages that accidentally end the turn): here a deliberate question is asked because presence is undefined, and persistence depends on the surface.
- Prediction: text: no line defines presence or lists surfaces; COVERAGE (:237-241) has no surface field. Simulation: the same EXPLAIN request delivers a report interactively in Claude Code; under `claude -p` its last message is "Question as read: …? Mode …" and it exits with no report.md.
- Locator: SKILL.v1.md:33, :35, :39, :42, :213, :237-241, :286
- Fix idea: a surface table in framing (interactive Claude Code; headless: never ask, assume the user absent; claude.ai: single-agent, report saved to outputs and pasted in chat); record the surface and the presence assumption in COVERAGE.

### K07.10 Budget counted only in rounds: run-level time and tokens never estimated, shown or capped [A3]
- From: C07.10
- Goal: G7, G3
- Mechanism: the budget (:39) and the framing sent to the user (:42) count only rounds and checks. The real cost is per spawn: up to 24 rounds × 2 calls, plus 15 verifications, the writer and retries, about 65–80 subagents, each paying a start-up load and rereading the object and lists. At this run's pace (about 7 min per round) the default Phase 1 alone is about 3 hours. Nothing estimates this at framing, shows it to the user, caps it in time or tokens, or adapts when the account's usage window or rate limit runs out, so the run ends on the provider's limit, not on one of its own stop rules. Distinct from K03.5 (per-role caps, one runaway call) and K03.2 (orchestrator context): this is run-level spend and its disclosure.
- Prediction: text: :39 and :42 contain no time, token or cost word. This run: round files 08:37 → 09:17 for rounds 01–06, then a gap of over two hours (r07 candidates at 11:53), and round 07 opens with an HTTP 429 (log.md:1177). Simulation: a user on a usage-capped plan runs EXPLORE with the defaults on a mid-size repository; the usage window runs out around round 12–15 and the session stops on the provider's limit, not on a stop reason of the skill.
- Locator: SKILL.v1.md:39, :42, :208-209
- Fix idea: at framing, multiply the expected spawns by the measured minutes per call and show "≈ N subagent calls, ≈ T hours" next to the budget; add a wall-clock cap (e.g. Phase 1 ends at 60% of T); offer a reduced profile (fewer angles, `max_rounds` = angles + 2) when T is large.

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
