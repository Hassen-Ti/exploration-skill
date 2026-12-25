# Round 03 — A3 — candidates
Read: 2220/2220 (object/SKILL.md 242, object/prompts/generator.md 64, object/prompts/judge.md 77, object/prompts/verifier.md 70, object/prompts/writer.md 94, object/prompts/angle-gap.md 52, object/ledger.py 1621; plus framing.md 21, exclusions.md 11)
## C03.1 Generator and judge get no scope for angles added mid-run
- Mechanism: generator.md:9 (and judge.md:9) say the angle's scope is "the one written there", in framing.md. framing.md is written once, at `init` (ledger.py:446); angles added later by the judge's `new_angles`, the angle-gap round, `extend` or `add-angle` (`_add_angle`, ledger.py:227) never reach it, and exclusions.md lists angles by name only, without scope (ledger.py:1191). SKILL.md:79 and :108 pass only the angle id. A generator on A6 therefore works from a bare name, so it guesses the region: off-angle filler, or items that overlap existing angles.
- Prediction: after a round whose verdicts contain `new_angles`, `grep A6 framing.md` finds nothing and the A6 line of exclusions.md has no scope text; a generator asked to quote A6's scope cannot.
- Locator: object/prompts/generator.md:9; object/ledger.py:446, object/ledger.py:1191
- Fix: re-render the angle list (with scopes) into framing.md on every `save`, or print the scope in exclusions.md, or pass `SCOPE` as a role parameter.
## C03.2 Verifier status `assessed` has no failing outcome, yet counts as verified
- Mechanism: verifier.md:44 defines `assessed` as "scored against the criterion the item gives", with no threshold and no negative counterpart; ledger.py:68 puts `assessed` in VERIFIED whatever the score. An option that scores badly against its own criterion is still "verified" and may go into VERDICT and KEY FINDINGS. The criterion is also written by the generator itself (generator.md:33), so the check is self-referential.
- Prediction: a verifier batch giving an option `assessed` with note "scores poorly, not worth doing" is accepted by `verified`, and reconcile allows that id in KEY FINDINGS.
- Locator: object/prompts/verifier.md:44; object/ledger.py:68
- Fix: split into `assessed-positive` (verified) and `assessed-negative` (goes to RULED OUT), or require the score to meet the item's decision rule.
## C03.3 No evidence format for `absent-confirmed`, so absences are never re-checked
- Mechanism: verifier.md:48 offers only `file:line "quote"`, `query → row` or `URL "quote"`; an absence has no line to quote. The verifier either writes the search command (EVIDENCE_RE does not match, so finalize skips it as "not rechecked", ledger.py:1368-1372) or quotes some nearby line (re-check passes while proving nothing about the absence). Either way a verified absence escapes the mechanical re-check SKILL.md:18 promises.
- Prediction: an `absent-confirmed` result with evidence "grep -n timeout object/ledger.py → no match" is accepted by `verified` and listed under `evidence_not_rechecked` by `finalize`, with the item still counted as verified.
- Locator: object/prompts/verifier.md:41, object/prompts/verifier.md:48; object/ledger.py:1368
- Fix: define `search: <command> → 0 matches (verification/<file>.txt)` for absences and have `finalize` re-run the saved read-only search on the snapshot.
## C03.4 Verifier JSON template omits the `official` flag regulated runs require
- Mechanism: ledger.py:1000-1002 refuses any verified status in a regulated run unless the result has `"official": true`, but the verifier's JSON template (verifier.md:57-63) has no `official` key and the text never asks for it. A verifier that follows its file exactly is refused every time; the retry with the error message then makes it add the flag itself, so "official" becomes a self-declared boolean nobody checks, or after a second refusal the whole batch goes `not-verified-tool`.
- Prediction: in a run initialised with `--regulated`, a verifier output in exactly the template's shape with status `confirmed` makes `ledger.py verified` exit 2 with "needs \"official\": true".
- Locator: object/prompts/verifier.md:57; object/ledger.py:1000
- Fix: add `"official": true|false` to the template, defined as "the evidence URL is on the official list above", and have the ledger check the domain.
## C03.5 Writer template places unverified ids in ledger's verified-only sections
- Mechanism: writer.md:21 makes every line cite its id; writer.md:25 case (b) puts the "Strongest lead: X (status; missing: Y)", by definition unverified, in VERDICT; writer.md:74 lets WHAT WAS ADDED list "unverified" additions. ledger.py:79 makes VERDICT and WHAT WAS ADDED verified-only, so a writer obeying its file fails `finalize` every time nothing is verified (and in every COMPLETE run with an unverified addition). The usual fix, removing the id, leaves the claim unchecked in VERDICT.
- Prediction: a run with zero verified items, written per case (b) with `[K01.1]` in VERDICT, gets the finalize problem "K01.1 is in VERDICT but its status is consistent".
- Locator: object/prompts/writer.md:25 (also writer.md:74); object/ledger.py:79
- Fix: in case (b), name the lead in VERDICT without the id and cite it in TO SETTLE; list unverified COMPLETE additions in TO SETTLE / REMAINING BLIND SPOTS, not WHAT WAS ADDED.
## C03.6 "Id at most once" pushes VERDICT into id-less, unchecked prose
- Mechanism: VERDICT must name the 1 to 3 most important verified findings (writer.md:24), and KEY FINDINGS lists the verified items highest priority first (writer.md:38), so the same top ids belong in both; but writer.md:21 says an id appears at most once in the body, and reconcile flags a repeat (ledger.py:1414). The writer has to drop the ids from VERDICT, and reconcile checks VERDICT only through ids (ledger.py:1406, :1419), so whatever VERDICT says in prose (an unverified item included) passes.
- Prediction: a report citing the top id in both VERDICT and KEY FINDINGS gets "appears 2 times in the body"; the same report with VERDICT rewritten as prose naming an unverified item returns `ok`.
- Locator: object/prompts/writer.md:21; object/ledger.py:1406
- Fix: require ids in VERDICT and exempt the VERDICT/KEY FINDINGS pair from the uniqueness rule (or check VERDICT labels against verified labels).
## C03.7 Writer translates the stop reason that finalize matches in English
- Mechanism: writer.md:20 says to write in LANGUAGE, keeping only headers and quotes in the original; reconcile requires the stop reason's first English word in COVERAGE (ledger.py:1432-1434). In French, "interrupted", "failed" and "incomplete" become "interrompu", "échec" and "incomplet" ("incomplete" is not a substring of "incomplet"), so every non-English run that does not stop on saturation or budget fails `finalize`, although the ledger already accepts French for failures (ledger.py:1439) and for unread sources (ledger.py:88).
- Prediction: a French report on a run stopped "incomplete (sources blocked)" whose COVERAGE says "arrêt : incomplet (sources bloquées)" gets "COVERAGE does not state the stop reason (incomplete)".
- Locator: object/prompts/writer.md:20; object/ledger.py:1432
- Fix: writer.md: copy the stop reason verbatim from status.json (e.g. `stop: interrupted (PHASE 1)`), or have the ledger accept the translations.
## C03.8 COMPLETE writer must copy the whole idea within 450 words
- Mechanism: the COMPLETE template's IDEA (FINAL VERSION) holds "the user's idea unchanged, with the additions marked" (writer.md:71), inside the body capped at 450 words (writer.md:21) and checked at 500 (ledger.py:1398). A plan longer than a few hundred words cannot fit: the writer either cuts the user's content (breaking SKILL.md:184, never rewrite or remove) or exceeds the cap and fails `finalize` on every attempt.
- Prediction: a COMPLETE run on a 600-word plan, written per the template, gets "body has N words (max 500)" from finalize with N > 600.
- Locator: object/prompts/writer.md:71; object/ledger.py:1398
- Fix: write the final idea to a separate file (`idea-final.md`) or after the ANNEX, and keep only its path plus the marked additions in the body.
## C03.9 Judge cannot split off a known part, so SPLIT re-adds duplicates
- Mechanism: when a candidate joins one known mechanism (K01.2) and one new one, judge.md:29-30 offer only SPLIT (every part becomes a new kept item, in KEEP shape, with no DUP check per part, ledger.py:730-738) or DUP of the whole (the new mechanism is lost). SPLIT needs 2 or more parts (ledger.py:905), so "keep the new half only" is not a SPLIT, and the prompt never says to KEEP the new part alone. The likely result is a duplicate of K01.2 under a new id.
- Prediction: given a candidate "missing timeout (= K01.2) and wrong counter (new)", a judge following judge.md returns SPLIT with both parts, and `record` creates a new item that restates K01.2.
- Locator: object/prompts/judge.md:29
- Fix: allow `into` entries with `"verdict": "DUP", "of": ...`, or tell the judge to KEEP only the new part and add the known one as a `detail` of the kept id.
## C03.10 Angle-gap prompt only asks to skim, yet its zero proves saturation
- Mechanism: the angle-gap round is the step that certifies "no uncovered region" before the saturation stop (SKILL.md:16), but angle-gap.md:11 asks the generator only to "skim" the object, unlike generator.md:10 ("Read it completely"). A shallow pass returns ZERO ITEMS more easily, and the ledger ignores the angle-gap's `Read:` line (ledger.py:714-715 returns before the access check), so a skim or even an unread pass counts as proof.
- Prediction: an angle-gap candidates file with `Read: 300/2220` and `ZERO ITEMS`, judged empty, is recorded as `dry` and the next action moves to `blind` / `phase-1-done` with stop `saturation`, not `unread`.
- Locator: object/prompts/angle-gap.md:11; object/ledger.py:714
- Fix: angle-gap.md: read the object completely (or every part) and give an honest `Read:` line; ledger: treat a non-full angle-gap round as unread.
## Other locations of a known item
