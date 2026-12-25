# Round 02 — A2 — candidates
Read: 1621/1621 (object/ledger.py)
## C02.1 Bulleted or bold Blocked lines are silently dropped
- Mechanism: BLOCKED_RE and READ_RE are anchored on `^\s*Blocked:` / `^\s*Read:`. A generator that writes `- Blocked: <url> — 404` (the bullet style of its own items) or `**Blocked:** ...` matches nothing: read_access returns `full` and no source is noted, so the blocked page never reaches `sources`, the annex or the VERDICT check. A bold `**Read:**` line gives `missing` instead.
- Prediction: read_access("Read: 10/10\n- Blocked: https://github.com/x — 404") returns ('full', []), and after `record` state.json `sources` is empty (checked on a copy: both the bullet and the bold forms return ('full', [])).
- Locator: object/ledger.py:86-87
- Fix: accept an optional bullet and markdown emphasis before the keyword (`^\s*(?:[-*]\s*)?\**\s*Blocked\**:`), and refuse a candidates file whose Read line is missing.
## C02.2 Angle-gap round certifies saturation without checking read access
- Mechanism: apply_batch computes `access` and then returns early through _apply_angles for kind=angles. _apply_angles sets `gap_checked_at = closures` whatever the access was. An angle-gap generator that could read nothing therefore counts as "no angle missing", and schedule then calls the stop `saturation`.
- Prediction: 3 dry full-read rounds, then an angle-gap round with `Read: 0/10` and ZERO ITEMS gives next = report with stop `saturation`, not `incomplete (sources blocked)` (reproduced on a copy).
- Locator: object/ledger.py:714-715, 862
- Fix: in _apply_angles, leave gap_checked_at unchanged when access != full and count the round in unread_in_a_row.
## C02.3 extend clears blind_blocked without a new blind draw
- Mechanism: when the blind draw is unread twice, blind_checked_at is set to closures and blind_blocked = True, so the stop is `incomplete (sources blocked)`. extend resets blind_blocked to False but leaves blind_checked_at equal to closures. If no angle is reopened, schedule finds no open angle, no gap or blind check due and no blocked flag, and calls it `saturation` with zero new rounds.
- Prediction: standard profile, 3 dry angles, a dry angle-gap, two blind rounds with `Read: 0/5`: stop `incomplete (sources blocked)`; after `extend --rounds 6` next is report with stop `saturation` and total_rounds unchanged at 6 (reproduced on a copy). coverage_estimate still says "not measured".
- Locator: object/ledger.py:1094
- Fix: when resetting blind_blocked, also reset blind_checked_at to -1 so that a new blind draw is due.
## C02.4 Question-only runs can never reach saturation
- Mechanism: read_access returns `none` when total == 0, so a dry round with `Read: 0/0` counts as unread. generator.md tells the generator to write `Read: 0/0` when there is nothing to read, and `init` allows a run with no `--object`. In such a run every dry round is unread: angles become `blocked`, and after 3 rounds phase 1 stops as `incomplete (sources blocked)` with no source listed.
- Prediction: init with no --object; three dry rounds with `Read: 0/0` then next = report with stop `incomplete (sources blocked)` while the angles are still open and `sources` is empty (reproduced on a copy).
- Locator: object/ledger.py:265
- Fix: treat 0/0 as `full` when the run has no snapshot (state["snapshot"] empty), and keep `none` for 0/N with N > 0.
## C02.5 extend cannot resume a run stopped by failures
- Mechanism: extend resets unread_in_a_row but not failed_in_a_row. schedule checks `failed_in_a_row >= 2` first and stops again as `failed (PHASE 1)`, so a run that hit a rate limit twice cannot be resumed with more budget. cmd_add_angle has the same gap and also leaves unread_in_a_row as it was.
- Prediction: two `fail --role generator --kind rate-limit`, then `extend`: the result's next is report with stop `failed (PHASE 1)` and no round is due (reproduced on a copy).
- Locator: object/ledger.py:1094-1096
- Fix: reset counters["failed_in_a_row"] to 0 in extend and in add-angle; reset unread_in_a_row in add-angle as well.
## C02.6 finalize cuts the report at the first ANNEX word
- Mechanism: cmd_finalize does `report.partition("ANNEX")` on the whole text, appends the generated annex at that point and overwrites report.md. Any capital "ANNEX" in the body (for example "see the ANNEX", or "ANNEXE" in a French report) deletes every section after it on disk, so COVERAGE goes missing and the writer's text is lost.
- Prediction: a report whose VERDICT says "see the ANNEX for all items" followed by COVERAGE: finalize returns "missing section COVERAGE", and report.md now ends with "see the" followed by the annex (reproduced on a copy).
- Locator: object/ledger.py:1468-1470 (also reconcile at 1397)
- Fix: split only on a heading line matching `^#*\s*ANNEX\b` at the start of a line, and never overwrite the body if none is found.
## C02.7 An item id inside a label blocks finalize for good
- Mechanism: reconcile requires each kept id to appear exactly once in the annex, counting with ID_RE over the whole annex. The annex is generated by the ledger from labels and locations. A judge label or merge label that names another item ("same as K01.1 but ...") makes that id appear twice, and no writer rerun can change it, so finalize never returns ok.
- Prediction: a kept item labelled "gamma K01.1 related" makes finalize report "K01.1 appears 2 times in the annex" on every call (reproduced on a copy).
- Locator: object/ledger.py:1423-1427, 1225-1228
- Fix: count only the id column of each annex row, or refuse labels that contain ID_RE matches in _check_kept_shape.
## C02.8 A failed round inside a wave shifts later wave rounds
- Mechanism: `_wave` gives round ids 01, 02, 03 to angles A1, A2, A3. `fail` increments total_rounds but not the angle's rounds, so A1 stays untried. The due round becomes 02 on A1, while r02-candidates.md already holds A2's candidates. record then either refuses (angle mismatch) or files A2's output under A1's round.
- Prediction: `next --wave 3` then `fail --role judge`: next gives round 02 on A1, not A2 (reproduced on a copy).
- Locator: object/ledger.py:956-957 with 594-596
- Fix: on a failure during a wave, keep the wave's angle-to-round map in state, or make the failed angle's retry take the next free round after the wave.
## C02.9 stop does not end an EXPLAIN run: deepen still starts
- Mechanism: cmd_stop sets `interrupted` only on the investigations that exist, and in phase 2 it does not move to phase 3. _next then keeps returning verify and then deepen. deepen creates new investigations whose stop is None, so phase 1 rounds run again after the user interrupted.
- Prediction: EXPLAIN, 10 kept non-actionable items, `stop`: next = verify; after the verifications, next = deepen [K01.1, K01.2, K01.3]; a second `stop` still gives verify (reproduced on a copy).
- Locator: object/ledger.py:1059-1068 with 574-577
- Fix: store an `interrupted` flag in state; when it is set, _next skips deepen and goes to report once the verify queue is empty (or straight to report).
## C02.10 A confirmed user-ruled-out item never returns to the report
- Mechanism: verify_queue verifies user-ruled-out X items "so that a wrong exclusion can come back", but cmd_verified only stores the status. The item keeps state `rejected`, and _kept, the annex, recheck_evidence and reconcile all skip rejected items. An X item confirmed as a real cause is never shown in the report.
- Prediction: init with --ruled-out, verify X1 as confirmed: X1 still has state `rejected` and is absent from the annex and from summary "verified" (reproduced on a copy).
- Locator: object/ledger.py:631-635, 1006-1015
- Fix: in cmd_verified, when a USER-coded rejected item comes back confirmed or consistent, set its state to `kept` and note "user exclusion overturned".
## Other locations of a known item
