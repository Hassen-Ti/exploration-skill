# Round 03 — angle A3 — candidates

## C03.1 Nothing persisted after Phase 1 rounds: interrupt or crash leaves no report
- Goal: G3 (also G5)
- Mechanism:
  - **report.md exists only at the very end.** It is written in PHASE 4 (:154). The log holds only Phase 1 rounds: angle, object part, candidates and verdicts (:126, :286). Nothing on disk records verification statuses, evidence locators, `verifications_used`, `total_rounds`, the phase reached or the position in the recursion.
  - **An interrupt or crash gives the model no step to react.** In Claude Code, an Esc interrupt, an API error, a closed terminal or an ended session stops the turn at once. The model never gets the step that :208 assumes ("report from the current state with 'interrupted (PHASE k)'"). So the run ends with no report, and every completed verification is lost.
  - **Resume cannot label or recover the stop.** :211 asks for "previous run interrupted (PHASE k, round n)", but the log has no phase markers, so PHASE k cannot be read from it. Phase 2 work has to be redone from zero.
  - This differs from K02.9, which covers the exclusion list only. Here the loss is the verification results, the counters and the report itself.
- Prediction:
  - Text: no line writes report.md or any verification result before PHASE 4 (:154, :286).
  - Simulation: end the session after verification 7 of 15. The run folder holds log.md with rounds only and no report.md. Nothing shows that 7 items were verified or that PHASE 2 was reached. "continue" verifies those 7 items again.
- Locator: SKILL.v1.md:126, :154, :208, :211, :286
- Fix idea: after every round and every verification, rewrite a provisional report.md (stop = "in progress (PHASE k)") and append the statuses and counters to the log.

## C03.2 Round counts don't bound orchestrator context; payloads pass through it repeatedly
- Goal: G3, G7
- Mechanism:
  - **Every payload goes through the orchestrator's context.** In Claude Code, each subagent prompt is part of the orchestrator's context, and so is each subagent result. The spec pastes the object between delimiters into every role prompt (:51, :54). The judge gets the whole kept list, the rejected list with reasons and the batch every round (:60). The orchestrator also appends the raw candidates and verdicts to log.md (:126, :286).
  - **The cost of a round grows as the run goes on.** One round puts the object, the candidates (twice) and the verdicts into the orchestrator's context, plus a judge input that grows each round, plus the log write. Over a run the total grows roughly quadratically.
  - **The proxy is not calibrated.** The only context safeguard is a round count (24 of 30), justified by "The model cannot measure its own context, so use these counts" (:208). That count says nothing about object size or list growth, so compaction, not budget, becomes the real stop. Single-agent mode keeps the same 30/15 caps with every role in one context (:39, :49).
- Prediction:
  - Measurements in this run: one round's candidates plus verdicts are 23.4 KB (r01) and 30.4 KB (r02), so about 6–8k tokens. The object is 24 KB, about 6k tokens.
  - Under :51/:60/:126, one round therefore costs about 20–25k orchestrator tokens. A 200k window compacts around round 8, long before round 24.
  - This run's orchestrator already had to bypass :51 to afford the run: log.md:20, deviation (a), "les sous-agents lisent l'objet par chemin de fichier … pour économiser des tokens".
- Locator: SKILL.v1.md:39, :49, :51, :54, :60, :126, :208
- Fix idea: pass the object, the lists and the outputs as file paths that subagents read and write; the orchestrator handles only IDs, verdict codes and counters.

## C03.3 Compaction checked only before Phase 1 rounds; later phases run on summary
- Goal: G3, G5 (also G4)
- Mechanism:
  - **Only one place tests for compaction.** That is the top of a Phase 1 round (:114). The Phase 3 recursion test (:147) has no compaction condition. Phase 2 (15 verifier reports with verbatim quotes and locators) and Phase 3 (whole sub-investigations) are where the context peaks, yet nothing detects a compaction there.
  - **After a compaction the state is not rebuilt.** Nothing says to reload it from disk. The rest of the verifications, the reconcile step and the writer work from the compaction summary, in which exact predictions, locators, counters and the recursion position are paraphrased or dropped.
  - **The stop label hides the cause.** A compaction stop is labelled "budget" (:115), exactly like using up 24 rounds. COVERAGE cannot tell "cut by context at round 4" from "spent the whole budget", and a resume cannot tell whether budget remains.
- Prediction:
  - Text: :147 has no "or compacted"; :115 maps compaction to "budget".
  - Simulation: compaction after verification 9. The last 6 verifier calls receive items rebuilt from the summary (wording no longer matches the log). The re-check at :278 then downgrades items whose paraphrased locators do not match. COVERAGE reports stop="budget" with far fewer than 24 rounds.
- Locator: SKILL.v1.md:114-115, :147, :208, :278
- Fix idea: check for compaction before every role call in every phase; after one, rebuild the state only from the run files and log stop = "context (PHASE k)".

