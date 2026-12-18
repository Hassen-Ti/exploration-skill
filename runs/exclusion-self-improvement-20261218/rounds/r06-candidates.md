# Round 06 — angle A6 — Report — candidates

## C06.1 Reconcile downgrades never propagate to VERDICT, ACTION or explained share
- Goal: G5 (also G4, G6)
- Mechanism: reconcile runs after the writer has produced the report ("Before delivering", :275; writer at :154). Its re-check moves a CONFIRMED item whose quote is missing to TO SETTLE (:278). But the checklist (:277-280) has no step to re-derive what depends on that item: VERDICT names "only confirmed items" (:225, :248), ACTION is "what to do first" (:244), COVERAGE carries "explained X of Y" (:240-241), and there are the >20% remainder rule (:249) and the "Nothing confirmed" fallback (:248) for when CONFIRMED becomes empty. The closing "Fix any mismatch, or flag it in COVERAGE" (:282) even allows delivering a report whose top contradicts its body, with the contradiction noted only at the bottom. No actor is named for reconcile, and the writer "adds nothing" (:100), so the patch is made ad hoc by whoever holds the report.
- Prediction: text: :277-280 list four checks, none on VERDICT, ACTION or the explained share. Simulation, EXPLAIN on a price rise with one confirmed cause, "supplier change", quoted from invoices.csv:40. The re-check does not find the quote, so the item moves to TO SETTLE with a note in COVERAGE. The delivered report still reads VERDICT "The rise comes from the supplier change", ACTION "renegotiate with the new supplier", COVERAGE "explained 18 of 30 … evidence not found on re-check: supplier change".
- Locator: SKILL.v1.md:100, 154, 225, 240-241, 244, 248-249, 275-282
- Fix idea: run the locator re-check on the results before the writer (or re-run the writer after any downgrade), and add the check "VERDICT, ACTION and explained share use only items still confirmed after re-check".

## C06.2 No length budget, ranking or overflow rule: report grows with kept list
- Goal: G6 (also G4)
- Mechanism: "lean" (:218) is the only size rule, and every section is filled exhaustively:
  - EXPLORE puts every kept item in KEPT with its status, relevance and how to test it (:247).
  - EXPLAIN sends every non-confirmed kept item to TO SETTLE, each with its missing data (:235, :247).
  - Every refuted item stays (:251).
  - COVERAGE must list every failure (:207), the parts not examined, every sub-investigation (:239-240), each re-check downgrade (:278), each unresolved mismatch (:282) and the resume notes (:211).

  There is no cap per section, no order within a section, and no "top N here, the rest in a file" rule. VERDICT is "1 to 2 sentences" naming confirmed items (:225), with no rule for which ones to name when there are 15. The kept list has no upper bound (10 per round × 10 rounds, plus recursion), so report length tracks run length rather than the number of insights, and two writers truncate or order differently. Distinct from K05.7 (hidden verified share), which is about proof level, not size.
- Prediction: this run's exclusions.md holds 51 kept items after 5 rounds (angles A1–A5 of 8). Under :247 its EXPLORE report would have 51+ KEPT entries with 3 fields each (about 150 lines) before RULED OUT and COVERAGE, and nothing in the text tells the writer which items VERDICT should name or in what order to list them.
- Locator: SKILL.v1.md:207, 218, 225, 235, 239-240, 247, 251, 282; a length rule is absent from §6 (should sit at :218)
- Fix idea: set a budget: VERDICT ≤ 3 items, ≤ 10 entries per section ranked by impact × confidence, the rest in `report-full.md` behind a one-line pointer, COVERAGE ≤ 5 lines with the details in the log.

## C06.3 Placement rules collide with "each kept item in exactly one section"
- Goal: G4 (also G6)
- Mechanism: reconcile requires each kept item to appear in exactly one section (:277). But the spec's own placement rules put some items in two sections, or in different sections depending on which rule is read:
  - Sub-causes are "nested under their parent item, each with its own status" (:247), and Phase 3 deepens only confirmed parents (:146). So a refuted or "not verified (budget)" sub-cause sits inside CONFIRMED, while the status routing on the same line sends refuted items to RULED OUT and the others to TO SETTLE.
  - Rules written for every mode send items to TO SETTLE: "not verified (budget)" (:143), "needs your OK" (:80), "per user, not checked" (:38). The EXPLORE rule sends every kept item to KEPT and limits TO SETTLE to "unjudged items and items whose relevance is in doubt" (:247).
  - COMPLETE lists each added gap twice by design: inside IDEA (FINAL VERSION) "with the additions marked" (:257) and again in WHAT WAS ADDED (:260).

  Each writer resolves these collisions its own way, so the same results give different section contents. A literal reconcile would either flag every nested sub-cause and every COMPLETE addition as a mismatch, or be skipped. Distinct from K04.9, where the word "verified" has no matching status: here two explicit placement rules disagree, and a shared status vocabulary would not settle them.
