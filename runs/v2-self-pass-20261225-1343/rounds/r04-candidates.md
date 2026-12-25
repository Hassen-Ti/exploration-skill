# Round 04 — A4 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/prompts/angle-gap.md 52, object/prompts/generator.md 64, object/prompts/judge.md 77, object/prompts/verifier.md 70, object/prompts/writer.md 94, object/ledger.py 1621)
## C04.1 Resume turns a blocked blind draw into "saturation" with no new round
- Mechanism: when the stop is "incomplete (sources blocked)" because the blind draw could not read (`blind_blocked`), `extend` resets `blind_blocked=False` and `blind_unread=0`, but leaves `blind_checked_at == closures` (set at line 814). If every angle was dry-closed, nothing reopens. So `schedule` skips the angle-gap and blind steps, finds no blocked flag, and sets "saturation". The user's natural reply to an incomplete report ("continue") yields a report that claims saturation, without a single new generator call.
- Prediction: on a state where all angles are "closed", gap and blind checked at the current closures, and `blind_blocked=true`, running `extend` then `next` sets the root stop to "saturation", with `total_rounds` unchanged (reproduced on a scratch copy: 8 rounds before and after, stop "saturation", coverage_estimate still "not measured (the blind draw could not read the sources)").
- Locator: object/ledger.py:1094 (reset), with object/ledger.py:814 and object/ledger.py:356-362
- Fix: in `extend`, when `blind_blocked` was true, also set `blind_checked_at = -1` so that a new blind draw is due before any saturation.
## C04.2 Finalize needs no "cut short" in VERDICT for budget, failed or interrupted stops
- Mechanism: the reconcile check for an incomplete run fires only when sources were not read or the stop starts with "incomplete". The stops "budget", "failed (PHASE 1)" and "interrupted (PHASE n)" are runs cut short too, but only their first word has to appear somewhere in COVERAGE. writer.md case (c) uses the same narrow test ("the stop starts with `incomplete`"), so a VERDICT that presents a budget-cut run as finished passes. This breaks SKILL.md:210 ("says first if the run was cut short").
- Prediction: a report with stop "budget" or "interrupted (PHASE 1)", no sources not read, VERDICT "All good." and COVERAGE "… 9 rounds, budget …" returns `ok` (reproduced on a scratch copy: reconcile returned no problem for either stop).
- Locator: object/ledger.py:1442-1446; object/prompts/writer.md:26
- Fix: treat any stop other than "saturation" as cut short, both in reconcile and in writer.md case (c).
## C04.3 An interruption after phase 1 is never stored as the stop reason
- Mechanism: `cmd_stop` calls `_set_stop`, which writes only when the stop is still `None`. In phase 2 or 3, the root already holds "saturation" or "budget", so the interruption is lost from the state. The command still returns `"stop": "interrupted (PHASE n)"`, so the orchestrator believes it was recorded. Phase 2 is not moved on either, so `next` keeps issuing `verify`. status.json, the writer and COVERAGE then report "saturation" for a run whose verification or writing was cut by the user.
- Prediction: `stop` run in phase 2 or 3 prints "interrupted (PHASE n)", but state.json still holds the old stop (reproduced on a scratch copy in phase 3: printed "interrupted (PHASE 3)", stored "saturation").
- Locator: object/ledger.py:1059-1068 (with object/ledger.py:294-296)
- Fix: store a separate `interrupted` field at any phase, and make summary, reconcile and writer case (c) read it.
## C04.4 Unparseable evidence skips the re-check and keeps "verified"
- Mechanism: `recheck_evidence` takes any evidence that does not match `path:line "quote"` to be a URL or a query, and skips it without downgrading. A file locator with a line range (`object/ledger.py:1443-1446 "…"`), a `file line N` form, or a search command for an `absent-confirmed` item is never re-opened. The item stays confirmed, which breaks invariant 5 ("evidence is re-opened mechanically before delivery").
- Prediction: a confirmed item with evidence `object/ledger.py:1443-1446 "made up quote"` is neither downgraded nor refused by `finalize`; it only appears in `evidence_not_rechecked` (on a scratch copy, EVIDENCE_RE.findall returns [] for that string).
- Locator: object/ledger.py:1368-1372 (regex at object/ledger.py:82)
- Fix: skip only evidence that starts with a URL or a query arrow; treat any other unmatched file-like locator as failed, and accept `path:N-M`.
## C04.5 The list of evidence not re-checked never reaches the report
- Mechanism: `finalize` returns `evidence_not_rechecked` only on stdout. It is not in status.json, the annex or any reconcile check, and the COVERAGE template has no slot for it. The writer runs before finalize, and the orchestrator pastes the body verbatim (SKILL.md:224). So the user reads "verified X of Y" without knowing how many of those X were never re-opened (all URL or query evidence).
- Prediction: on a run where a confirmed item has URL evidence, neither report.md nor status.json contains that item's id flagged as not re-checked, while the finalize output lists it.
- Locator: object/ledger.py:1485; absent: should be in summary() object/ledger.py:1257-1287 and the COVERAGE line of object/prompts/writer.md:47
- Fix: write the list into status.json and the annex, and add "N verified on web or query evidence, not re-checked" to COVERAGE.
## C04.6 Empty or one-word quotes pass the mechanical evidence re-check
- Mechanism: the re-check only tests whether the normalised quote is a substring of a 7-line window. `_norm` deletes "…" and "...", so a quote of `"…"` becomes the empty string, which is in every window. A one-word quote ("return", "None") passes almost anywhere. A false or careless confirmation thus survives finalize as long as its quote is short.
- Prediction: a confirmed item with evidence `object/ledger.py:10 "…"` (or `"return"` near any return) is not downgraded by `finalize` (on a scratch copy, `_norm("…")` returns '' and '' is in any string).
- Locator: object/ledger.py:1382 with object/ledger.py:1390-1392
- Fix: require a normalised quote of at least about 4 words or 20 characters, otherwise count the check as failed.
## C04.7 VERDICT's incomplete check passes on any finding that says "blocked"
- Mechanism: the check that VERDICT states the run is incomplete is a keyword search anywhere in the section (incomplet, partial, blocked, unread…). It does not check that the words come first or describe the run. A finding label in VERDICT that contains one of them satisfies it, which is likely in any run about access, permissions or this skill itself ("blocked rounds never close an angle").
- Prediction: a report with 1 source not read, whose VERDICT is only "[K01.1] blocked rounds never close an angle", passes reconcile (reproduced on a scratch copy: no problem returned).
- Locator: object/ledger.py:1443-1444 (word list at object/ledger.py:88-90)
- Fix: require VERDICT's first sentence to start with a fixed marker ("Incomplete:" or its translation), and check that position.
## C04.8 COVERAGE count checks accept the right number anywhere in the line
- Mechanism: reconcile checks the verified count and the round count with a bare `\b<n>\b` search over all of COVERAGE. Any other number equal to it ("2 closed", "of 9") satisfies the check, so a COVERAGE that states "verified 6 of 9" when only 2 are verified passes. The check that should stop an overstated verification count does not.
- Prediction: with 2 of 9 verified, COVERAGE "… angles: 2 closed | verified 6 of 9" passes reconcile (reproduced on a scratch copy: no problem returned).
- Locator: object/ledger.py:1435-1438 (and object/ledger.py:1429-1431 for rounds)
- Fix: match the exact phrase "verified <n> of <m>" and "<n> rounds", and refuse any other "verified X of Y" in the body.
## C04.9 Blind coverage counts same-batch duplicates as already known
- Mechanism: the coverage estimate counts every DUP verdict of the blind batch as "already known", but judge.md allows a DUP of a candidate kept in the same batch. Two blind items with the same new idea then count as one new and one "known", which raises the estimate for ground the run never covered.
- Prediction: a blind batch with C.1 KEEP and C.2 DUP of C.1 (no earlier item involved) gives coverage_estimate "1/2 blind items already known", where the true value is 0 of 1.
- Locator: object/ledger.py:818-822 (with object/prompts/judge.md:30)
- Fix: count as known only DUPs whose `of` is an item that existed before the batch; drop same-batch DUPs from both terms.
## C04.10 Finalize never checks COVERAGE for unexamined parts, open angles or the estimate
- Mechanism: the writer is told to put angles closed/open/blocked, parts not examined and the coverage estimate (or "not measured") in COVERAGE. reconcile checks none of them, although status.json has all three. A budget-stopped run with open angles and unseen parts can show a COVERAGE line without them and still get `ok`, which hides what was not done.
- Prediction: a state with parts_not_examined non-empty and two open angles, and a COVERAGE that names neither, passes reconcile.
- Locator: absent: should be in reconcile, object/ledger.py:1428-1449 (data in object/ledger.py:1270-1275)
- Fix: when parts_not_examined or open or blocked angles exist, require their ids in COVERAGE, and require the coverage-estimate text or "not measured".
## Other locations of a known item
- none (the exclusion list holds no kept item yet)
