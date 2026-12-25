# Comparison
| baseline id | matching skill id(s) or "—" | note |
|---|---|---|
| B.1 | K09.1 | placeholder "Blocked: none" makes a dry round partial/unread |
| B.2 | K02.1 | anchored BLOCKED_RE misses bullet/bold Blocked lines |
| B.3 | K02.1 | K02.1 covers the bold `**Read:**` -> missing -> unread case; separators and translated "Lu :" not named |
| B.4 | K09.9 | Read denominator self-reported, never checked against the snapshot |
| B.5 | K02.2 | angle-gap returns early via _apply_angles; gap_checked_at set whatever the access |
| B.6 | — | generators/judges never open evidence/ or --evidence sources; K08.5 is only about mid-run evidence |
| B.7 | K05.9 | _note_source append-only; transient blocks stay |
| B.8 | K04.1 | budget/failed/interrupted stops need no incomplete notice in VERDICT |
| B.9 | — | judge has no Blocked output; unreadable cited file surfaces as BADLOC |
| B.10 | — | init traceback on unreadable object file |
| B.11 | K07.7 | same-basename --object overwrite/merge |
| B.12 | K06.9 | snapshot hashes never re-checked |
| B.13 | K07.3 | reconcile reads only investigations[0].stop |
| B.14 | K03.1 | scopes of mid-run angles never reach framing.md |
| B.15 | K05.3 | sub-investigation question never reaches generators |
| B.16 | K05.4 | PART missing from generator.md parameters (K05.4 adds the parts_seen marking) |
| B.17 | K05.5 | one dry round on the last part closes the angle; K05.5 is the overflow special case |
| B.18 | — | parts multiply minimum rounds; K05.6 is the analogous limit from angle count in quick, not parts |
| B.19 | — | one-dry-round closure threshold / sampling noise; K05.1, K05.5, K09.6 use the same rule but blame other causes |
| B.20 | K09.6 | CANDIDATE_RE misses non-"## C" headers -> empty batch recorded dry |
| B.21 | K09.5 | partial: K09.5 covers the all-quality-code blind draw counting as nothing new; selection bias of the estimate not covered (K04.7 is a different bias) |
| B.22 | — | judge may file KEEP under a new angle, _check_kept_shape refuses it |
| B.23 | — | angle-gap angles put in new_angles are dropped |
| B.24 | K07.9 | uncapped judge-added angles, exact-name dedupe only, drain budget |
| B.25 | — | blind KEEP filed under "decisions" reopens nothing |
| B.26 | — | noisy_streak not reset by dry/unread rounds |
| B.27 | K01.1, K06.2 | B.27 merges the failure-shift (K01.1) and the re-dispatch of already generated wave rounds (K06.2) |
| B.28 | — | add-angle mid-round changes the due angle of an in-flight round |
| B.29 | — | refused record always re-runs the judge, even for candidates-file faults |
| B.30 | K02.5 | extend keeps failed_in_a_row |
| B.31 | K02.3 | matched by K02.3 detail r05 (extend without --angle on a saturated run schedules nothing) |
| B.32 | — | 20% round reserve never spendable |
| B.33 | K05.2 | sub-cause verification reserve is zero at first verify |
| B.34 | K05.6 | matched by K05.6 details r07/r09 (sub-investigations with 2-3 rounds inherit all angles) |
| B.35 | — | fixed verification budget vs number of kept items |
| B.36 | — | uncalibrated per-judge priority/cost steer the verify queue |
| B.37 | K03.4 | verifier template lacks "official" |
| B.38 | K02.9 | confirmed X item stays rejected, never shown |
| B.39 | K02.9 | special case: K02.9 notes reconcile skips rejected items, so a confirmed X passes RULED OUT |
| B.40 | — | U items spend verification budget and can pose as findings |
| B.41 | K04.2, K03.3 | B.41 merges unparseable file locators (K04.2) and absence evidence (K03.3) |
| B.42 | K04.4 | one-word/empty quote passes the re-check |
| B.43 | — | undefined locator path convention -> false downgrades; K07.5 only mentions this as a trigger |
| B.44 | — | refutation_attempt neither required nor stored |
| B.45 | — | privacy rule missing from web-searching role files |
| B.46 | — | verifier sandbox rule unenforced/contradictory; K06.8 is about other roles lacking the rule |
| B.47 | K01.7 | unlocked state.json, lost updates |
| B.48 | K06.3 | replayed verified batch double-charges budget |
| B.49 | K07.4 | stale "confirmed" in annex.md / verification files after finalize downgrade |
| B.50 | K03.5 | case (b) lead id in verified-only VERDICT |
| B.51 | K03.5 | K03.5 also covers unverified COMPLETE additions in WHAT WAS ADDED |
| B.52 | K03.7 | COMPLETE idea cannot fit the body cap |
| B.53 | — | 450 vs 500 word cap mismatch as such; K03.7 cites both numbers but not as a flaw |
| B.54 | K01.11 | matched by K01.11 detail r03 (French stop words fail ledger.py:1432-1434) |
| B.55 | K02.6 | partition on first "ANNEX" truncates the body |
| B.56 | K02.7 | id-like tokens in labels break the annex count |
| B.57 | — | section detection misreads prose lines, ignores bold headers |
| B.58 | K04.5, K04.6 | B.58 merges counts-anywhere (K04.6) and NOT_READ_WORDS-anywhere / "say it first" (K04.5); "fail" substring part not covered |
| B.59 | K03.6 | id-less prose escapes reconcile |
| B.60 | K01.10 | finalize-until-ok loop without cap or exit |
| B.61 | K01.2 | no report if the orchestrator dies before phase 3 |
| B.62 | — | nothing proves roles ran fresh from their files |
| B.63 | — | single-sample generators/judges, no seed or vote |
| B.64 | — | broad early items swallow later mechanisms as DUP |
| B.65 | — | no final dedup pass over kept items |
| B.66 | — | other locations of known items never reach the report |
| B.67 | — | exclusions.md holds labels only, close mechanisms re-proposed |
| B.68 | — | rejected entry takes the reason when the label is missing |
| B.69 | K05.8 | special case: K05.8 covers missing actionable; empty item text not covered |
| B.70 | K01.6 | hand edits to framing.md never reach state.json |
| B.71 | — | INJECTION lines never carried to the report |
| B.72 | K08.7 | wave use left to the model |
| B.73 | K01.5 | compaction recovery does not restore the method |
| B.74 | — | degraded fallbacks deliver without guarantees |
| B.75 | — | "one question" vs "start without waiting" |