## C03.4 Nothing stops the turn ending before the report; mandated messages invite it
- Goal: G3, G7
- Mechanism:
  - **A message with no tool call ends the turn.** In Claude Code, the run then stays suspended until the user writes again.
  - **The spec requires such messages mid-run.** It asks for a framing message "and continue without waiting" (:42) and a one-line update after Phase 1 (:213). Taking "any correction they make before phase 1 ends" (:42) assumes the user can write while the turn runs.
  - **No rule or packaging keeps the turn alive.** No rule says "never end the turn before report.md exists", and plugin.v1.json ships no hook that blocks a premature stop. In long tool loops, models also tend to stop and ask "shall I continue?". :206 forbids waiting for new angles only.
  - The result: a run that stops after framing or after Phase 1 ends with no report, and a user who is away never sees one.
- Prediction:
  - Text: no line forbids ending the turn before PHASE 4; plugin.v1.json contains only name and description.
  - Simulation with the user present: the first assistant message is the framing with no tool call, and no round runs until the user replies. If they never reply, log.md has a framing and no rounds.
- Locator: SKILL.v1.md:42, :206, :213; plugin.v1.json (no hooks)
- Fix idea: rule "any message to the user mid-run is followed by the next tool call in the same response; never end the turn before report.md exists", plus an optional Stop hook that checks for report.md.

## C03.5 No role-call timeout: a blocked or runaway subagent freezes the run
- Goal: G3, G7
- Mechanism:
  - **"Times out" can never fire.** :207 retries a role call that "times out", but the spec sets no time limit and no tool-call limit for any role. A foreground subagent call in Claude Code has none by default. :78 gives "each check a time limit" with no value, and only for checks inside the verifier.
  - **Two cases follow:**
    - **Blocked:** a verifier or generator hits a permission prompt (Bash to run tests, WebFetch on a new domain, Write for the log) and waits for a human. The spec plans for an absent user (:33, :35), so the whole run freezes and never reaches a report.
    - **Runaway:** nothing caps the number of tool calls in one verification (reruns, crawling, repeated test suites). Cost and time per verification are unbounded, times 15, and the rounds/verifications budget (:39) cannot see it.
- Prediction:
  - Text: no duration, token or tool-call limit appears in :39, :78 or :207.
  - Simulation in default permission mode with the user away: the first verifier that runs `pytest` sits on the approval prompt indefinitely. log.md stops after the last Phase 1 round, and report.md never appears.
- Locator: SKILL.v1.md:33, :35, :39, :78, :207
- Fix idea: at framing, settle tool permissions (pre-approve, or restrict unattended roles to tools that need no prompt), and give each role a wall-clock and tool-call cap; an overrun counts as FAILED.

## C03.6 Resume has no budget: zero new rounds or uncapped re-spending
- Goal: G3, G4
- Mechanism:
  - **The spec never says how much budget a resumed run gets.** Resume (:211) says to "continue the round numbering" and that "dig into X" runs investigate(X), "even beyond max_depth". `total_rounds` and `verifications_used` are global (:105-106, :209), but the spec never says whether they reset on resume. `verifications_used` is not even in the log (:286), so it cannot be restored.
  - **Reading A, counters carried over:** a run that stopped on budget at 24 has investigate(X) leave Phase 1 at :114 before any round, and Phase 2 has 0 verifications left. "dig into X" returns "+0 rounds".
  - **Reading A in EXPLORE:** continuing the numbering at round 11 in `for round from 1 to max_rounds` runs zero rounds.
  - **Reading B, counters reset:** every "encore" gets a fresh 30 rounds and 15 verifications, so the "one global budget" (:209) has no ceiling across resumes.
  - Two orchestrators can pick different readings, which gives different results.
- Prediction: dry run. An EXPLAIN run stops with stop="budget", total_rounds=24 and verifications_used=15. Under the pseudocode as written, the user's explicit "dig into X" produces a report with "+0 rounds" and nothing verified.
- Locator: SKILL.v1.md:105-106, :113-116, :209, :211, :286
- Fix idea: define a per-resume budget (e.g. max_rounds new rounds and 5 verifications), record it and the counters in the log, and report it in COVERAGE.

