# Round 04 — angle A4 — Reproducibility — candidates

## C04.1 Judge, verifier and writer prompts improvised by each orchestrator
- Goal: G4 (also G5, G6)
- Mechanism: only the generator gets a verbatim instruction (line 56). The judge, verifier and writer are described in prose (inputs, codes, statuses), and every orchestrator writes its own prompt from that description. What gets carried over changes from run to run: the two examples, the merge rule, "OPPOSITE applies only in EXPLAIN", the refute-first order, the status list. So the same batch gets different verdicts and statuses. This happens even with one orchestrator model, because rewording a prompt is a sampling choice.
- Prediction: in the text, the only fixed wording for these roles is the two suffixes (lines 50–51), and line 100 gives the writer one sentence ("It writes the report (section 6) from the results, adding nothing."). In a simulated run, two orchestrators audit the same EXPLORE batch. One judge prompt leaves out line 69. That judge then rejects coexisting items as `OPPOSITE`, and the other does not.
- Locator: absent. Verbatim templates should sit next to SKILL.v1.md:54–56 for each role (at SKILL.v1.md:60, 78, 100), or in a references/ file the skill loads.
- Fix idea: ship one verbatim prompt template per role with placeholders, and forbid paraphrasing them.

## C04.2 Subagent type and model per role unpinned and unrecorded
- Goal: G4, G7
- Mechanism: line 48 says only "spawn a fresh generator… separate subagents". It names no subagent type and no model. An orchestrator may give the cheap-looking roles (judge, verifier) a lighter or read-only agent type in one run and the main model in another. Strictness, how many items are kept and what the verifier can execute (it has to run tests, line 78) then change between runs. COVERAGE does not record the choice, so the variance cannot be traced either.
- Prediction: the text has no line naming a subagent type or model, and COVERAGE (lines 237–241) has no field for one. In a simulated run, a verifier spawned as a read-only exploration agent cannot run the test that a general-purpose agent runs. Items move from "confirmed" to "untestable".
- Locator: SKILL.v1.md:48 (choice left open); SKILL.v1.md:237–241 (not recorded)
- Fix idea: pin the agent type and model for each role (default: general-purpose, inheriting the main model) and print them in COVERAGE.

## C04.3 Verification order under the 15-cap rests on unscored judgments
- Goal: G4, G5
- Mechanism: no role outputs plausibility, impact or cost. The orchestrator ranks the kept list by gut feeling ("most plausible and cheapest first", "highest impact first, then cheapest"). There is no scale, no rule for combining the two criteria, and no tie-break. Ten rounds easily keep more than 15 items, so this ranking decides which items can reach CONFIRMED and which are sent to TO SETTLE "not verified (budget)".
- Prediction: line 138 reads "order ← EXPLAIN: most plausible and cheapest first" and line 139 reads "EXPLORE: highest impact first, then cheapest". The generator and judge outputs (lines 56, 60–71) contain no such score. In a simulation, the same 30 kept items are ranked twice. The two verified subsets of 15 only partly overlap, so the CONFIRMED sections differ.
- Locator: SKILL.v1.md:138–143
- Fix idea: the judge scores each kept item on a fixed 1–3 scale for plausibility or impact and for cost. Phase 2 then sorts by a stated formula, with round and position as the tie-break.

## C04.4 Verifier's rival set chosen ad hoc, flipping confirmed and consistent
- Goal: G4, G5
- Mechanism: in EXPLAIN, "confirmed" means the evidence rules out the rivals "with the same prediction". "Consistent, not discriminated" means the evidence fits the rivals too. The function `rivals(c)` is never defined: nothing says who decides that two predictions "overlap", or by what test. The same evidence then gets "confirmed" in a run that passes no rivals and "consistent" in a run that passes them. These rivals are distinct causes, not duplicates.
- Prediction: line 78 describes rivals only as "the other kept items whose predictions overlap", and line 141 calls `rivals(c)` with no definition. Simulation: "supplier changed in March" and "EUR/USD moved in March" both predict a March jump. A verifier given only the first item confirms it from the invoices. A verifier given both returns "consistent, not discriminated".
- Locator: SKILL.v1.md:78, 84–85, 141
- Fix idea: the judge records, at keep time, the IDs of rivals that share the same observable and time window. The verifier receives exactly that list.

## C04.5 Judge has two easy examples and no default when unsure
- Goal: G4 (also G1, G2)
- Mechanism: the skill claims that fixed codes make verdicts reproducible. Yet it gives only two clear-cut examples (one NOTEST, one keep) and none for the borderline cases where judges actually disagree: a vague but plausible mechanism (NOMECH or keep?), OPPOSITE, OFFTOPIC, or ALREADY-REJECTED "unless it fixes that item's reason". It also states no default for doubt. Borderline items flip between kept and rejected from run to run. Because rejected items enter the exclusion list, one flip changes every later round.
- Prediction: line 71 reads "Fixed criteria and codes are what make the verdict the same from one run to the next", and lines 73–76 hold the only two examples. In a simulation, the same batch is judged twice by fresh judges. Items with a weak mechanism get different codes.
- Locator: SKILL.v1.md:60–76
- Fix idea: add a calibration set of one accepted and one rejected borderline example per code. Add a doubt default: keep, tagged "borderline", and let the verifier decide.