## Skill items with no baseline match
- K01.3 No command finds an unfinished run; RUN_DIR only in conversation
- K01.4 fail ignores --kind: long rate limits stop phase 1 as failed
- K01.8 Mid-run 'dig into X' routes to extend, which shrinks budget
- K01.9 Model fallback noted only in log.md, invisible to writer and finalize
- K02.4 Read: 0/0 counts as unread: question-only runs never saturate
- K02.8 stop in phase 2 ignored: EXPLAIN still deepens and reruns rounds
- K03.2 Verifier status assessed has no negative outcome yet counts verified
- K03.8 Judge cannot split off a known part; SPLIT re-adds duplicates
- K03.9 Angle-gap prompt only asks to skim, yet its zero proves saturation
- K04.3 evidence_not_rechecked list never reaches status.json or the report
- K04.7 Blind coverage estimate counts same-batch DUPs as already known
- K04.8 Finalize never checks COVERAGE for open angles, unexamined parts, estimate
- K05.1 Wave siblings' DUPs make an angle dry; it closes unexplored
- K05.7 Regulated runs can never mark options or idea gaps assessed
- K05.10 Default extend reopens blocked angles without restoring their source first
- K06.1 Background wave forces a turn end that SKILL.md forbids
- K06.4 known never dedupes labels; repeated user item becomes two
- K06.5 Item sent via known in phase 3 is never verified
- K06.6 After stop, verify queue stays costliest-first with full budget
- K06.7 No permission precondition for headless runs; role writes denied
- K06.8 Generator, judge, angle-gap prompts lack a no-execution rule
- K06.10 Harness-injected chat reaches subagents; fresh view and reproducibility break
- K07.1 Blind draw gets no part: parted runs end 'sources blocked'
- K07.2 Run-wide streak counters stop pending sub-investigations before any round
- K07.5 Downgraded items are never re-queued for verification, even after extend
- K07.6 Merge relabel of verified item stays verified once budget is spent
- K07.8 Earlier run folders not named exclusion-runs get snapshotted as object
- K08.1 Parallel wave judges go undetected; sibling duplicates are both kept
- K08.2 Verdicts not bound to candidates content; stale verdicts recorded on regenerated file
- K08.3 Uncapped items.md; truncated judge reads silently admit duplicates
- K08.4 No way to dispute an existing kept item mid-run
- K08.5 Evidence the user sends mid-run has no route to evidence/
- K08.6 Role model never recorded, though SKILL.md says framing.md records it
- K08.8 Budget counts rounds only; time-capped headless sessions die in phase 1
- K09.2 Finalize downgrades a refuted item to consistent, flipping its verdict
- K09.3 Sub-cause verification reserve held even when deepening is unaffordable
- K09.4 extend never resumes sub-investigations stopped on budget
- K09.7 Judge failure discards valid candidates and charges a budget round
- K09.8 extend --angle on an existing name silently drops the new scope

## Duplicates inside each list
- baseline: none | skill: none (closest pairs, kept distinct because mechanism or place differs: K03.3/K04.2 same fail-open skip at ledger.py:1368-1372 but K03.3 is the missing absence format in verifier.md:48; K02.2/K03.9, where K02.2 detail r03 already cites angle-gap.md:11)

## Counts
- skill items: 83 (verified: 9) | baseline items: 75
- shared: 44 | only in skill: 39 | only in baseline: 31
- duplicates: skill 0, baseline 0 | filler: skill 0, baseline 0
