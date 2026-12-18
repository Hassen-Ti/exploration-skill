# Round 06 — verdicts

## Kept

### K06.1 Reconcile runs after the writer; its downgrades never propagate to VERDICT, ACTION or the explained share [A6]
- From: C06.1
- Goal: G5 (also G4, G6)
- Mechanism: the writer produces the report (:154), then "Before delivering, reconcile" (:275) re-opens locators and moves a CONFIRMED item whose quote is missing to TO SETTLE (:278). The four checks (:277-280) never re-derive what depends on that item: VERDICT ("names only confirmed or verified items", :225, :248), ACTION (:244), "explained X of Y" (:240-241), the >20% remainder rule (:249), and the "Nothing confirmed" fallback when CONFIRMED becomes empty (:248). "Fix any mismatch, or flag it in COVERAGE" (:282) even allows delivering a report whose top contradicts its body, with the contradiction noted only at the bottom. No actor is named for reconcile and the writer "adds nothing" (:100), so whoever holds the report patches it ad hoc. Distinct from K05.2/K05.4 (what the re-check tests and which items it covers): here the issue is the order of re-check and writing, and the missing propagation.
- Prediction: text: :277-280 list four checks, none on VERDICT, ACTION or the explained share. Simulation, EXPLAIN price rise, one confirmed cause "supplier change" quoted from invoices.csv:40; the re-check does not find the quote, the item moves to TO SETTLE with a COVERAGE note; the delivered report still reads VERDICT "The rise comes from the supplier change", ACTION "renegotiate with the new supplier", COVERAGE "explained 18 of 30 … evidence not found on re-check: supplier change".
- Locator: SKILL.v1.md:100, :154, :225, :240-241, :244, :248-249, :275-282
- Fix idea: run the locator re-check on the results before the writer (or re-run the writer after any downgrade); add the check "VERDICT, ACTION and explained share use only items still confirmed after re-check".

### K06.2 No length budget, ranking or overflow rule: report length tracks the kept list, not the insights [A6]
- From: C06.2
- Goal: G6 (also G4)
- Mechanism: "lean" (:218) is the only size rule, while every section is filled exhaustively: EXPLORE puts every kept item in KEPT with status, relevance and how to test it (:247); EXPLAIN sends every non-confirmed kept item to TO SETTLE with its missing data (:235, :247); every refuted item stays (:251); COVERAGE must list every failure (:207), unexamined parts and every sub-investigation (:239-240), each re-check downgrade (:278), each unresolved mismatch (:282) and resume notes (:211). No per-section cap, no order within a section, no "top N here, the rest in a file" rule, and no rule for which items VERDICT's 1–2 sentences name when there are 15 (:225). The kept list has no upper bound (10 per round × 10 rounds, plus recursion), so two writers truncate or order differently. Distinct from K05.7 (verified share hidden), which is about proof level, not size.
- Prediction: this run's exclusions.md holds 51 kept items after 5 rounds (50 K + U1). Under :247 its EXPLORE report would have 51+ KEPT entries with 3 fields each (about 150 lines) before RULED OUT and COVERAGE, and nothing tells the writer which items VERDICT names or in what order to list them.
- Locator: SKILL.v1.md:207, :211, :218, :225, :235, :239-240, :247, :251, :278, :282 (length rule absent; belongs at :218)
- Fix idea: VERDICT ≤ 3 items; ≤ 10 entries per section ranked by impact × confidence, the rest in `report-full.md` behind a one-line pointer; COVERAGE ≤ 5 lines with details in the log.

### K06.3 Explicit placement rules contradict each other and the "exactly one section" check [A6]
- From: C06.3
- Goal: G4 (also G6)
- Mechanism: reconcile requires each kept item in exactly one section (:277), yet the spec's own rules place some items twice or in different sections depending on the rule read:
  - Sub-causes are "nested under their parent item, each with its own status" (:247) and Phase 3 deepens only confirmed parents (:146), so a refuted or "not verified (budget)" sub-cause sits inside CONFIRMED, while the same line routes refuted → RULED OUT and others → TO SETTLE.
  - Mode-independent rules send items to TO SETTLE ("not verified (budget)" :143, "needs your OK" :80, "per user, not checked" :38), while the EXPLORE rule puts every kept item in KEPT and limits TO SETTLE to "unjudged items and items whose relevance is in doubt" (:247).
  - COMPLETE lists each addition twice by design: marked inside IDEA (FINAL VERSION) (:257) and again in WHAT WAS ADDED (:260).
  Writers resolve each collision their own way; a literal reconcile flags every nested sub-cause and every COMPLETE addition, or is skipped. Distinct from K04.9 (the word "verified" maps to no status) and K05.6 (USER items vs :279): here two explicit placement rules disagree, and a shared status vocabulary alone does not settle nesting or COMPLETE double listing.
