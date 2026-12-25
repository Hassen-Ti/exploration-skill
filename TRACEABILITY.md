# Traceability: v1 findings → v2

The v1 self-run (`runs/exclusion-self-improvement-20261218/`) kept 94 flaws of the method. Two fresh checkers then mapped each of them to the v2 files, with strict criteria: **ADDRESSED** only if a v2 file or test removes the failure, **PARTIAL** if the failure is reduced but a path remains, **NOT ADDRESSED**, or **OBSOLETE** if the v2 design removes the premise. Every row carries a v2 locator and a verbatim quote.

| file | findings | ADDRESSED | PARTIAL | NOT ADDRESSED | OBSOLETE |
|---|---|---|---|---|---|
| [T1](runs/exclusion-self-improvement-20261218/traceability/T1.md) | K01–K05 (50) | 22 | 27 | 1 | 0 |
| [T2](runs/exclusion-self-improvement-20261218/traceability/T2.md) | K06–K10, U1 (44) | 19 | 24 | 0 | 1 |
| **total** | **94** | **41** | **51** | **1** | **1** |

Read this honestly: v2 as first written fully closed **41 of 94** findings. Most of the rest are reduced, not removed. The checkers also reproduced three ledger bugs (a text `weight` crashed deepening, the EXPLAIN verification reserve was 0 at the first check, a sub-investigation stopped at round 0 after a failed phase 1). The checkers found no injection in the material.

## What was fixed after the check (v2.1)

These rows were PARTIAL or NOT ADDRESSED in T1/T2. Each fix has a test written to fail first (`tests/test_robustness.py`).

| finding | gap the checker left | fix | test |
|---|---|---|---|
| K01.4 | quick profile cannot saturate many angles | `init` warns when the budget cannot reach saturation | `test_init_warns_when_the_budget_cannot_saturate` |
| K01.7 | an angle closed after one dry round on one part | closure needs a dry round on every part | `test_every_part_must_be_dry_before_closing` |
| K01.8 | EXPLAIN ignored the unexplained share (NOT ADDRESSED) | below 80% explained, the ledger opens an "unexplained remainder" angle | `test_unexplained_remainder_gets_its_own_angle` |
| K03.1 | a dead session left no report | `report.provisional.md` on every save | `test_provisional_report_exists_from_the_first_round` |
| K03.7 | EXPLAIN reserve was 0 at the first verify | reserve held until the deepen decision, then released | `test_reserve_holds_at_first_verify_then_is_released` |
| K04.7 | `official` demanded even for snapshot quotes | only outside evidence (URL, query) needs it; `assessed` exempt | `test_regulated_official_only_for_outside_sources` |
| K05.2 | one-word quotes and locator-less evidence passed | quotes need ≥ 3 words; no checkable form → downgraded; absences re-searched | `test_a_one_word_quote_is_not_enough`, `test_evidence_without_a_checkable_locator_is_downgraded`, `test_absence_claims_are_rechecked` |
| K05.6 | a confirmed user exclusion could not come back | it must be named in the body and is listed in the annex | `test_confirmed_user_ruled_out_item_comes_back` |
| K05.8 | a text `weight` crashed deepening | tolerant weight parsing | `test_deepen_survives_a_failed_phase_1_and_a_text_weight` |
| K06.3 | VERDICT repeating a finding broke the once-only rule | VERDICT is exempt | `test_verdict_may_repeat_a_finding_id` |
| K06.7 | the "incomplete" check matched words in any language, and any "blocked" in a finding | VERDICT carries a verbatim stop token: `[incomplete]`, `[budget]`, `[failed]`, `[interrupted]` | `test_a_non_saturation_stop_must_open_the_verdict`, `test_blocked_word_in_a_finding_is_not_the_notice` |
| K07.3 | reading any file counted as reading the due part | the `Read:` line must name the part | `test_part_must_be_named_in_the_read_line` |
| K07.9 | headless runs died on background roles or denied writes | SKILL.md: permission check before `init`, no background roles headless | (prose) |
| K10.2 | a framing correction after phase 1 had no command | `reframe`; a late `known` sends the run back to verify | `test_reframe_updates_state_and_files`, `test_known_after_the_last_check_is_still_verified` |
| K10.5 | parallel verifier batches could lose writes | file lock around every ledger command | `test_concurrent_commands_lose_nothing` |
| K10.6 | a fallback model was noted but never required in the report | `note --kind fallback`; `finalize` requires it in COVERAGE | `test_fallback_model_must_be_reported` |
| K10.7 | a sub-investigation stopped at round 0 after failures | `deepen`, `extend` and `add-angle` reset the failure counters; the sub-question reaches generators | `test_deepen_survives_a_failed_phase_1_and_a_text_weight` |

## The v2 self-pass

`runs/v2-self-pass-20261225-1343/` ran v2 on itself (quick profile):
- 9 rounds, stopped on `budget` with all 5 angles still productive, so the run is incomplete and its report says so;
- 83 items kept, 10 verified: 9 confirmed, 1 consistent, 0 refuted.

v2.1 fixes all 9 confirmed items. It also fixes the defects that rounds 06–09 found, and two found during the run itself, through the reconciliation and a false full read. The tests are in `tests/test_robustness.py`: `TestSelfPassRound06` to `TestSelfPassRound09` and `TestSelfPassVerified`, plus the classes above for the earlier rounds.

The rest of the 83 items is unverified backlog, listed in the run's annex. A single baseline session on the same subject found 31 items that the run missed (`bench/results/v2-self-pass/`); they are not fixed.

## What is still PARTIAL

The other partial rows stand as the checkers wrote them, for example:
- K04.5: no measured calibration of the judge. In the v2 self-pass the judges rejected almost nothing on quality, which may be leniency;
- K08.1 and K08.2: routing cues;
- K08.8: no method for redacting private data;
- K09.6: the skill ban is enforced by prose only.

They are kept here rather than claimed as fixed.
