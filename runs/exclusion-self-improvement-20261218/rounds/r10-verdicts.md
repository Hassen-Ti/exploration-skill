# Round 10 — verdicts

## Kept

### K10.1 Compaction stop predicate has no time scope: a pre-run or same-session compaction stops the run at round 0 [A3]
- From: C10.1
- Goal: G1, G3, G4
- Mechanism: the stop test is "the context was compacted" (:114) and "as soon as the conversation has been compacted" (:208), with no "since this run started". In Claude Code the skill is often invoked in a session that already has a history. If that session compacted before the invocation, or was continued from a summary, the predicate is true before round 1. A literal orchestrator stops Phase 1 with zero rounds, labels it "budget" (:115) and reports "Nothing confirmed"; another orchestrator scopes the test to the run and does a full run (G4). Compaction is also the expected stop when payloads fill the context (K03.2). The user's "continue" (:211) then runs in the same session, where the flag never resets, so every resume runs zero rounds; nothing says to resume in a new session. Distinct from K03.3 (no detection in Phases 2–3, a false negative; this is a false positive, and K03.3's fix "check before every role call" inherits the same unscoped predicate), K03.2 (why compaction happens) and K03.6 (zero rounds from carried-over counters: a fresh per-resume budget does not reset this flag).
- Prediction: text: :114 and :208 have no "during this run" qualifier; :211 gives no new-session instruction. Simulation 1: "toutes les causes de cette régression" asked in a session whose context opens with a compaction summary: a literal orchestrator writes the framing, stops at :114 and reports "Nothing confirmed", stop = "budget", 0 rounds. Simulation 2: a run stopped by compaction at round 8, then "continue" in the same session: :114 fires again and COVERAGE reads "resumed from <log>, +0 rounds".
- Locator: SKILL.v1.md:114-115, :208, :211
- Fix idea: at framing, record how many compaction summaries the context already holds and stop only on a new one; after a compaction stop, resume in a new session that reloads state from the run files.

### K10.2 Mid-run user input has no handling rule: framing corrections and new items after rounds have run [A7]
- From: C10.2 (narrowed; the unrelated-request case is merged into K03.4, below)
- Goal: G5, G4, G1
- Mechanism: in Claude Code a message the user types while the orchestrator works is queued and delivered into the running turn between tool calls. The spec accepts corrections only "before phase 1 ends" (:42) and says nothing about the rounds already run under the old reading; the user-supplied item path (USER tag, verification routing, :38) exists only at framing.
  - Framing correction at round 5 ("I meant Q3, not Q2", "leave out the mobile app"): items kept in rounds 1–4 against the old question stay in kept, are never re-judged and reach the report; COVERAGE shows a single framing. The kept list answers two questions (G5, G4). (The rejected side, OFFTOPIC items staying excluded, is K02.3.)
  - New fact or known item mid-run ("we also changed carrier in May"): the orchestrator drops it, adds it untagged so it can reach CONFIRMED unchecked, or reads "you forgot X" as a resume word (:211) and starts a nested resume (reload from the log, renumber) inside the live run.
  Distinct from K07.9 (presence undefined), K03.1 (interrupt with no checkpoint) and K02.3 (rejected items never re-judged).
- Prediction: text: :42 limits corrections to "before phase 1 ends" with no rule for rounds already run; no line covers a new item arriving mid-run. Simulation: EXPLAIN "why is this quote 30% higher"; at round 4 the user writes "the 30% is versus our 2025 quote, not the competitor's". Rounds 5+ follow the new basis; items kept in rounds 1–4 (competitor comparisons) reach the report, and COVERAGE shows one framing.
- Locator: absent; belongs in section 5 next to :208 and :211 (related: :38, :42)
- Fix idea: a mid-run message rule, each message logged: a framing change is recorded and earlier rounds are re-judged or marked "under the previous framing"; a new fact or item goes through the :38 USER path.

