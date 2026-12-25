# Round 09 — A2 — candidates
Read: 1863/1863 (object/ledger.py 1621 lines, the part named for A2; object/SKILL.md 242 lines, for context)
## C09.1 "Blocked: none" line is recorded as a blocked source
- Mechanism: BLOCKED_RE captures any text after "Blocked:", and read_access returns "partial" whenever that list is non-empty (ledger.py:260, 267). apply_batch then records the text as a source not read (712-713). A generator that fills the template field literally ("Blocked: none", "Blocked: —", "Blocked: n/a") turns a complete, empty round into "unread". The angle never closes, two such rounds mark it blocked, and reconcile (1443-1449) then requires VERDICT to call the run incomplete and COVERAGE to count "1 source not read".
- Prediction: on a copy of the ledger, read_access("Read: 1621/1621 (ledger.py)\nBlocked: none") returns ('partial', [('none', '')]) (reproduced). A run whose generators write "Blocked: none" shows a sources entry named "none" in status.json and stops "incomplete (sources blocked)" even though everything was read.
- Locator: object/ledger.py:87 (also object/ledger.py:260, 267, 712-713)
- Fix: drop Blocked values that are empty or mean nothing (none, n/a, —, aucun, nothing), case-insensitively, before noting sources or computing access.
## C09.2 Finalize downgrade turns a refuted item into "consistent"
- Mechanism: recheck_evidence also re-checks refuted items, because NEEDS_EVIDENCE includes refuted (ledger.py:71, 1366). When the refuting quote is not found, cmd_finalize sets the status to "consistent" (1463). "Consistent" means the evidence agrees with the item, so a failed re-check of a refutation flips the verdict instead of weakening it. The item must leave RULED OUT (1421 flags it there) and comes back as a supported lead, sorted above refuted items in the annex (1218-1219).
- Prediction: a kept item with status "refuted" whose quote does not match its cited line comes out of finalize as "consistent", with the note "was refuted; evidence not found on re-check". Reconcile then reports "<id> is in RULED OUT but its status is consistent".
- Locator: object/ledger.py:1463 (also object/ledger.py:71, 1366, 1421)
- Fix: downgrade a refuted item to "untestable" (or clear its verification), never to "consistent".
## C09.3 Sub-cause verification reserve held when deepening is unaffordable
- Mechanism: verify_queue holds back max_verifications//3 whenever a deepen candidate exists (ledger.py:627-630). But _deepen_candidates ignores rounds, and _next deepens only if _rounds_left >= 2 × candidates (576). When rounds are short, for example a quick run whose phase 1 ended on budget (rounds_left 0), deepening can never happen, yet the reserve still keeps depth-0 items out of the queue. The queue empties, phase 3 starts, and the reserved verifications are never used.
- Prediction: take an EXPLAIN run with a confirmed non-actionable item and rounds_left < 2 × candidates. Any verify action computed after that item is confirmed (after extend, known, a merge relabel, or between sequential batches) holds depth-0 items to left − max_verifications//3. The run reaches phase 3 with verifications_used < max_verifications, no deepen, and depth-0 items still "not verified".
- Locator: object/ledger.py:627-630 (also object/ledger.py:576, 652-663)
- Fix: set the reserve to 0 unless the same test as _next (_rounds_left >= MIN_SUB_ROUNDS × candidates) holds.
## C09.4 extend never resumes sub-investigations stopped on budget
- Mechanism: cmd_extend resets only investigations[0]: stop set to None and a new round_limit (ledger.py:1074-1081). Sub-investigations stopped on "budget" keep their stop and their absolute round_limit (1044). _deepen_candidates also skips their parent items as already opened (653). So no path ever gives these branches the new rounds. In EXPLAIN, "continue" after the recursion ran out of budget re-runs only the root, which is often already saturated, and the granted rounds go unused.
- Prediction: in an EXPLAIN run with I1 stopped on "budget", no `next` after `extend` ever returns a round with investigation I1. I1.stop stays "budget" in status.json, and total_rounds grows only by root rounds.
- Locator: object/ledger.py:1074-1081 (also object/ledger.py:1044, 653)
- Fix: in extend, also clear the stop of every investigation stopped on "budget" and give it a fresh slice of round_limit.
## C09.5 Noisy blind draw certifies saturation
- Mechanism: in apply_batch, every readable blind outcome other than "unread" goes to the final branch (ledger.py:816-823), and that includes "noisy". That branch sets blind_checked_at = closures, and schedule then stops on "saturation" (356-362). A blind draw whose candidates are all NOMECH/NOTEST/OFFTOPIC proves nothing: angles need two noisy rounds to close (805-808). Yet it counts as "the blind draw found nothing new".
- Prediction: in a standard run where the blind round's verdicts are all quality codes, the next action is phase-1-done with stop "saturation" and coverage_estimate "blind draw returned nothing judgeable", with no second blind draw.
- Locator: object/ledger.py:816-823 (also object/ledger.py:371, 356-362)
- Fix: on a noisy blind outcome, leave blind_checked_at unchanged so that another blind draw is due, and never conclude saturation from it.
## C09.6 Unparsed candidate headers count as a dry round that closes the angle
- Mechanism: candidates are only the lines that match `^##\s+C\d+\.\d+` (ledger.py:81, 703). A file whose items use "### C09.1", "## 1." or bold ids yields zero candidates. With an empty verdict list, _validate passes and _classify returns "dry" (369-370), which closes the angle (803-804). The generator's required "ZERO ITEMS" line is the only positive sign of an empty answer, and the ledger never checks it.
- Prediction: CANDIDATE_RE.findall("### C09.1 Title") returns [] (reproduced). A candidates file with items under "### C09.1" headers, an empty verdicts list and a full Read line is accepted by record with outcome "dry", and the angle is closed.
- Locator: object/ledger.py:703 (also object/ledger.py:81, 369-370, 803-804)
- Fix: when no candidate is parsed, refuse record unless the file contains a ZERO ITEMS line.
## C09.7 Judge failure discards valid candidates and charges a round
- Mechanism: `fail --role judge` takes the same branch as a generator failure (ledger.py:951-966). total_rounds and failed_in_a_row go up, and rNN-candidates.md is renamed to .failed. The generator's output was valid but is thrown away, and the next `next` schedules a new generator on the same angle under a new round id. So each judge failure costs a generator call and a budget round, and two judge failures in a row stop phase 1 as "failed (PHASE 1)".
- Prediction: after `fail --role judge`, rounds/ holds rNN-candidates.md.failed, `next` returns a round on the same angle numbered NN+1, and counters.total_rounds is one higher with nothing kept.
- Locator: object/ledger.py:951-966
- Fix: for role judge, keep the candidates file and the round id, log the failure without consuming a round, and re-run only the judge.
## C09.8 Two-round minimum per branch is below the inherited angle count
- Mechanism: _next and cmd_deepen accept a branch with MIN_SUB_ROUNDS = 2 rounds (ledger.py:55, 576, 1031-1033). Each sub-investigation inherits every root angle by default (1034-1035), and init requires at least 3 angles (385). Saturation needs one round per angle plus an angle-gap round, and a blind draw in standard and deep. A branch given 2 or 3 rounds cannot even try every angle, so it must stop on "budget".
- Prediction: in an EXPLAIN run with 4 or more root angles, deepened with rounds_each 2 or 3, every sub-investigation ends with stop "budget" and at least one angle at 0 rounds in status.json.
- Locator: object/ledger.py:55 (also object/ledger.py:576, 1031-1035, 385)
- Fix: require a share of at least len(angles) + 1 (+1 with blind draw), and deepen fewer items when that does not fit.
## C09.9 extend --angle on an existing name discards the new scope
- Mechanism: in cmd_extend, an --angle whose name matches an existing angle only calls _reopen (ledger.py:1084-1087), and the scope given with it is dropped. "Dig into X | narrower scope" on an existing angle reopens the same scope that already ran dry. The next round gets the same scope and closes the angle again.
- Prediction: after `extend --angle "<existing name> | new scope"`, state.json still holds the old scope, `next` returns the old scope, and the following round is dry.
- Locator: object/ledger.py:1084-1087
- Fix: when the name exists and a scope is given, replace (or extend) the angle's scope and log the change.
## C09.10 Read total is self-reported and never checked against the snapshot
- Mechanism: read_access compares N with the generator's own M (ledger.py:264-269). The ledger holds the snapshot file list (433) but never computes how much was scheduled. A generator that skips a file and counts only what it opened reports "full". One that counts an extra file reports "partial". The same round on the same content can therefore be "dry" or "unread" depending on how the generator counts, which breaks "same input, same procedure" and "saturation is earned".
- Prediction: object/ in this run now holds a file that is not in the snapshot list: object/__pycache__/ledger.cpython-313.pyc (mtime 14:04:18, init 13:43, 439 lines per wc). `wc -l` over object/ gives 2659, while the snapshot files sum to 2220. Generators that count the .pyc report partial for the same scheduled content where others report full.
- Locator: object/ledger.py:264-269 (also object/ledger.py:433, 792)
- Fix: compute the expected line count from the snapshot (or the scheduled part), and treat a Read line below it, or naming files outside it, as partial.
## Other locations of a known item
- K07.1: object/ledger.py:1041-1044 — deepen creates sub-investigations with parts=None, so every sub-investigation round on a parted object gets the whole object.
- K06.9: object/__pycache__/ledger.cpython-313.pyc — created 14:04:18, 21 min after init. The snapshot is left writable by cmd_init (object/ledger.py:389-402) and did change during this run.
- K07.5: object/ledger.py:967-974 — `fail --role verifier` sets not-verified-tool with needs_reverify False, so verify_queue (634) never retries the item, even with budget left or after extend.
- K05.10: object/ledger.py:824-829 — a blind draw's kept item reopens its angle even when that angle is "blocked" and its source is still unread.