- Prediction: text: :143 "the rest → TO SETTLE" against :247 "TO SETTLE holds only unjudged items…", and :247's nesting against :277. Simulation, EXPLAIN: confirmed cause A has a refuted sub-cause A.1. Writer 1 prints A.1 indented under A, inside CONFIRMED. Writer 2 lists it in RULED OUT, detached from A. Same results, different counts in CONFIRMED and RULED OUT.
- Locator: SKILL.v1.md:38, 80, 143, 146, 247, 257, 260, 277
- Fix idea: one placement table per mode with an explicit precedence (status decides the section; a sub-cause placed elsewhere keeps a "↳ under A" back-reference), and restate :277 as "exactly one entry, cross-references allowed".

## C06.4 Translating or trimming the report breaks verbatim quotes and the re-check
- Goal: G5 (also G4)
- Mechanism: the report is written in "the user's language" (:214). Evidence, though, is "a verbatim quote" (:91) in the source's language, and the pre-delivery re-check re-opens the locator and downgrades the item "if the quote or value is not there" (:278). The spec never says whether quotes stay in the original or get translated, or whether the re-check reads the report's text or the verifier's. A writer that translates a quote, or shortens it to fit "1 line" (:232), gets one of two results. Either the re-check fails on correct items ("evidence not found on re-check"), or a translated paraphrase is delivered looking like a verbatim quote that the reader cannot find in the source. The template headings and status strings are English literals (:221-244, "Nothing confirmed. Strongest lead", "consistent, not discriminated"), and each run translates them differently. "The user's language" is undefined for a mixed-language request (the trigger phrases at :3 themselves mix French and English) or for a run started by another agent.
- Prediction: this run already mixes languages: the log framing and exclusions.md are in French, and the object, prompts and candidates are in English. Simulation: a French user and an English code base. The writer renders the evidence for SKILL:134 as « la boucle s'arrête après deux tours vides ». The re-check finds no such string at :134, so a correct item is downgraded. Or the re-check uses the verifier's English quote, and the report ships a "quote" that exists nowhere.
- Locator: SKILL.v1.md:3, 91, 214, 221-244, 232, 278
- Fix idea: quotes stay verbatim in the source language (a translation may follow in brackets). Headings and statuses come from a fixed bilingual table. The re-check runs on the delivered text. "The user's language" means the language of the user's request message.

## C06.5 COMPLETE report omits the assumed goal and limits that drove every verdict
- Goal: G5 (also G4, G6)
- Mechanism: in COMPLETE, the judge measures "the idea fails" and "serves the idea's own goal" against the idea's goal, success criterion and limits. When the user is absent, the orchestrator assumes them (:35, :194). Line 42 puts the framing "as one line in COVERAGE", but COMPLETE's COVERAGE is "N rounds, versions produced, stop reason, failures" (:272), and no other COMPLETE section holds the framing (:255-273). So every REJECTED line ("did not change the idea") and every DECISION rests on assumptions the reader never sees. A wrongly assumed limit (budget, team size) silently filters out valid gaps, and the user cannot spot it or ask for a re-run with the right goal.
- Prediction: text: :272 has no framing or assumptions, while :238 has them for the other modes. Simulation: user absent, a product-launch plan, and the orchestrator assumes "budget ≤ 10 k€". The gap "needs a paid security audit" is rejected as not serving the goal within the limits. The report lists it under REJECTED with nothing showing that the rejection hinged on an assumption.
- Locator: SKILL.v1.md:35, 42, 194, 238, 255-273 (272)
- Fix idea: add a FRAMING line to the COMPLETE template (goal, success criterion and limits, each marked "stated by user" or "assumed"), and tag each REJECTED or DECISION line that depends on an assumption.

## C06.6 COMPLETE REJECTED section replays the judge's filler
- Goal: G6
- Mechanism: in EXPLAIN and EXPLORE only verifier-refuted items reach the report (RULED OUT, :247), and judge rejections stay in the log. COMPLETE's REJECTED section has no inclusion rule, and its wording, "Gap → why it did not change the idea" (:266), is exactly the judge's filler test (:194). In COMPLETE the rejected list holds every judge rejection (DUP, NOTEST, NOMECH, OFFTOPIC, DUP(decision)) plus the refuted gaps (:198), and reconcile only says rejected items may appear nowhere else (:279). So writers list all of them: the COMPLETE report re-lists the filler the judge removed, against "insights only, no replay of the rounds" (:218), and its longest section is often the one with no insight.
- Prediction: simulation: a 10-round COMPLETE run with about 60 candidates, 12 integrated, 3 decisions and 45 rejected (mostly DUP and filler). REJECTED has 45 lines and WHAT WAS ADDED has 12. An EXPLORE report from a run of the same size shows none of its judge rejections.
- Locator: SKILL.v1.md:194, 198, 218, 247, 266, 279
- Fix idea: REJECTED holds only refuted gaps (with the data checked) and gaps the user would expect but that fail the goal, capped at about 5. Filler and DUPs stay in the log.

