# Round 10 — angle A7 — candidates

## C10.1 Compaction stop predicate unscoped: pre-run or resumed compaction stops at round 1
- Goal: G1, G3, G4
- Mechanism: the stop test is "the context was compacted" (:114) and "as soon as the conversation has been compacted" (:208). Neither line says "since this run started". In Claude Code the skill is usually invoked in a session that already has a history, typically after a long debugging exchange in EXPLAIN. A session that compacted before the invocation, or a session continued from a summary ("This session is being continued from a previous conversation…"), meets the predicate before round 1.
  - A literal orchestrator stops Phase 1 with zero rounds, labelled "budget" (:115), and reports "Nothing confirmed". Another orchestrator scopes the test to the run. The same request gives an empty run or a full run depending on the reading (G4).
  - Compaction is also the designed stop when payloads fill the context (K03.2). The user's "continue" (:211) then runs in the same session, where the predicate is still true, so every resume runs zero rounds. A fresh per-resume budget (K03.6's fix) does not help, because the flag never resets within the session. Nothing says to resume in a new session.
  Distinct from K03.3 (no detection in Phases 2–3, a false negative; here the detection is a false positive), K03.2 (why compaction happens) and K03.6 (counters carried over).
- Prediction: text: :114 and :208 have no "during this run" qualifier, and :211 gives no instruction to resume in a new session. Simulation 1: "toutes les causes de cette régression", asked in a session whose context opens with a compaction summary. A literal orchestrator writes the framing, stops at the :114 check and verifies nothing. The report says "Nothing confirmed" with stop = "budget" and 0 rounds. Simulation 2: a run is stopped by compaction at round 8 and the user types "continue" in the same session. :114 fires again, and COVERAGE reads "resumed from <log>, +0 rounds".
- Locator: SKILL.v1.md:114-115, :208, :211
- Fix idea: at framing, record how many compaction summaries the context already holds, and stop only on a new one. After a compaction stop, resume in a new session that reloads the state from the run files.

## C10.2 Mid-run user messages have no handling rule: corrections, new items, unrelated asks
- Goal: G3, G4, G5 (also G1)
- Mechanism: in Claude Code the user can type while the orchestrator works. The message is queued and delivered into the running turn between tool calls. The spec covers only three cases: corrections "before phase 1 ends" (:42), with nothing on the rounds already run under the old reading; a stop (:208); and resume words (:211), which are meant for after a report. Everything else is improvised:
  - **Framing correction at round 5** ("I meant Q3, not Q2"; "leave out the mobile app"): rounds 1–4 were generated and judged against the old question. Their kept and rejected items stay, nothing is re-judged, and COVERAGE shows a single framing. The kept list ends up answering two questions (G5, G4), and items rejected as OFFTOPIC under the old reading stay excluded (G1).
  - **New fact or known item** ("we also changed carrier in May"): the user-supplied path of :38 (USER tag, verification routing) exists only at framing. The orchestrator drops the item, adds it untagged so that it can reach CONFIRMED unchecked, or reads "you forgot X" as a resume (:211) and starts a nested resume (reload from the log, renumber) inside the live run.
  - **Unrelated request** ("by the way, how do I squash these commits?"): the orchestrator answers it. The answer is a message with no tool call, so the turn ends and the run is abandoned with no report (G3).
  Distinct from K07.9 (presence undefined), K03.4 (status messages the spec itself requires) and K03.1 (interrupt with no checkpoint): here input arrives during a live run and no rule handles it.
- Prediction: text: :42 limits corrections to "before phase 1 ends" and says nothing about rounds already run. No line covers a new item or an unrelated request during the run. Simulation 1: EXPLAIN "why is this quote 30% higher". At round 4 the user writes "the 30% is versus our 2025 quote, not the competitor's". Rounds 5 and later follow the new basis. Items kept in rounds 1–4 (competitor comparisons) stay in kept and reach the report, and COVERAGE shows one framing. Simulation 2: at round 6 the user asks an unrelated git question. The orchestrator answers and the turn ends; log.md stops at round 6, with no report.md.
- Locator: absent; belongs in section 5 next to :208 and :211 (related: :38, :42)
- Fix idea: add a mid-run message rule and log every such message.
  - Framing change: record it, then re-judge earlier rounds or mark them "under the previous framing".
  - New fact or item: route it through :38 as a USER item.
  - Unrelated request: answer in one line and make the next tool call in the same response, or keep it for after the report.

