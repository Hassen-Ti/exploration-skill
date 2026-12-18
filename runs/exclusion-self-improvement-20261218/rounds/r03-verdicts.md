# Round 03 — verdicts

## Kept

### K03.1 No checkpoint after Phase 1: an interrupt or ended session leaves no report and loses every verification [A3]
- From: C03.1
- Goal: G3 (also G5)
- Mechanism: report.md is written only in PHASE 4 (:154); the log holds only Phase 1 rounds (:126, :286). Verification statuses, evidence locators, `verifications_used`, `total_rounds`, the phase reached and the recursion position live only in the orchestrator's context. In Claude Code an Esc interrupt, API error, closed terminal or ended session stops the turn at once, so the step :208 assumes ("report from the current state with 'interrupted (PHASE k)'") never runs when the session itself is gone. Resume cannot recover the stop either: :211 wants "previous run interrupted (PHASE k, round n)", but the log carries no phase markers. Distinct from K02.9 (exclusion state only): here the lost state is the verification results, the counters and the report itself.
- Prediction: text: no line writes report.md or any verification result before PHASE 4 (:154, :286). Simulation: end the session after verification 7 of 15 → the run folder holds log.md with rounds only and no report.md; nothing shows PHASE 2 was reached; "continue" verifies the same 7 items again.
- Locator: SKILL.v1.md:126, :154, :208, :211, :286
- Fix idea: after every round and every verification, rewrite a provisional report.md (stop = "in progress (PHASE k)") and append statuses, locators and counters to the log.

### K03.2 Every payload transits the orchestrator's context; the round-count proxy is uncalibrated, so compaction becomes the real stop [A7]
- From: C03.2
- Goal: G3, G7
- Mechanism: in Claude Code each subagent prompt and each subagent result sits in the orchestrator's context. The spec pastes the object into every role prompt (:51, :54), sends the judge the whole kept list, rejected list with reasons and batch every round (:60), and has the orchestrator write raw candidates and verdicts to log.md (:126, :286). One round thus loads the object twice, the candidates two to three times, the verdicts and a judge input that grows each round. The only context safeguard is a round count (24 of 30, :208) that ignores object size and list growth; single-agent mode keeps the same caps with every role in one context (:39, :49). Distinct from K02.8 (lossy compaction of the exclusion list for generators and judge): this is orchestrator-side context cost and the stop it triggers.
- Prediction: this run's files: r01 candidates + verdicts = 23.4 KB, r02 = 30.4 KB (about 6–8k tokens per round); object 24 KB (about 6k tokens). Under :51/:60/:126 a round costs about 20–25k orchestrator tokens, so a 200k window compacts around round 8, far before round 24. This run already bypassed :51 for that reason (log.md, framing, deviation (a)).
- Locator: SKILL.v1.md:39, :49, :51, :54, :60, :126, :208
- Fix idea: subagents read the object and lists from file paths and write their outputs to files; the orchestrator handles only IDs, verdict codes and counters.

### K03.3 Compaction is detected only before Phase 1 rounds; Phases 2–3 continue on the summary, and the stop is labelled "budget" [A3]
- From: C03.3
- Goal: G3, G5 (also G4)
- Mechanism: the only compaction test is at the top of a Phase 1 round (:114). The Phase 3 recursion test (:147) has none, and Phase 2 has none, although that is where context peaks (15 verifier reports with verbatim quotes, whole sub-investigations). No rule says to rebuild state from disk after a compaction, so the remaining verifications, the reconcile step and the writer work from a summary in which predictions, locators, counters and recursion position are paraphrased or dropped. A compaction stop is mapped to "budget" (:115), so COVERAGE and a later resume cannot tell "cut by context at round 4" from "spent the budget". Builds on K03.1 (rebuilding needs persisted state) but is a distinct gap: detection and handling of a mid-run compaction.
- Prediction: text: :147 has no "or compacted"; :115 maps compaction to "budget". Simulation: compaction after verification 9 → the last 6 verifier calls receive items rebuilt from the summary, wording no longer matching the log; the :278 re-check downgrades items whose paraphrased locators do not match; COVERAGE shows stop="budget" with far fewer than 24 rounds.
- Locator: SKILL.v1.md:114-115, :147, :208, :278
- Fix idea: check for compaction before every role call in every phase; after one, rebuild state only from the run files and record stop = "context (PHASE k)".