## C06.7 VERDICT cannot tell "nothing there" from "unproven" or "run cut short"
- Goal: G3, G5 (also G6)
- Mechanism: VERDICT has a single fallback: "Nothing confirmed. Strongest lead: X (unverified; missing: Y)", with ACTION "get Y" (:248). Three outcomes that call for opposite actions either collapse into it or have no form:
  - **No lead exists.** The kept list is empty (clean code, every candidate rejected, or every round failed), or every kept item was refuted. The template still demands an X, so the writer invents one or promotes a rejected or refuted item.
  - **A real negative result.** In EXPLORE, "every angle tried, nothing found" is itself the insight the user needs ("no injection flaw in these endpoints"), but the template can only render it as a failure to confirm.
  - **An incomplete run.** The stop is budget with untried angles, failed (PHASE k) or interrupted. VERDICT and ACTION never mention the stop, which appears only at the bottom, in COVERAGE (:239). A report from a run cut at round 2 reads exactly like one from a saturated run, and ACTION says "get Y" when the next step is "resume".
- Prediction: text: :248 assumes an X exists. Simulation 1: an EXPLORE audit of three endpoints yields 6 candidates; 5 are refuted and 1 is rejected as NOTEST. VERDICT must name a "strongest lead" from the refuted items or invent one. Simulation 2: stop = "failed (PHASE 1)" at round 2 with one confirmed item. VERDICT reads "Cause: X" and ACTION "fix X", with no hint that 6 of 8 angles were never tried.
- Locator: SKILL.v1.md:224-225, 239, 243-244, 248
- Fix idea: VERDICT opens with the outcome type (found / nothing found after full coverage / leads not proven / incomplete, with the stop reason and untried angles), and each type has a fixed wording and its own ACTION rule.

## C06.8 EXPLORE items carry a test but no remedy; one ACTION for N findings
- Goal: G6 (what the reader needs to act)
- Mechanism: an EXPLORE report ("every flaw, risk or option") gives each KEPT item "its status, its relevance and how to test it" (:247), and the whole report gets one ACTION line, "What to do first" (:243-244). For an item already verified, "how to test it" repeats what the verifier did. To act on a flaw, the reader needs to know what to change and in what order. The generator is never asked for a fix (:56), so no role produces one, and ACTION gives a single step, with no ranking rule, for 20 or 50 findings. The reader has to redo the analysis to plan the work. Distinct from K05.8 (fields no role fills): here the template asks for the wrong field, and for only one action. This run's own generator prompt had to add "Fix idea: one line", which SKILL's generator instruction lacks.
- Prediction: text: :56 asks only for the mechanism, the prediction and the element; prompts/generator.md:42 adds "Fix idea". Simulation: an EXPLORE audit with 25 verified flaws gives 25 "how to test" lines, a fix for none of them, and ACTION "fix the SQL injection first", with nothing on the other 24.
- Locator: SKILL.v1.md:56, 243-244, 247
- Fix idea: the generator adds a one-line fix or next step. Each KEPT line carries it, with "how to test" only for unverified items. ACTION lists the top 3 by impact and cost.

## C06.9 Resumed report doesn't mark what the resume added
- Goal: G6 (also G4)
- Mechanism: on "encore", "more" or "you forgot X", the results are merged "into the same report", with only "resumed from <log>, +N rounds" in COVERAGE (:211). The user asked what is new, yet nothing marks the new items, the items whose status changed or a VERDICT that moved. COMPLETE marks each round's additions (:196); EXPLAIN and EXPLORE do not. report.md has a fixed name in the run folder (:286), so the merge overwrites the previous report and the user cannot even diff the two. The answer to the resume request is buried in a full re-listing.
- Prediction: text: :211 asks only for a COVERAGE note. Simulation: a 30-item EXPLORE report, then "encore" adds 3 items and confirms one earlier lead. The new report has 33 items with no marker, report.md has been overwritten, and the user cannot tell which 4 entries changed.
- Locator: SKILL.v1.md:196, 211, 286
- Fix idea: a resumed report opens with "NEW SINCE <previous report>" (added items, status changes, VERDICT change) and marks them in the body. The previous report is kept as report-<n>.md.

## C06.10 Final chat message and report.md are two unreconciled reports
- Goal: G5, G4 (also G3)
- Mechanism: the writer is a subagent (:48) whose output goes to the orchestrator, not to the user. report.md is written to disk (:286), and the only rule for messages to the user is a one-line update after phase 1 (:213). Nothing says that the final message the user reads is the reconciled report verbatim, or its VERDICT and ACTION plus the path. In practice the orchestrator ends with its own summary of report.md. That summary is a second report: it is written outside the writer role, it never goes through reconcile (:275-282), and it can present TO SETTLE items as findings or drop COVERAGE caveats. Without a filesystem there is no report.md, and the delivery form is unspecified as well. Which of the two counts as "the report" for G3 is undefined.
- Prediction: simulation: the run ends with the message "Done, report in exclusion-price-20261218/report.md. Main causes: supplier change, exchange rate, labour". Meanwhile report.md has only the supplier change in CONFIRMED and the other two in TO SETTLE.
- Locator: SKILL.v1.md:48, 154, 213, 275-282, 286; a delivery rule is absent from §6 (should sit after :282)
- Fix idea: the final message is report.md verbatim (or its QUESTION, VERDICT and ACTION verbatim, plus the path), and reconcile runs on exactly that delivered text.
