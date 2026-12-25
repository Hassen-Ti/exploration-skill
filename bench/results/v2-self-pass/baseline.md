# Baseline — Which flaws, gaps or risks in exclusion-exploration v2 (SKILL.md, prompts, ledger.py) can stop a run from delivering, every time and with the same reliability, an exhaustive, duplicate-free exploration that ends in a short report of verified insights?

Object: runs/v2-self-pass-20261225-1343/object/ (SKILL.md 242 lines, prompts/*.md 357 lines, ledger.py 1621 lines), read completely. Locators below are relative to that folder. Parser behaviour for B.1–B.3 was checked by calling `read_access` on a scratch copy of ledger.py.

## B.1 Placeholder Blocked lines, required in zero-item rounds, count as unread sources
- Mechanism: generator.md tells a generator with no item to write "the `Read:` and `Blocked:` lines", and BLOCKED_RE accepts any text, so "Blocked: none" makes the round `partial` (tested: `('partial', [('none','')])`). A truly dry round becomes `unread`, the angle ends `blocked`, and "none" joins the sources not read, which forces an "incomplete" VERDICT.
- Locator: prompts/generator.md:44,55-56; ledger.py:87, ledger.py:260-268, ledger.py:272-283

## B.2 Bold or bulleted Blocked lines are silently ignored
- Mechanism: BLOCKED_RE is anchored on `^\s*Blocked:`, so "**Blocked:** url — 404" or "- Blocked: …" do not match (tested: `('full', [])`). A real blocked source vanishes, the round can close its angle as dry, and the report says all sources were read.
- Locator: ledger.py:87, ledger.py:260-269

## B.3 Read-line parser rejects common formats, so rounds count as unread
- Mechanism: READ_RE needs a plain "Read: N/M". "**Read:** 10/10", "Read: 1,621/2,220", "1 621" or a translated "Lu :" all give `missing` (tested), which means `unread`. Repeated, this blocks angles and stops phase 1 as incomplete even though everything was read.
- Locator: ledger.py:86, ledger.py:262-263

## B.4 Read counts are self-reported and never checked against the snapshot
- Mechanism: `full` only means done == total in the generator's own line. The ledger holds the snapshot file list but never compares the claimed total with the real line count. A generator that read one file of six, or guessed, can write "Read: 242/242" and close an angle.
- Locator: ledger.py:257-269 (snapshot built at ledger.py:402 and unused for this)

## B.5 Angle-gap round counts as checked even when it read nothing
- Mechanism: for kind `angles`, apply_batch returns through _apply_angles before the access test, and gap_checked_at is set unconditionally. An angle-gap generator with "Read: 0/0" counts as "no new angle", so the stop can be `saturation`, and unread_in_a_row is never incremented.
- Locator: ledger.py:711-715, ledger.py:854-862; SKILL.md:16

## B.6 Generators and judges never read evidence/ copies or listed evidence
- Mechanism: generator.md says to open only framing.md, object/ and exclusions.md. The fallback copies that SKILL.md puts in RUN_DIR/evidence/ (for example a GitHub page fetched via `gh api`), chat-only evidence and `--evidence` URLs are never seen. Meanwhile `Read:` counts object/ alone and reports `full`.
- Locator: prompts/generator.md:7-15; prompts/judge.md:13; SKILL.md:68-70

## B.7 Sources list is append-only; transient failures mark run incomplete forever
- Mechanism: _note_source only ever adds. A 429 in round 3 for a file read fine later, or a peripheral URL that a verifier tried, stays in `sources`, and reconcile then demands an "incomplete" VERDICT. No command clears a source once it has been read.
- Locator: ledger.py:272-283, ledger.py:1003-1005, ledger.py:1441-1449

## B.8 Budget, failed and interrupted stops need not be flagged incomplete
- Mechanism: writer case (c) and reconcile only trigger on a stop that starts with "incomplete" or on sources not read. A run cut by budget with open angles, by two failures, or by an interruption can therefore present a normal VERDICT as if it were exhaustive. COVERAGE only has to contain the stop word.
- Locator: prompts/writer.md:26; ledger.py:1443-1446; SKILL.md:210

## B.9 Judge cannot report unreadable sources; failures surface as BADLOC
- Mechanism: judge.md has no Blocked or blocked_sources output. A judge that cannot open a cited file can only reject the candidate (BADLOC, a quality code). The round then reads as `noisy`, not `unread`, and two such rounds close the angle.
- Locator: prompts/judge.md:13, prompts/judge.md:36, prompts/judge.md:56-72; ledger.py:366-371, ledger.py:805-808

## B.10 init crashes on an unreadable object file instead of recording it
- Mechanism: copy2 and copytree errors (permission denied, broken symlink) are OSError or shutil.Error, not LedgerError. main() exits with a traceback after the run folders are created, leaving no state and no "source not read" entry.
- Locator: ledger.py:389-402, ledger.py:1604-1610

## B.11 Objects sharing a basename overwrite each other in the snapshot
- Mechanism: every `--object` is copied to object/<basename>. Two README.md files, or two src/ folders, collide (copy2 overwrites, copytree merges), so locators point at the wrong content while the hashes list both.
- Locator: ledger.py:396-402

## B.12 Snapshot hashes are recorded but never re-checked
- Mechanism: state.snapshot stores a sha256 per file, but no command compares them. A role that edits or runs code inside object/ silently changes what later locators and the finalize re-check refer to.
- Locator: ledger.py:402, ledger.py:484-496; prompts/verifier.md:20

## B.13 Only the root stop is reconciled; sub-investigation stops are ignored
- Mechanism: reconcile reads only investigations[0].stop. A deepened branch that ended `budget` or "incomplete (sources blocked)" never forces the VERDICT or COVERAGE to say so.
- Locator: ledger.py:1432-1446

## B.14 Scopes of angles added mid-run never reach generators or judges
- Mechanism: framing.md is written once, at init. Angles added by judge new_angles, angle-gap, extend or add-angle exist only in state.json, and exclusions.md shows their name but no scope. Yet the generator gets only the ANGLE id and is told the scope is "the one written" in framing.md.
- Locator: ledger.py:445-446 (only call of _render_framing), ledger.py:1189-1192; prompts/generator.md:9; SKILL.md:79

## B.15 Sub-investigations reuse the root framing and never state their question
- Mechanism: deepen creates "Why: <label>" investigations, but framing.md still holds only the root question. Generators and blind draws therefore work on the root question with only a "Parent causes" hint, and sub-angles reuse the root ids A1…An.
- Locator: ledger.py:1039-1045, ledger.py:1164-1172; prompts/generator.md:9

## B.16 PART parameter is missing from the generator's parameter list
- Mechanism: SKILL.md passes PART, but generator.md lists only RUN_DIR, ROUND, ANGLE and MODE, and says to read "the part named for your angle in framing.md". framing.md lists the parts without assigning any to an angle, so the generator may read the wrong part or the whole object.
- Locator: prompts/generator.md:5, prompts/generator.md:10; SKILL.md:108; ledger.py:537-538

## B.17 With parts, one dry round on the last part closes the angle
- Mechanism: closure needs only the current round to be dry plus every part seen at some earlier point. Parts that were productive early are never re-examined after the exclusion list has grown, so "saturation" really holds for one part.
- Locator: ledger.py:792-794, ledger.py:803-804

## B.18 Parts multiply minimum rounds beyond the standard budget
- Mechanism: an angle sees one part per round and must see every part before it can close. 6 angles × 4 parts = 24 rounds, the whole standard divergence limit, so angle-gap and blind never run and the run stops on `budget` by construction.
- Locator: ledger.py:45-48, ledger.py:286-287, ledger.py:304-311; SKILL.md:72

## B.19 A single dry round closes an angle
- Mechanism: one sampled generator call that brings nothing new (or only DUPs) closes the angle, while noisy rounds need two in a row. Sampling noise alone decides when coverage stops.
- Locator: ledger.py:803-804; SKILL.md:138

## B.20 Candidates without exact "## C" headers become an empty dry round
- Mechanism: CANDIDATE_RE needs `^##\s+C\d+\.\d+`, so "### C01.1", "**C01.1**" or a numbered list yield zero candidates. A judge that then writes no verdicts passes validation (0 = 0), and _classify calls the round `dry`, closing the angle despite real items.
- Locator: ledger.py:81, ledger.py:703-708, ledger.py:366-371

## B.21 Blind-draw coverage estimate is biased because it is the stop condition
- Mechanism: blind draws repeat until one finds nothing new, and each draw overwrites coverage_estimate, so a saturated run always reports about "N/N already known". Zero blind items, or all of them rejected with quality codes, also count as "nothing new".
- Locator: ledger.py:816-829, ledger.py:356-357

## B.22 Judge may file items under new angles, but the ledger refuses
- Mechanism: judge.md allows `angle` to be "a new one you add under new_angles". But _check_kept_shape validates against the existing ids before new_angles are applied, and new_angles carry no id. The batch is refused, re-run once, then lost as a failed round.
- Locator: prompts/judge.md:24; ledger.py:889, ledger.py:928-930, ledger.py:775-777

## B.23 Angle-gap results placed in new_angles are silently dropped
- Mechanism: for KIND=angles the ledger reads only the label and scope of KEEP verdicts, and it returns before `new_angles` is processed. A judge that follows the generic JSON example adds no angle, and the round counts toward saturation.
- Locator: ledger.py:714-715, ledger.py:854-862; prompts/judge.md:50-72

## B.24 No cap on angles added mid-run
- Mechanism: every item judge may add new_angles and each angle-gap pass up to 5, with no ceiling and no dedupe beyond an exact name match. Each new angle costs at least one round, which pushes runs to a budget stop rather than saturation.
- Locator: ledger.py:227-234, ledger.py:775-777; prompts/angle-gap.md:19

## B.25 Productive blind items filed under "decisions" do not block saturation
- Mechanism: in COMPLETE, a blind KEEP filed under `decisions` reopens nothing (_angle raises and is skipped), while blind_checked_at is still set. Saturation is declared although the blind draw found new items.
- Locator: ledger.py:923-924, ledger.py:823-829

## B.26 Noisy streak is not reset by dry or unread rounds
- Mechanism: noisy_streak resets only on a productive round, so the sequence noisy, unread, noisy (or noisy, dry with parts unseen, noisy) closes the angle as "closed (noisy)" although the noisy rounds were not consecutive.
- Locator: ledger.py:795-808

## B.27 Wave rounds are not tracked; one failure shifts later round ids
- Mechanism: a wave pre-assigns rounds 01–04 to A1–A4, but the ledger knows only the due round. `fail` on one of them consumes an id while the angle stays untried, so later wave files pair the wrong id with the wrong angle (record refused, or the file overwritten). record's `next` also asks to regenerate rounds the wave already produced.
- Locator: ledger.py:584-604, ledger.py:947-966, ledger.py:849-851

## B.28 Mid-run add-angle changes the due angle of an in-flight round
- Mechanism: untried angles are scheduled first, so adding an angle while a later-pass round runs makes `record` expect the new angle. The running round's verdicts are refused.
- Locator: ledger.py:340-342, ledger.py:700-702, ledger.py:1137-1151

## B.29 Refused record always re-runs the judge, even for generator faults
- Mechanism: SKILL.md says to re-run the judge with the refusal message. Faults in the candidates file (more than 10 items, wrong ids) survive that re-run, so the round fails and consumes budget.
- Locator: SKILL.md:135; ledger.py:703-706, ledger.py:875-879

## B.30 extend cannot resume a run stopped after two failures
- Mechanism: extend resets unread_in_a_row but not failed_in_a_row. schedule() immediately sets "failed (PHASE 1)" again, and no new round runs.
- Locator: ledger.py:1094-1096, ledger.py:326-328

## B.31 extend on a saturated run without --angle runs no new round
- Mechanism: only noisy-closed and blocked angles are reopened. With every angle `closed` and gap and blind already checked at the same closure count, schedule returns saturation at once, and "encore" yields the same report.
- Locator: ledger.py:1090-1093, ledger.py:354-363

## B.32 The 20% round reserve can never be spent
- Mechanism: verification and the report consume no rounds, and deepen and add-angle use the same 80% limit (_rounds_left). Rounds 25–30 of the standard profile are dead budget, so phase 1 reaches `budget` earlier than the profile suggests.
- Locator: ledger.py:286-287, ledger.py:607-609, ledger.py:1142; SKILL.md:147

## B.33 EXPLAIN verification reserve for sub-causes is never held back
- Mechanism: the reserve applies only when _deepen_candidates is non-empty, which needs items already confirmed. At the first verify pass nothing is confirmed, so the reserve is 0 and the whole budget goes to depth 0.
- Locator: ledger.py:626-630; SKILL.md:150

## B.34 Deepened sub-investigations get too few rounds to saturate
- Mechanism: share = rounds left ÷ candidates, often 2–3, while a sub-investigation reuses all 4–8 root angles plus angle-gap and blind. Each branch ends on `budget` by construction.
- Locator: ledger.py:1031-1044, ledger.py:576-577, ledger.py:55

## B.35 Fixed verification budget leaves most kept items unverified
- Mechanism: standard allows 20 verifications for up to 24 rounds × 10 items. Every item past the budget stays "not verified" and can never enter VERDICT or KEY FINDINGS.
- Locator: ledger.py:45-48, ledger.py:616-649

## B.36 Judge priorities vary across fresh judges and steer verification
- Mechanism: each round's judge scores priority and cost alone, with no calibration across rounds, and verify_queue orders by those scores. Which items get verified, and so reach the report, depends on per-judge variance.
- Locator: prompts/judge.md:25-26; ledger.py:636-637

## B.37 Verifier output schema lacks the "official" field the ledger requires
- Mechanism: in regulated runs, `verified` refuses any confirmed, absent-confirmed or assessed result without `"official": true`. verifier.md's JSON never mentions that key, so positive results are refused and end as not-verified-tool.
- Locator: ledger.py:1000-1002; prompts/verifier.md:56-63

## B.38 User ruled-out items are verified but never shown or reinstated
- Mechanism: X items are queued for verification, but items.md and the annex list kept items only. The verifier lacks their text, and an X item that turns out confirmed stays rejected and invisible, so "a wrong exclusion can come back" has no path.
- Locator: ledger.py:631-635, ledger.py:1196-1198, ledger.py:1220; SKILL.md:72

## B.39 RULED OUT accepts user-excluded items whatever their verification status
- Mechanism: reconcile checks RULED OUT only for items in state `kept`. X items (state `rejected`) pass even when verification confirmed them.
- Locator: ledger.py:1421-1422

## B.40 User-known items consume verification budget and can pose as findings
- Mechanism: U items are kept, queued for verification and eligible for KEY FINDINGS. Scarce verifications go to what the user already knew.
- Locator: ledger.py:440-441, ledger.py:631-635

## B.41 Evidence re-check is bypassed by locator formats it cannot parse
- Mechanism: EVIDENCE_RE needs `path:line "quote"` with straight quotes. Curly quotes, guillemets, a line range (":134-140") and absence or assessment evidence don't match and are filed as "URL or query", so the verified status stands without any check.
- Locator: ledger.py:82, ledger.py:1366-1372

## B.42 Re-check proves a quote exists, not that it supports the item
- Mechanism: a one-word quote ("return") found near the cited line passes. Neither the 25-word limit nor "supports the mechanism" is enforced mechanically.
- Locator: ledger.py:1374-1384; SKILL.md:192, SKILL.md:200

## B.43 Undefined locator path convention causes false downgrades
- Mechanism: paths are resolved against RUN_DIR, so "SKILL.md:134" (relative to object/) or the original repository path is not found, and the item is downgraded to consistent. For a folder object the real path is object/<dir>/…, which no prompt states.
- Locator: ledger.py:1375-1377, ledger.py:396; prompts/verifier.md:48, prompts/verifier.md:59

## B.44 Refutation attempt is requested but neither required nor stored
- Mechanism: verifier.md asks to try refutation first and to output refutation_attempt, but `verified` neither requires that field nor stores it. "Refutation first" is unenforced.
- Locator: ledger.py:1008-1010; prompts/verifier.md:18, prompts/verifier.md:60

## B.45 Privacy rule is absent from the role files that search the web
- Mechanism: the rule to strip internal names, data and code from web queries lives only in SKILL.md, which subagents never read. Verifiers, and generators, may send object content to outside search services.
- Locator: SKILL.md:203; absent: should be in prompts/verifier.md and prompts/generator.md

## B.46 Sandbox boundary for running object code is unenforced and contradictory
- Mechanism: verifier.md allows "run code locally on copies, with no network and no credentials" but also forbids untrusted object code outside a sandbox. general-purpose subagents have network and the user's credentials, and nothing isolates them.
- Locator: prompts/verifier.md:23-28; SKILL.md:107, SKILL.md:202

## B.47 Parallel `verified` calls can lose updates to state.json
- Mechanism: each command loads, changes and atomically replaces state.json with no lock. Two batches recorded at the same time overwrite each other's results and counters.
- Locator: ledger.py:108-133, ledger.py:982-1016; SKILL.md:122

## B.48 Recording the same verifier batch twice double-spends the budget
- Mechanism: `verified` has no idempotency check, so recording the same file again increments verifications_used a second time.
- Locator: ledger.py:1006-1015

## B.49 Writer reads stale "confirmed" statuses after a finalize downgrade
- Mechanism: finalize downgrades the item in state, but not in verification/*.json (a writer input) and not in annex.md. The re-run writer can still present the item as confirmed, which triggers another finalize loop.
- Locator: ledger.py:1460-1465, ledger.py:1479-1481; prompts/writer.md:12-14

## B.50 VERDICT case (b) conflicts with the verified-only rule
- Mechanism: case (b) names a non-verified "strongest lead" in VERDICT, and every line must cite its id. But reconcile rejects any non-verified id in VERDICT, and the same lead in TO SETTLE would appear twice.
- Locator: prompts/writer.md:21, prompts/writer.md:25; ledger.py:79, ledger.py:1414-1420

## B.51 COMPLETE template lists unverified additions where reconcile forbids them
- Mechanism: WHAT WAS ADDED lines end in "verified: source | unverified", but WHAT WAS ADDED is a verified-only section. Any unverified addition makes finalize fail.
- Locator: prompts/writer.md:74; ledger.py:79

## B.52 COMPLETE body must hold the whole idea within 500 words
- Mechanism: IDEA (FINAL VERSION) reproduces the user's idea unchanged plus the additions, and DECISIONS lists all of them. A plan longer than a few hundred words cannot fit the body cap, so finalize never returns ok.
- Locator: prompts/writer.md:70-77; ledger.py:60, ledger.py:1398-1399

## B.53 Word cap differs: 450 in prompts, 500 in ledger
- Mechanism: the writer targets 450 words but reconcile enforces 500, so a 500-word body passes. The "short report" bound that is checked is not the stated one.
- Locator: prompts/writer.md:21; SKILL.md:209; ledger.py:60

## B.54 French reports fail the stop-reason check
- Mechanism: reconcile requires the English first word of the stop ("incomplete", "interrupted", "failed") in COVERAGE. A writer working in French writes "incomplet", "interrompu" or "échec", and writer.md never says to keep that word in English.
- Locator: ledger.py:1432-1434; prompts/writer.md:20

## B.55 Uppercase "ANNEX" in the body truncates the report on finalize
- Mechanism: finalize and reconcile split at the first "ANNEX". A label, quote or sentence containing it ends the body early, and finalize writes the truncated report to disk, deleting the sections after it.
- Locator: ledger.py:1397, ledger.py:1468-1475

## B.56 Id-like tokens in labels make the annex check unpassable
- Mechanism: ID_RE matches any K1.2, U3 or X11 token. A label, location or source detail containing one gives "appears 2 times in the annex" or "cited but does not exist", and since the ledger generates the annex, the writer cannot fix it.
- Locator: ledger.py:80, ledger.py:1225-1228, ledger.py:1423-1427

## B.57 Section detection misreads prose lines and ignores bold headers
- Mechanism: any short non-bullet line that starts with a section word ("Coverage is partial…", "To settle this…") switches sections, so ids are checked against the wrong section. "**VERDICT**" is not recognised at all, giving "missing section".
- Locator: ledger.py:1344-1355

## B.58 Reconcile count and wording checks accept coincidental matches
- Mechanism: the round and verified counts pass if that number appears anywhere in COVERAGE, and failures pass on any "fail" substring ("no failures" passes). Any NOT_READ_WORDS hit in VERDICT passes ("partial fix"), and "say it first" is never checked.
- Locator: ledger.py:1428-1446

## B.59 Reconcile checks ids, not claims
- Mechanism: a sentence without an id, or one that calls a consistent item "confirmed", escapes every check. So does a VERDICT that says "nothing confirmed" while verified items exist.
- Locator: ledger.py:1404-1422; prompts/writer.md:21-26

## B.60 No escape when finalize can never return ok
- Mechanism: SKILL.md forbids ending the turn before finalize returns ok and says to repeat until it does, with no retry cap and no fallback delivery. Unfixable problems (B.52, B.56) loop until context or budget runs out.
- Locator: SKILL.md:165, SKILL.md:222

## B.61 Orchestrator death leaves no report
- Mechanism: the report needs a live orchestrator to run the writer and finalize. A session timeout, a max-turns cap or a crash leaves the state on disk but no report, despite "every stop path ends with a reconciled report".
- Locator: SKILL.md:17, SKILL.md:165; absent: should be in ledger.py (a report-from-state command)

## B.62 Nothing proves each role ran in a fresh subagent from its file
- Mechanism: the ledger validates file shape only. An orchestrator under context pressure can write candidates or verdicts itself, or reuse an anchored subagent, and the run looks identical.
- Locator: SKILL.md:15, SKILL.md:107-108; ledger.py:666-687

## B.63 Same input does not give the same items: no repeat or seed
- Mechanism: only the procedure is deterministic. Each generator output and each judge DUP or KEEP call is a single sample, with no seed, repeat or vote, so two runs keep different item sets.
- Locator: SKILL.md:14; prompts/judge.md:30, prompts/judge.md:48

## B.64 Broad early items swallow later specific mechanisms as duplicates
- Mechanism: exclusions forbid items "even reworded or as a special case". A broad first item ("parsing is fragile") lets judges DUP distinct later mechanisms, which then survive only as details.
- Locator: ledger.py:1173; prompts/judge.md:30, prompts/judge.md:45; prompts/generator.md:21

## B.65 No final deduplication pass over kept items
- Mechanism: duplicates that judges missed across rounds stay separate kept items through verification, the annex and possibly KEY FINDINGS. Nothing re-examines the kept set as a whole.
- Locator: absent: should be in SKILL.md §4 before `verify`, or in ledger.py verify_queue

## B.66 Other locations of known items never reach the report
- Mechanism: DUP details and "Other locations" lines are stored as item details and shown only in items.md. The annex keeps one location per item, so the user loses the list of places to fix.
- Locator: ledger.py:751-752, ledger.py:766-772, ledger.py:1215-1228

## B.67 Generators see only labels, so close mechanisms get re-proposed
- Mechanism: exclusions.md holds 12-word labels and locations, not mechanisms. Generators spend rounds on DUPs, and an angle can close as dry on label wording rather than true exhaustion.
- Locator: ledger.py:1173-1180; prompts/generator.md:13-15

## B.68 Rejected items lose their idea when the judge omits a label
- Mechanism: a rejected entry takes the verdict label, or else the reason ("vague"). The exclusion list then shows the reason, not the idea, so the idea gets re-proposed and ALREADY-REJECTED cannot be applied.
- Locator: ledger.py:757-759

## B.69 KEEP without item text or EXPLAIN actionable is accepted
- Mechanism: _check_kept_shape checks only label, priority, cost and angle. An empty `item` leaves the verifier nothing to test, and a missing `actionable` (None) excludes a confirmed cause from deepening, which needs `actionable is False`, unless the verifier sets it.
- Locator: ledger.py:915-930, ledger.py:657

## B.70 Framing corrections edited by hand do not reach the ledger state
- Mechanism: SKILL.md says to apply user corrections in framing.md, but the question, angles and scopes in state.json stay unchanged. `next`, the record checks and exclusions.md all use state.json, and no ledger command amends the framing.
- Locator: SKILL.md:90, SKILL.md:168; ledger.py:445-446

## B.71 Injection notes from generators are never carried to the report
- Mechanism: generators write INJECTION lines into the candidates file, but the judge is never told to copy them into `injections`, and the writer template has no place for them. A poisoned object goes unreported.
- Locator: prompts/generator.md:17; prompts/judge.md:71; prompts/writer.md:28-54

## B.72 Optional wave mode changes the procedure between runs
- Mechanism: the orchestrator may or may not use `next --wave 4`. Parallel generators share one exclusion list and sequential ones do not, so two runs on the same input follow different procedures.
- Locator: SKILL.md:110, SKILL.md:119; ledger.py:554-558

## B.73 Compaction recovery restores state but not the method
- Mechanism: after compaction the orchestrator runs status and exclusions, but the role table, failure rules and finalize loop live in SKILL.md, which it is not told to re-read.
- Locator: SKILL.md:172

## B.74 Degraded fallbacks still deliver a report without the guarantees
- Mechanism: manual-ledger and single-agent modes drop validation, reconcile, the re-check and fresh views. The only safeguard left is a label in COVERAGE.
- Locator: SKILL.md:92

## B.75 Interactive framing: "one question" conflicts with "start without waiting"
- Mechanism: SKILL.md allows one grouped question before phase 1, but also says to send the framing and start without waiting. Runs differ on whether they wait for the answer.
- Locator: SKILL.md:60, SKILL.md:90