### K03.4 No rule keeps the turn alive until the report exists; mandated mid-run messages invite a premature turn end [A3]
- From: C03.4
- Goal: G3, G7
- Mechanism: in Claude Code an assistant message with no tool call ends the turn, and the run then waits for the user. The spec requires mid-run messages: the framing "and continue without waiting" (:42) and a one-line update after Phase 1 (:213), without saying that the next tool call must follow in the same response. No rule says "never end the turn before report.md exists", :206 forbids waiting only for new angles, and plugin.v1.json ships no Stop hook. Long tool loops also tend to stop on "shall I continue?". A run that stops after framing or after Phase 1 ends with no report, and an absent user never gets one.
- Prediction: text: no line forbids ending the turn before PHASE 4; plugin.v1.json holds only name and description. Simulation with the user present: the first assistant message is the framing with no tool call, and no round runs until the user replies; if they never reply, log.md has a framing and no rounds.
- Locator: SKILL.v1.md:42, :206, :213; plugin.v1.json (no hooks)
- Fix idea: rule "any message to the user mid-run is followed by the next tool call in the same response; never end the turn before report.md exists", plus an optional Stop hook that checks for report.md.

### K03.5 No per-role time or tool-call cap and no permission setup: a blocked or runaway subagent stalls the run [A3]
- From: C03.5
- Goal: G3, G7
- Mechanism: :207 retries a call that "times out", but no role has a time, token or tool-call limit, so that branch never fires; :78 gives "each check a time limit" with no value. Blocked: a generator or verifier hits a permission prompt (Bash for tests, WebFetch on a new domain, Write for the log) and waits for a human, while the spec explicitly plans for an absent user (:33, :35), so the run freezes before any report. Runaway: nothing caps the tool calls of one verification (reruns, crawling, repeated test suites), so time and cost per check are unbounded, ×15, invisible to the rounds/verifications budget (:39).
- Prediction: text: no duration, token or tool-call limit in :39, :78 or :207. Simulation in default permission mode with the user away: the first verifier that runs `pytest` sits on the approval prompt indefinitely; log.md stops after the last Phase 1 round and report.md never appears.
- Locator: SKILL.v1.md:33, :35, :39, :78, :207
- Fix idea: at framing, settle tool permissions (pre-approve, or limit unattended roles to tools that need no prompt); give each role a wall-clock and tool-call cap; an overrun counts as FAILED.

### K03.6 Resume budget undefined: carried-over counters give zero new rounds, reset counters give an uncapped budget [A3]
- From: C03.6
- Goal: G3, G4
- Mechanism: resume (:211) says "continue the round numbering" and lets "dig into X" run investigate(X) "even beyond max_depth", but never says whether the global `total_rounds` and `verifications_used` (:105-106, :209) carry over or reset; `verifications_used` is not even logged (:286). Reading A (carried over): a run stopped at 24 rounds leaves investigate(X) at :114 before any round, with 0 verifications left; in EXPLORE, continuing the numbering at 11 in `for round from 1 to max_rounds` runs zero rounds. Reading B (reset): each "encore" gets a fresh 30 rounds and 15 verifications, so the "one global budget" (:209) has no ceiling across resumes. Two orchestrators pick different readings and give different results. Distinct from K02.9 (what exclusion state is restored).
- Prediction: dry run: EXPLAIN stops with stop="budget", total_rounds=24, verifications_used=15; under the pseudocode as written, the user's explicit "dig into X" yields "+0 rounds" and nothing verified.
- Locator: SKILL.v1.md:105-106, :113-116, :209, :211, :286
- Fix idea: define a per-resume budget (e.g. max_rounds new rounds and 5 verifications), record it and the counters in the log, report it in COVERAGE.

### K03.7 Depth-0 Phase 2 can spend the whole verification cap: sub-causes are never verifiable and depth 2 is unreachable [A3]
- From: C03.7
- Goal: G5, G1
- Mechanism: Phase 2 at depth 0 runs before Phase 3 and verifies "kept + USER items … while verifications_used < 15" (:140) against the single global cap (:106, :209). With 15 or more kept items (round 1 of this run alone kept 10), depth 0 spends all 15. Each sub-investigation's Phase 2 then has 0 left, so every sub-cause is "not verified (budget)" (:143); depth-1 Phase 3 deepens only confirmed causes (:146), so it never recurses and max_depth = 2 (:39) is unreachable. The sub-investigation rounds yield only TO SETTLE leads, while low-ranked depth-0 items were verified ahead of the sub-causes of the top 3, which are the point of EXPLAIN.
- Prediction: dry run, EXPLAIN with 16 kept items at depth 0: Phase 2 uses 15 verifications; Phase 3 opens 3 sub-investigations whose Phase 2 loops run 0 times; every sub-cause is "not verified (budget)", no depth-2 call happens, the CONFIRMED tree has no confirmed sub-cause.
- Locator: SKILL.v1.md:39, :106, :140-143, :146-148, :209
- Fix idea: reserve part of the verification cap for deeper levels (e.g. 9 for depth 0, 6 below) and verify depth 0 top-ranked first.