- Prediction: text: :143 "the rest → TO SETTLE" vs :247 "TO SETTLE holds only unjudged items…"; :247 nesting and :257/:260 vs :277. Simulation, EXPLAIN: confirmed cause A with refuted sub-cause A.1; writer 1 indents A.1 under A in CONFIRMED, writer 2 lists it in RULED OUT detached from A; same results, different section counts.
- Locator: SKILL.v1.md:38, :80, :143, :146, :247, :257, :260, :277
- Fix idea: one placement table per mode with explicit precedence (status decides the section; a sub-cause placed elsewhere keeps a "↳ under A" back-reference); restate :277 as "exactly one entry per item, cross-references allowed".

### K06.4 Report language vs verbatim quotes: translated or trimmed quotes fail the re-check or ship as fake quotes [A6]
- From: C06.4
- Goal: G5 (also G4)
- Mechanism: the report is written in "the user's language" (:214), but evidence is "a verbatim quote" (:91) in the source's language, and the pre-delivery re-check downgrades an item "if the quote or value is not there" (:278). Nothing says whether quotes stay in the source language, or whether the re-check reads the report's text or the verifier's. A writer that translates a quote, or shortens it to fit "1 line" (:232), gets either a correct item downgraded ("evidence not found on re-check") or a translated paraphrase delivered as if verbatim, unfindable in the source. Minor attached detail: template headings and status strings are English literals (:221-244, :248) that each run translates differently, and "the user's language" is undefined for mixed-language requests (the trigger phrases at :3 mix French and English) or agent-started runs.
- Prediction: this run already mixes languages (French log framing and exclusions.md; English object, prompts, candidates). Simulation: French user, English code base; the writer renders the evidence for SKILL:134 as « la boucle s'arrête après deux tours vides »; the re-check finds no such string at :134 and downgrades a correct item, or uses the verifier's English quote and the report ships a "quote" that exists nowhere.
- Locator: SKILL.v1.md:3, :91, :214, :221-244, :232, :278
- Fix idea: quotes stay verbatim in the source language (translation may follow in brackets); headings and statuses from a fixed bilingual table; the re-check runs on the delivered text; "the user's language" = language of the user's request message.

### K06.5 COMPLETE report hides the assumed goal and limits that drove every rejection and decision [A6]
- From: C06.5
- Goal: G5 (also G4, G6)
- Mechanism: in COMPLETE the judge measures "the idea fails" and "serves the idea's own goal" against the goal, success criterion and limits, which the orchestrator assumes when the user is absent (:35, :194). :42 asks for the framing "as one line in COVERAGE", but COMPLETE's COVERAGE template is "N rounds, versions produced, stop reason, failures" (:272), and no COMPLETE section holds the framing (:255-273); even :238's framing line for other modes has no goal/limits and no "assumed" marker. Every REJECTED line and DECISION therefore rests on assumptions the reader never sees; a wrongly assumed limit silently filters valid gaps, and the user cannot spot it or re-run with the right goal.
- Prediction: text: :272 has no framing or assumptions, contradicting :42. Simulation: user absent, product-launch plan, orchestrator assumes "budget ≤ 10 k€"; the gap "needs a paid security audit" is rejected as outside the limits; the report lists it under REJECTED with nothing showing the rejection hinged on an assumption.
- Locator: SKILL.v1.md:35, :42, :194, :238, :255-273 (:272)
- Fix idea: add a FRAMING line to the COMPLETE template (goal, success criterion, limits, each marked "stated by user" or "assumed"), and tag each REJECTED or DECISION line that depends on an assumption.

### K06.6 COMPLETE REJECTED section has no inclusion rule: it replays the judge's filler [A6]
- From: C06.6
- Goal: G6
- Mechanism: in EXPLAIN and EXPLORE only verifier-refuted items reach the report (RULED OUT, :247); judge rejections stay in the log. COMPLETE's REJECTED section has no inclusion rule, and its wording, "Gap → why it did not change the idea" (:266), is the judge's filler test (:194). COMPLETE's rejected list holds every judge rejection (DUP, NOTEST, NOMECH, OFFTOPIC, DUP(decision)) plus refuted gaps (:198), and reconcile only forbids rejected items elsewhere (:279). Writers list them all, against "insights only, no replay of the rounds" (:218), so the longest section is often the one with no insight. Distinct from K06.2 (unbounded legitimate content): here content that should not be in the report at all.
- Prediction: simulation: a 10-round COMPLETE run with about 60 candidates, 12 integrated, 3 decisions, 45 rejected (mostly DUP and filler): REJECTED has 45 lines and WHAT WAS ADDED 12; an EXPLORE report of the same size shows none of its judge rejections.
- Locator: SKILL.v1.md:194, :198, :218, :247, :266, :279
- Fix idea: REJECTED holds only refuted gaps (with the data checked) and gaps the user would expect but that fail the goal, capped at about 5; filler and DUPs stay in the log.