## C10.3 Roles can read the run folder: freshness is prompt-only, history leaks
- Goal: G2, G4, G5 (also G7)
- Mechanism: freshness (:46, :48, :205) is the skill's guard against anchoring: the generator knows the past only through the compact list (:210). But in Claude Code role subagents have file tools (Read, Glob, Grep, Bash) over the whole cwd. :286 puts the run folder, with raw candidates, verdicts and earlier runs' reports, in that cwd, which is usually also the object under audit. Nothing limits what a role may open. As a result:
  - A generator that wants to avoid duplicates opens log.md or earlier round files and reads every past item in full. Anchoring on covered regions comes back, the compact-list design (:210) is bypassed, and the role's context swells.
  - In EXPLORE on a repository, a generator's Grep over the project hits log.md and old report.md files. It proposes items whose locator points at quotes in the log; DUP matching misses them because the locator differs. Or it takes a previous run's unverified TO SETTLE leads as object content (G5).
  - Whether a role stumbles on the folder depends on its search patterns, so what the "fresh" roles see varies from round to round (G4).
  Distinct from K07.4 (folder location: git sweep, resume, collisions), K09.5 (the judge's own memory), K09.1 (angle text) and K08.5 (injection from the object).
- Prediction: observable in this run: prompts/generator.md lists only the object and exclusions.md as inputs, yet rounds/ (raw candidates and full verdicts of rounds 01–09) sits in the same folder and every role can read it. This round's generator opened rounds/r07-verdicts.md and r09-verdicts.md, which are outside its input list. The judge's visibility was improvised the other way: prompts/judge.md, item 3, hands it every earlier verdict file in full. Simulation: EXPLORE "every security flaw in this repo" is run twice in the same project. In the second run, a generator's `grep -rn "API_KEY"` returns hits in run 1's exclusion-…/log.md. The candidate cites log.md:L, the judge keeps it as new, and the report carries a finding located in the skill's own log.
- Locator: SKILL.v1.md:46, :48, :205, :210, :286 (no visibility rule; belongs in sections 3 and 7)
- Fix idea:
  - Keep run folders outside the object's tree and outside the roles' default search scope.
  - Each role prompt names the only run files it may read; generators get a per-round input file that holds just the compact list.
  - Object globs exclude the run root.

## C10.4 Judge never given the round's angle: filing and scheduling diverge
- Goal: G1, G4
- Mechanism: the orchestrator targets one angle per round (:117), closes it when the round is empty (:127-128) and schedules the "least-filled" open angle next (:117; "least-covered" in COMPLETE, :174). The judge's inputs (:60, :119) do not include the round's angle, yet the judge "files each kept item under an angle" (:71), by content. Generators drift and angles overlap (K01.5), so a round aimed at X can keep items that the judge files under Y and Z. Two counts then disagree:
  - X's round was not empty, so X stays open and `empty_rounds` resets (:130). X's fill count stays low, though, so "least-filled" targets X again and again.
  - Y's fill count grows from rounds never aimed at it, so Y looks well covered and is never revisited.
  Which angles get rounds thus depends on the judge's filing habits, not on the yield of the targeted region. Closure also loses its meaning: X closes only when a round on it yields nothing anywhere, and a round on X that keeps only off-angle items says nothing about X's own region. Distinct from K01.3 (least-filled starves high-yield angles: an ordering rule), K01.5 (angle list not validated) and K01.7 (angle × part granularity).
- Prediction: observable in this run: prompts/judge.md has no angle input. Round 07, aimed at A7, kept 10 items, of which 4 were filed under A7 (the others under A1, A3 ×2, A4 ×2 and A5). Round 09, aimed at A7, kept 7, of which 2 were filed under A7. A7 therefore stays least-filled (8 kept) and gets a third pass in round 10, per this call. A3, by contrast, holds 12 items after a single targeted round. Text: :60 and :119 omit the angle, :71 lets the judge file freely, and :127-130 act on the targeted angle.
- Locator: SKILL.v1.md:60, :71, :117, :119, :127-130, :174
- Fix idea: pass the targeted angle to the judge, which marks each kept item on-angle or off-angle. Closure and fill counts use the on-angle yield of rounds aimed at the angle. Off-angle items are still kept, with a note "found from X".

## C10.5 Parallel verifiers share one working tree, git HEAD, ports and caches
- Goal: G5, G4
- Mechanism: Phase 2 runs up to 15 independent checks (:140-142). In Claude Code the natural speed-up is several Agent calls in one message, which run concurrently (K07.6's fix even prescribes parallel groups). Verifiers "run things locally or in a sandbox (tests, scripts on copies)" (:80), but concurrent subagents share one filesystem and one cwd. EXPLAIN on code invites checks that change shared state: `git stash`, `git checkout <commit>` or `git bisect` to test "introduced in commit X", or test suites that write build directories and caches, use a fixed-name SQLite test database or bind a fixed port. Run concurrently:
  - one verifier's checkout changes the files another verifier is reading, so the second cites lines from the wrong revision;
  - two test runs collide on a port or database and fail;
  - a shared "copy" path is overwritten in the middle of a check.
  The statuses (confirmed, refuted, tool failure) then depend on scheduling, not on the evidence. A verifier interrupted mid-bisect leaves the user's tree on another commit. Distinct from K07.6 (whether and how to parallelise: batch anchoring, a failed batch call) and K07.2 (object drift over time, snapshot): one snapshot shared by concurrent verifiers still interferes.
- Prediction: text: :80 requires no per-check isolation, no line addresses concurrent checks, and none forbids git operations that move HEAD in the shared tree. Simulation: EXPLAIN "why does test_checkout fail since last week". Five verifiers are launched in one message.
  - V1 runs `git checkout abc123` to test "regression from commit abc123". V3, reading src/cart.py at that moment, cites lines of abc123 as the current code.
  - V2 and V4 both run `pytest` against a fixed `test.db`; one fails with "database is locked" and ends "not verified (tool failure)".
  - The same five checks run serially give different statuses.
- Locator: SKILL.v1.md:78-80, :140-142 (isolation rule absent; belongs in the Verifier section)
- Fix idea: every verifier that executes anything gets its own worktree or temporary copy, with the path logged, and never moves HEAD in the shared tree. Checks that need a fixed port or database run serially.

## C10.6 Silent model fallback mid-run: rounds judged by different, unrecorded models
- Goal: G4, G1
- Mechanism: a default run spawns about 65–80 subagents over several hours (K07.10). In Claude Code the model that serves a call is not always the one configured. Fallbacks happen per turn on overload or unavailability, and some plan settings switch from the top model to a smaller one after a usage threshold. The spec neither detects nor records this: :48 spawns roles without naming a model, and neither COVERAGE nor the log has a model field. After a switch:
  - generators on the smaller model return fewer and shallower items, so rounds come back empty, angles close, and "saturation" is declared on degraded output;
  - the judge's strictness changes between rounds of the same run, so an item kept early would be rejected late, or the reverse.
  One run is then inconsistent with itself, and two runs on the same input differ by when the switch happened. Distinct from K04.2 (the orchestrator's choice of agent type and model is unpinned): pinning does not prevent a platform fallback, and the configured model is not the served one.
- Prediction: text: no line mentions a served model, a fallback or a model change, and COVERAGE (:237-241) has no model field. Observable in this environment: the remote-session tools document "model_fallback" notices and a `last_served_model` that "reflects turn-scoped fallbacks (overload or unavailable)". Simulation: a run on a usage-capped plan whose model setting falls back to a smaller model after a usage threshold. The switch comes at round 13, rounds 13–14 come back empty, and stop = "saturation". Replaying rounds 13–14 on the original model keeps new items.
- Locator: absent; belongs at SKILL.v1.md:48 (role spawning) and :237-241 (COVERAGE); related: :129-134
- Fix idea: record the served model for each role call where the surface exposes it, and any fallback notice otherwise. Empty rounds produced on a fallback model do not count toward closure or saturation and are run again. COVERAGE lists any model change.

## C10.7 Recursion state unscoped: sub-investigations inherit parent angles; log rounds unkeyed
- Goal: G1, G4 (also G2, G3)
- Mechanism: investigate() declares only kept, rejected, `empty_rounds` and `failed_in_a_row` as local (:111-112). The angle list and the angle statuses (tried, open, closed) come from framing (:40), which exists only for the top-level question. "Why c" (:148) gets no framing step: no angle list, no mandatory "the observation is wrong" first angle (:40), no parts and no evidence list.
  - **Read literally**, the sub-investigation reuses the parent's angles with their statuses. Every angle "has had at least one round" from round 1 (:129), so its first empty round already counts toward saturation. If the parent closed every angle, :131-133 fires at round 1: a new-angle call, or saturation, and the sub-causes are cut short.
  - **Read loosely**, each orchestrator invents sub-angles its own way (G4).
  - **On disk**, rounds are appended under the loop-local number (:113, :126) with no investigation key, so the log holds several "round 1" entries. Resume (:211: reload "kept, rejected, decisions and angle statuses from the run's log", "continue the round numbering") cannot tell which level an item or a closed angle belongs to. COVERAGE's "sub-investigations: rounds + stop reason each" (:240) and the count check at :280 have no source.
  Distinct from K02.2 (sub-investigation exclusion lists), K03.8 (budget split between branches), K07.5 (where recursion runs) and K03.1 (no phase markers).
- Prediction: text: :111-112 make no angle state local, no framing step precedes :148, and :126 logs no investigation key. Dry run: EXPLAIN in which depth 0 closes all 6 angles by round 10 and confirms 3 non-actionable causes. "Why c1" starts with 6 closed angles, so :131 fires at round 1: the new-angle generator is called with the parent's angle names excluded, or the sub-investigation stops on saturation with 0 sub-causes. On resume, log.md shows "round 1" three times, and the reloaded angle statuses mix the levels.
- Locator: SKILL.v1.md:40, :111-113, :126, :129-134, :148, :211, :240, :280
- Fix idea: each investigate() runs a short framing of its own: its own angle list, starting with "the observation is wrong", and its own statuses. Every log entry carries an investigation path (e.g. 0/2/1) and a global round number.