### K03.8 Depth-first recursion spends the shared round budget in call order: the first branch starves its siblings [A3]
- From: C03.8
- Goal: G1, G4
- Mechanism: Phase 3 calls investigate() on the top 3 causes one after another (:146-148); each call runs its full Phase 1 (up to 10 rounds) and its own Phase 3 before returning, so the shared counter (:106, :114) is spent in call order, not split. Depth 0 uses 10 rounds; cause #1's sub-investigation takes 10 (total 20); its own depth-2 child or cause #2 gets the last 4 (24); the rest get "not deepened (budget)" (:149). Which cause is deepened depends on recursion order and weight tie-breaks, not on need, so two runs ranking the same causes differently deepen different causes. Distinct from K01.10 (causes ranked beyond 3) and from K03.7 (verification cap, not rounds).
- Prediction: dry run, EXPLAIN with 3 confirmed non-actionable causes: COVERAGE shows sub-investigation 1 with 10 rounds, the next call with 4 rounds and stop="budget", the third cause "not deepened (budget)".
- Locator: SKILL.v1.md:106, :114, :146-149
- Fix idea: before recursing, split the remaining rounds across the selected causes (breadth-first), each sub-investigation capped at its share.

### K03.9 No completeness check on role outputs: skipped verdicts vanish, truncated items become NOTEST rejections [A3]
- From: C03.9
- Goal: G1, G3
- Mechanism: :207 handles errors, an undefined "malformed output" and overflow, but nothing checks that every candidate got exactly one verdict or that each candidate has all its fields; candidates carry no IDs to match. A judge answer covering 8 of 10 candidates is well formed, so it is not retried: the 2 skipped candidates are neither kept, rejected nor "unjudged", and never enter the exclusion list; if the 8 judged ones are all DUP, the round counts as empty (:157) and closes the angle (K01.2). A generator answer cut mid-item (output limit) yields an item with no prediction, judged NOTEST and then excluded for good (K02.3): a failure artifact is filed as filler.
- Prediction: text: no line requires verdict count = candidate count or per-candidate IDs. Dry run: 10 candidates, 8 verdicts (all DUP) → round empty, angle closed; the 2 skipped candidates appear in no list, no report section and no COVERAGE failure line.
- Locator: SKILL.v1.md:119, :157, :207
- Fix idea: number candidates; require one verdict per ID; a missing verdict or truncated item is a partial failure (re-judge or "unjudged"), never empty or NOTEST.

### K03.10 Failure consequences are defined only for Phase 1 round calls: other failures read as saturation, spend the cap or downgrade evidence [A3]
- From: C03.10
- Goal: G3, G5
- Mechanism: the retry-once rule of :207 covers every role call, but the consequences (FAILED counting, "failed in a row", stop = "failed (PHASE k)") exist in the pseudocode only for "either call" of a Phase 1 round (:120-123); nothing ever sets "failed (PHASE k)" for k ≠ 1. Elsewhere: a failed new-angle generator reads as "none" → stop = "saturation" (:132-133, :188-189), the silent failure :10 forbids; a failed verifier call still increments `verifications_used` (:142), so a transient error permanently uses up that item's check, and a systemic outage (Bash denied headless, sandbox missing, network down) burns all 15 checks (30 calls with retries) with no early stop, while the stop reason stays "saturation" or "budget"; a failed locator re-open (URL down, temp copy gone, permission denied) has no branch and becomes "evidence not found on re-check" (:278), downgrading a correct confirmed item.
- Prediction: text: :120 covers only the round's generator and judge, :133 maps "none" straight to saturation, :278 has no failure branch. Simulation: headless run with Bash auto-denied → all 15 verifications "not verified (tool failure)" after 30 calls, COVERAGE stop="saturation".
- Locator: SKILL.v1.md:10, :120-123, :132-133, :140-143, :188-189, :207-208, :278
- Fix idea: one policy for every call: retry once, then FAILED; a failed check does not consume the cap; 2 consecutive failures in any phase → report with "failed (PHASE k)"; a failed new-angle call is a failure, not "none"; a failed re-check → "re-check failed", not "not found".

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