### K10.3 Role isolation from run history is prompt-only: roles can read (and grep into) the run folder [A7]
- From: C10.3
- Goal: G2, G5, G4 (also G7)
- Mechanism: freshness (:46, :48, :205) assumes a generator knows the past only through the compact list (:210). In Claude Code role subagents have Read, Glob, Grep and Bash over the whole cwd, and :286 puts the run folder (raw candidates, full verdicts, earlier runs' reports) in that cwd, which is usually the object under audit. No rule limits what a role may open.
  - A generator that wants to avoid duplicates opens the log or earlier round files and reads every past item in full: anchoring on covered regions returns, the compact-list design is bypassed and the role's context swells.
  - In EXPLORE on a repository, a generator's Grep over the project hits log.md and old report.md: it proposes items located in the skill's own log (DUP matching misses them because the locator differs), or takes a previous run's unverified TO SETTLE leads as object content (G5).
  - Whether a role stumbles on the folder depends on its search patterns, so what the "fresh" roles see varies by round (G4).
  Distinct from K07.4 (folder identity: git sweep, resume, collisions), K09.1 (orchestrator-written angle text), K09.5 (persistent judge memory) and K08.5 (injection from the object).
- Prediction: observable in this run: prompts/generator.md lists only the object and exclusions.md as inputs, yet rounds/ (raw candidates and full verdicts of rounds 01–09) sits beside them and every role can read it; the round-10 generator reports opening r07 and r09 verdict files. Simulation: EXPLORE "every security flaw in this repo" run twice in one project; in run 2 a generator's `grep -rn "API_KEY"` hits run 1's log.md, the candidate cites log.md:L, the judge keeps it as new, and the report carries a finding located in the skill's own log.
- Locator: SKILL.v1.md:46, :48, :205, :210, :286 (no visibility rule; belongs in sections 3 and 7)
- Fix idea: keep run folders outside the object's tree and the roles' default search scope; each role prompt names the only run files it may read (generators get a per-round input file holding just the compact list); object globs exclude the run root.

### K10.4 Judge files by content without knowing the round's target angle: fill counts and closure measure different things [A1]
- From: C10.4
- Goal: G1, G4
- Mechanism: the orchestrator targets one angle per round (:117), closes it when the round is empty (:127-128) and schedules the "least-filled" open angle (:117; "least-covered", :174). The judge's inputs (:60, :119) do not include the targeted angle, and it files each kept item by content (:71). Generators drift and angles overlap (K01.5), so a round aimed at X keeps items filed under Y and Z. X's round was not empty, so X stays open and `empty_rounds` resets (:130), but X's fill count stays low, so "least-filled" targets X again and again; Y fills from rounds never aimed at it and is never revisited. Closure loses its meaning too: a round on X that keeps only off-angle items says nothing about X's own region. Which angles get rounds depends on filing habits, not on the yield of the targeted region. Distinct from K01.3 (least-filled ordering starves high-yield angles; its "last-round yield" fix should use on-angle yield), K01.5 (angle list not validated) and K01.7 (angle × part granularity).
- Prediction: observable in this run: prompts/judge.md has no angle input. Round 07, aimed at A7, kept 10 items, 4 filed under A7 (others A1, A3 ×2, A4 ×2, A5); round 09, aimed at A7, kept 7, 2 under A7. A7 stays least-filled (8 kept) and gets a third pass in round 10, while A3 holds 12 items after one targeted round. Text: :60 and :119 omit the angle; :71 files freely; :127-130 act on the targeted angle.
- Locator: SKILL.v1.md:60, :71, :117, :119, :127-130, :174
- Fix idea: pass the targeted angle to the judge, which marks each kept item on-angle or off-angle; closure and fill counts use the on-angle yield of rounds aimed at the angle; off-angle items stay kept with "found from X".

### K10.5 Concurrent verifiers share one working tree, git HEAD, ports and caches: statuses depend on scheduling [A7]
- From: C10.5
- Goal: G5, G4
- Mechanism: Phase 2 runs up to 15 independent checks (:140-142); in Claude Code the natural speed-up is several Agent calls in one message, which run concurrently (and K07.6's fix prescribes parallel groups). Verifiers "run things locally or in a sandbox (tests, scripts on copies)" (:80), but concurrent subagents share one filesystem and cwd, and EXPLAIN on code invites checks that mutate shared state: `git stash`, `git checkout <commit>` or `git bisect` to test "introduced in commit X"; test suites that write build directories or caches, use a fixed-name test database or bind a fixed port. One verifier's checkout changes the files another is reading (it cites lines from the wrong revision); two test runs collide on a port or database and fail; a shared "copy" path is overwritten mid-check. Statuses (confirmed, refuted, tool failure) then depend on scheduling, not evidence, and a verifier interrupted mid-bisect leaves the user's tree on another commit. Distinct from K07.6 (whether and how to parallelise) and K07.2 (object drift over time; one snapshot shared by concurrent verifiers still interferes).
- Prediction: text: :80 requires no per-check isolation, no line addresses concurrent checks, none forbids moving HEAD in the shared tree. Simulation: EXPLAIN "why does test_checkout fail since last week", five verifiers in one message: V1 runs `git checkout abc123`; V3, reading src/cart.py at that moment, cites abc123's lines as current; V2 and V4 both run pytest on a fixed test.db, one ends "not verified (tool failure)" on "database is locked"; the same five checks run serially give different statuses.
- Locator: SKILL.v1.md:78-80, :140-142 (isolation rule absent; belongs in the Verifier section)
- Fix idea: every verifier that executes anything gets its own worktree or temporary copy (path logged) and never moves HEAD in the shared tree; checks needing a fixed port or database run serially; K07.6's parallel groups only under this isolation.

### K10.6 The served model can change mid-run (platform fallback), undetected and unrecorded [A4]
- From: C10.6
- Goal: G4, G1
- Mechanism: a default run spawns about 65–80 subagents over hours (K07.10). In Claude Code the model that serves a call is not always the configured one: turn-scoped fallbacks happen on overload or unavailability, and some plan settings switch from the top model to a smaller one past a usage threshold. The spec neither detects nor records this (:48 names no model; COVERAGE and the log have no model field). After a switch, generators on the smaller model return fewer and shallower items, so rounds come back empty, angles close and "saturation" is declared on degraded output; the judge's strictness changes between rounds of one run. One run is inconsistent with itself, and two runs on the same input differ by when the switch happened. Distinct from K04.2 (the orchestrator's choice of agent type and model is unpinned): pinning does not prevent a platform fallback, and recording the configured model does not reveal the served one.
- Prediction: text: no line mentions a served model, a fallback or a model change; COVERAGE (:237-241) has no model field. Observable in this environment: the remote-session tool descriptions document "model_fallback" notices and a `last_served_model` that "reflects turn-scoped fallbacks (overload or unavailable)". Simulation: on a usage-capped plan the model falls back at round 13; rounds 13–14 come back empty and stop = "saturation"; replaying rounds 13–14 on the original model keeps new items.
- Locator: absent; belongs at SKILL.v1.md:48 (role spawning) and :237-241 (COVERAGE); related: :129-134
- Fix idea: record the served model per role call where the surface exposes it (else any fallback notice); empty rounds produced on a fallback model do not count toward closure or saturation and are rerun; COVERAGE lists any model change.

### K10.7 Recursion state unscoped: sub-investigations inherit the parent's angles and statuses; log rounds carry no investigation key [A7]
- From: C10.7
- Goal: G1, G4 (also G2, G3)
- Mechanism: investigate() makes only kept, rejected, `empty_rounds` and `failed_in_a_row` local (:111-112). The angle list and statuses come from framing (:40), which exists only for the top-level question; "Why c" (:148) gets no framing step: no angle list, no mandatory "the observation is wrong" first angle, no parts, no evidence list.
  - Read literally, the sub-investigation reuses the parent's angles with their statuses: every angle "has had at least one round" (:129), so its first empty round already counts toward saturation, and if the parent closed every angle, :117/:131-133 fire at round 1 (new-angle call or saturation) and sub-causes are cut short.
  - Read loosely, each orchestrator invents sub-angles its own way (G4).
  - On disk, rounds are appended under the loop-local number (:113, :126) with no investigation key, so the log holds several "round 1"; resume (:211) cannot tell which level an item or a closed angle belongs to, and COVERAGE's per-sub-investigation rows (:240) and the :280 count check have no source.
  Distinct from K02.2 (sub-investigation exclusion lists), K03.8 (round budget split between branches), K07.5 (where recursion runs) and K03.1 (no phase markers or checkpoint).
- Prediction: text: :111-112 make no angle state local, no framing step precedes :148, :126 logs no investigation key. Dry run: EXPLAIN where depth 0 closes all 6 angles by round 10 and confirms 3 non-actionable causes; "Why c1" starts with 6 closed angles and stops at round 1 on saturation with 0 sub-causes (or calls the new-angle generator with the parent's angles excluded). On resume, log.md shows "round 1" three times and reloaded angle statuses mix levels.
- Locator: SKILL.v1.md:40, :111-113, :117, :126, :129-134, :148, :211, :240, :280
- Fix idea: each investigate() runs a short framing of its own (its own angle list, starting with "the observation is wrong", its own statuses); every log entry carries an investigation path (e.g. 0/2/1) and a global round number.

## Merges into earlier items
- DUP(K03.4) detail from C10.2: an unrelated user message typed mid-run ("by the way, how do I squash these commits?") is delivered into the live turn; the orchestrator answers it with a toolless message, the turn ends and the run is abandoned with no report (log stops at round n, no report.md). K03.4's rule must cover replies to user messages mid-run: answer in one line and make the next tool call in the same response, or defer the answer until after the report.

## Rejected
- (none)

## New angles
- (none)