## C04.6 COMPLETE: boundary between "fix" and "choice" undefined
- Goal: G4 (also G1)
- Mechanism: gaps whose fix is "a choice between valid options" go to DECISIONS FOR YOU. They are not integrated, and later rounds do not build on them. Almost every fix can be carried out in several valid ways, and the skill gives no test for when one option is clearly enough the fix. One run integrates a gap and builds on it. Another run parks it as a decision and excludes it. From that round on, the idea's versions, and therefore the gaps found later, diverge.
- Prediction: line 195 reads "If a gap's fix is a choice between valid options, the judge files it under DECISIONS FOR YOU". No dominance criterion or example follows. Simulation: the gap "no fallback if the vendor fails" is integrated as "add a second vendor" in run A, and filed as "second vendor / SLA penalties / in-house" in run B.
- Locator: SKILL.v1.md:194–197
- Fix idea: integrate when one option dominates under the stated goal and limits, or when the gap can be stated as a need without picking a solution. File a decision only when two or more options stay undominated. Give one example of each.

## C04.7 Regulated-topic flag: who sets it, scope and boundary unspecified
- Goal: G4, G5
- Mechanism: the verifier receives "whether health or regulated-topic rules apply", but the skill does not say who sets that flag, when, or whether it covers the whole run or each item. It also gives no test for borderline subjects (customs duties in a price, personal data in a code audit, labour law in a staffing plan). When the flag is on, "only official sources" count. Applied to a whole run, that rule pushes code-observed or data-observed items to TO SETTLE. With the flag off, the same items are CONFIRMED with a file:line.
- Prediction: line 78 reads "and whether health or regulated-topic rules apply", and lines 93–98 list domains with no scope rule. Simulation: in an EXPLORE security audit of code that stores personal data, run A flags it (CNIL) and confirms nothing without an official text. Run B confirms the SQL injection at file:line.
- Locator: SKILL.v1.md:78, 93–98; framing (SKILL.v1.md:29–40) has no step for it
- Fix idea: the judge sets the flag per item, with a test: "does this item's truth depend on what a legal or medical text says?" The flag is logged, and only those claims need official sources.

## C04.8 Mode classification fuzzy; tie-break unordered when two signals coexist
- Goal: G4
- Mechanism: the mode turns OPPOSITE on or off, sets the meaning of "confirmed", decides whether phase 3 runs, and picks the report template. Yet the mode criteria are fuzzy, and the tie-break is three parallel mappings with no precedence between them. A request that is both an observed symptom and code to audit gets two valid answers. The same input then yields structurally different runs and reports.
- Prediction: line 27 reads "a user-owned plan or idea → COMPLETE…; code or a system to audit → EXPLORE; an observed symptom → EXPLAIN", with no order between the clauses. Simulation: "list every reason our checkout tests are flaky" is read as EXPLAIN in run A (symptom: OPPOSITE active, CONFIRMED template, phase 3) and as EXPLORE in run B (code audit: items coexist, KEPT template, no deepening).
- Locator: SKILL.v1.md:21–27
- Fix idea: state the tie-break as an ordered precedence with yes/no questions, and record the mode not taken in COVERAGE.

## C04.9 "Verified" used in VERDICT and report but not a verifier status
- Goal: G4, G5, G6
- Mechanism: the verifier returns confirmed, consistent, refuted, untestable, not verified or assessed. The report, however, gates VERDICT and EXPLORE placement on "verified", a word that is not among those statuses. It is left to each writer to decide whether "assessed against <criterion>", or "consistent" in EXPLORE, counts as verified. So one run says "Nothing confirmed" while another names the same items as the verdict, and ACTION changes with it.
- Prediction: lines 82–89 list the statuses with no "verified". Line 225 reads "naming only confirmed (EXPLAIN) or verified (EXPLORE) items", and line 247 reads "status (verified / assessed / not verified)". Simulation: in an EXPLORE run on product options where every item is "assessed", writer A outputs "Nothing confirmed. Strongest lead…" and writer B lists the options in VERDICT.
- Locator: SKILL.v1.md:82–89 vs 225, 247–248, 260
- Fix idea: use one status vocabulary, plus a status → section and VERDICT eligibility table for each mode.

## C04.10 "Narrow space → lower max_rounds" gives no test and no value
- Goal: G4 (also G1, G3)
- Mechanism: on explicit invocation, the orchestrator decides whether the space is "narrow" and then sets any lower max_rounds it likes. The round budget is what decides coverage and the stop reason (saturation or budget). Two runs on the same small object therefore get 3 rounds in one case and 10 in the other.
- Prediction: line 15 reads "If the space is narrow, lower `max_rounds` and say so in the framing." No threshold for "narrow" and no target value appear anywhere. Simulation: an explicit run on a 40-line function gets max_rounds=3 in run A (stop "budget", angles not covered) and 10 in run B (stop "saturation").
- Locator: SKILL.v1.md:15, 39
- Fix idea: define narrow, for example as 4 or fewer starting angles, and set max_rounds = number of angles + 2. That is the minimum that still allows saturation.