### K06.7 VERDICT has one fallback: "nothing there", "unproven" and "run cut short" are indistinguishable [A6]
- From: C06.7
- Goal: G3, G5 (also G6)
- Mechanism: VERDICT's only non-success form is "Nothing confirmed. Strongest lead: X (unverified; missing: Y)" with ACTION "get Y" (:248). Three outcomes needing opposite actions collapse into it or have no form: (a) no lead exists (empty kept list, or every kept item refuted): the template still demands an X, so the writer invents one or promotes a rejected or refuted item; (b) a real negative result in EXPLORE ("every angle tried, nothing found") can only render as a failure to confirm; (c) an incomplete run (budget with untried angles, failed (PHASE k), interrupted): VERDICT and ACTION never mention the stop, which appears only in COVERAGE (:239), so a run cut at round 2 reads like a saturated one and ACTION says "get Y" or "fix X" when the next step is "resume". Distinct from K05.7 (verified share) and K04.9 (meaning of "verified").
- Prediction: text: :248 assumes an X exists. Simulation 1: EXPLORE audit of three endpoints, 6 candidates, 5 refuted and 1 NOTEST: VERDICT must name a "strongest lead" from refuted items or invent one. Simulation 2: stop = "failed (PHASE 1)" at round 2 with one confirmed item: VERDICT "Cause: X", ACTION "fix X", no hint that 6 of 8 angles were never tried.
- Locator: SKILL.v1.md:224-225, :239, :243-244, :248
- Fix idea: VERDICT opens with the outcome type (found / nothing found after full coverage / leads not proven / incomplete, with stop reason and untried angles), each with a fixed wording and its own ACTION rule.

### K06.8 A resumed report does not mark what the resume added, and overwrites the previous report [A6]
- From: C06.9
- Goal: G6 (also G4)
- Mechanism: on "encore", "more" or "you forgot X", results are merged "into the same report" with only "resumed from <log>, +N rounds" in COVERAGE (:211). Nothing marks new items, status changes or a moved VERDICT; COMPLETE marks per-round additions (:196), EXPLAIN and EXPLORE do not. report.md has a fixed name inside the run folder (:286), so the merge overwrites the previous report and the user cannot diff. The answer to the resume request is buried in a full re-listing. Distinct from K02.9/K03.6 (state and budget restored on resume).
- Prediction: text: :211 asks only for a COVERAGE note. Simulation: a 30-item EXPLORE report, then "encore" adds 3 items and confirms one earlier lead; the new report has 33 items with no marker, report.md is overwritten, and the user cannot tell which 4 entries changed.
- Locator: SKILL.v1.md:196, :211, :286
- Fix idea: a resumed report opens with "NEW SINCE <previous report>" (added items, status changes, VERDICT change) and marks them in the body; the previous report is kept as report-<n>.md.

### K06.9 No delivery rule: the orchestrator's final chat summary is a second, unreconciled report [A6]
- From: C06.10
- Goal: G5, G4 (also G3)
- Mechanism: the writer is a subagent (:48) whose output returns to the orchestrator, report.md is written to disk (:286), and the only rule for messages to the user is a one-line update after Phase 1 (:213). Nothing says the final message the user reads is the reconciled report verbatim, or its VERDICT and ACTION plus the path. The orchestrator typically ends with its own summary: a second report written outside the writer role, never reconciled (:275-282), which can present TO SETTLE items as findings or drop COVERAGE caveats. Without a filesystem there is no report.md and the delivery form is unspecified; which text counts as "the report" for G3 is undefined. Distinct from K03.4 (turn ends before any report) and K06.1 (reconcile inside report.md).
- Prediction: simulation: the run ends with "Done, report in exclusion-price-20261218/report.md. Main causes: supplier change, exchange rate, labour", while report.md has only the supplier change in CONFIRMED and the other two in TO SETTLE.
- Locator: SKILL.v1.md:48, :154, :213, :275-282, :286 (delivery rule absent; belongs after :282)
- Fix idea: the final message is report.md verbatim (or its QUESTION, VERDICT and ACTION verbatim plus the path), and reconcile runs on exactly that delivered text.

## Merges into earlier items
- (none)

## Rejected
- C06.8 EXPLORE items carry a test but no remedy; one ACTION for N findings → OFFTOPIC: remedies and a multi-item action plan serve actionability, not G1–G7; adding them lengthens the report.

## New angles
- (none)