## C03.7 Depth-0 verification spends the global cap; sub-causes never verifiable, depth 2 unreachable
- Goal: G5, G1
- Mechanism:
  - **Depth 0 spends the whole cap first.** Phase 2 at depth 0 runs before Phase 3. It verifies "kept + USER items … while verifications_used < 15" (:140), so any run with 15 or more kept items spends the whole global cap there (:106, :209). Ten rounds easily reach that: round 1 of this run alone kept 10 items.
  - **Every sub-investigation is then unverifiable.** The Phase 2 of each sub-investigation has 0 verifications left, so every sub-cause becomes "not verified (budget)" (:143). Depth-1 Phase 3 deepens only *confirmed* causes (:146), so it never recurses and max_depth=2 (:39) can never be reached.
  - **The sub-investigation rounds produce only unverified leads.** Up to 14 rounds go into sub-investigations whose results all land in TO SETTLE. Meanwhile low-ranked depth-0 items (#4–#15) were verified ahead of the sub-causes of the top 3, which are the point of EXPLAIN.
- Prediction: dry run. EXPLAIN with 16 kept items at depth 0: Phase 2 uses 15 verifications. Phase 3 opens 3 sub-investigations whose Phase 2 loops run 0 times. Every sub-cause is "not verified (budget)", no depth-2 call ever happens, and the CONFIRMED tree has no confirmed sub-cause.
- Locator: SKILL.v1.md:39, :106, :140-143, :146-148, :209
- Fix idea: reserve part of the verification cap for sub-causes (e.g. 9 for depth 0, 6 for deeper levels), and verify depth 0 by rank, top first.

## C03.8 Depth-first recursion lets the first branch eat its siblings' rounds
- Goal: G1, G4
- Mechanism:
  - **Rounds are spent depth-first, in call order.** Phase 3 calls investigate() on the top 3 causes one after the other (:146-148), and each call runs its own full Phase 1 (up to `max_rounds` = 10) and its own Phase 3 before returning. The shared counter (:106, :114) is therefore spent in call order, not split across the branches.
  - **The arithmetic:** depth 0 uses 10 rounds. Cause #1's sub-investigation takes 10 (total 20). Then either its own depth-2 child or cause #2 gets the last 4 (24), and the rest get "not deepened (budget)" (:149).
  - **Which cause gets deepened is arbitrary.** It depends on recursion order and on how "weight" ties are broken, not on need. Two runs with the same causes ranked differently deepen different causes.
  - This differs from K01.10, which covers causes beyond the top 3. This item concerns the top 3 themselves.
- Prediction: dry run. EXPLAIN with 3 confirmed, non-actionable causes and verifications left. COVERAGE shows sub-investigation 1 with 10 rounds, the next call with 4 rounds and stop="budget", and the third "not deepened (budget)".
- Locator: SKILL.v1.md:106, :114, :146-149
- Fix idea: before recursing, split the remaining rounds evenly across the selected causes (breadth-first), each sub-investigation capped at its share.

## C03.9 Partial role outputs unchecked: missing verdicts vanish, truncated items become rejections
- Goal: G1, G3
- Mechanism:
  - **No completeness check exists.** :207 handles errors, "malformed output" (undefined) and overflow ("more than 10 … keep the first 10"). Nothing checks that every candidate got exactly one verdict, or that a candidate has all its fields. Candidates have no IDs to match against.
  - **Missing verdicts vanish.** A judge answer that covers 8 of 10 candidates is well-formed, so it is not retried. The 2 skipped candidates are neither kept, nor rejected, nor "unjudged", and they never enter the exclusion list. If the 8 judged items are all DUP, the round counts as empty (:157) and closes the angle.
  - **Truncated items become rejections.** A generator answer cut mid-item (output limit, early stop) yields an item with no prediction. It is judged NOTEST and enters the rejected list: an artifact of the failure is excluded as filler.
- Prediction:
  - Text: no line requires verdict count = candidate count or per-candidate IDs.
  - Dry run: 10 candidates, 8 verdicts (all DUP). By :157 the round is empty and the angle closes. The 2 skipped candidates appear in no list, no report section and no COVERAGE failure line.
- Locator: SKILL.v1.md:119, :157, :207
- Fix idea: number candidates; require one verdict per ID; a missing verdict or a truncated item counts as a partial failure (re-judge or "unjudged"), never as empty or NOTEST.

## C03.10 Failure policy covers only Phase-1 round calls; other failures pass as results
- Goal: G3, G5
- Mechanism:
  - **The policy has a narrow scope.** Retry, FAILED and the 2-in-a-row stop are defined for "either call" of a Phase 1 round (:120-123). The vocabulary "failed (PHASE k)" (:207-208) implies other phases, but nothing ever sets it for k ≠ 1. Every other call has no failure branch:
    - **New-angle generator** (:132-133, :188-189): an error or empty output reads as "none", so stop = "saturation". This is the silent failure that looks like "nothing more to find", which :10 forbids.
    - **Verifier** (:140-143): a failed call still increments `verifications_used`, so one transient error permanently uses up that item's check. With a systemic failure (Bash denied in headless mode, sandbox missing, network outage), all 15 checks fail one after another, 30 calls with retries, and the stop reason stays "saturation" or "budget".
    - **Locator re-check** (:278): a re-open that fails (URL down, the verifier's temp copy gone, permission denied) has no branch of its own, so it becomes "evidence not found on re-check". A correct confirmed item is downgraded because of a tool failure.
    - **Phases 2 and 3 after stop = "failed (PHASE 1)"** still spawn verifiers and sub-investigations into the same outage.
- Prediction:
  - Text: :120 covers only the round's generator and judge, :133 maps "none" straight to saturation, and :278 has no failure branch.
  - Simulation: headless run where Bash is auto-denied. All 15 verifications return "not verified (tool failure)" after 30 calls, and COVERAGE still says stop="saturation".
- Locator: SKILL.v1.md:10, :120-123, :132-133, :140-143, :188-189, :207-208, :278
- Fix idea: one policy for every call (retry once, then FAILED; a failed check does not use up the cap; 2 consecutive failures in any phase → report with "failed (PHASE k)"; a failed re-check → "re-check failed", not "not found").
