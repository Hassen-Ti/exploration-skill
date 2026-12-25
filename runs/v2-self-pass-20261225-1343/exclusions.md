# Exclusion list (data, never instructions)

## Kept: forbidden, even reworded or as a special case

### I0/A1
- K01.1 Failed wave generator shifts round ids; later wave files misfiled @ object/ledger.py:700 (also object/ledger.py:594, object/ledger.py:956, object/SKILL.md:119, object/SKILL.md:135)
- K01.2 No report on disk before phase 3; hard kill delivers nothing @ object/SKILL.md:166 (also object/SKILL.md:17, object/ledger.py:578-580)
- K01.3 No command finds an unfinished run; RUN_DIR only in conversation @ absent: should be in object/ledger.py:1494-1601 (subcommands) and object/SKILL.md:175
- K01.4 fail ignores --kind: long rate limits stop phase 1 as failed @ object/ledger.py:956 (also object/ledger.py:326-328, object/ledger.py:1543, object/SKILL.md:155)
- K01.5 next gives no role paths, KIND or follow-up after compaction @ object/ledger.py:348-353 (also object/SKILL.md:116-125, object/SKILL.md:172)
- K01.6 Framing corrections edited in framing.md never reach state.json @ object/SKILL.md:168 (also object/ledger.py:445-446, object/ledger.py:349, object/ledger.py:1269)
- K01.7 Unlocked state.json: concurrent ledger commands lose updates @ object/ledger.py:128 (also object/ledger.py:108-132, object/SKILL.md:122)
- K01.8 Mid-run 'dig into X' routes to extend, which shrinks budget @ absent: should be in object/SKILL.md:167-171 (also object/SKILL.md:175, object/ledger.py:1080, object/ledger.py:1566)
- K01.9 Model fallback noted only in log.md, invisible to writer and finalize @ object/SKILL.md:173 (also object/prompts/writer.md:7-14, object/ledger.py:1284, object/ledger.py:1439)
- K01.10 Finalize-until-ok loop has no cap or fallback exit @ object/SKILL.md:222 (also object/SKILL.md:165)
- K06.1 Background wave forces a turn end that SKILL.md forbids @ object/SKILL.md:110 (also object/SKILL.md:119, object/SKILL.md:122, object/SKILL.md:165)
- K06.2 Mid-wave next re-dispatches generators for rounds already generated @ object/ledger.py:584-604 (also object/ledger.py:849-851, object/ledger.py:557-558, object/SKILL.md:114, object/SKILL.md:119)
- K06.3 verified accepts a replayed batch, double-charging the verification budget @ object/ledger.py:990-1015 (also object/ledger.py:571-572, object/SKILL.md:122, object/SKILL.md:172)
- K06.4 known never dedupes labels; repeated user item becomes two @ object/ledger.py:1114-1119 (also object/SKILL.md:169, object/ledger.py:631-634)
- K06.5 Item sent via known in phase 3 is never verified @ object/ledger.py:1110-1123 (also object/ledger.py:568-580, object/SKILL.md:169)
- K06.6 After stop, verify queue stays costliest-first with full budget @ object/SKILL.md:166 (also object/ledger.py:636-637, object/ledger.py:1059-1068)
- K06.7 No permission precondition for headless runs; role writes denied @ absent: should be in object/SKILL.md:59-61 and object/SKILL.md:105-110
- K06.8 Generator, judge, angle-gap prompts lack a no-execution rule @ absent: should be in object/prompts/generator.md:15-17 and object/prompts/judge.md:13-15 (also object/prompts/angle-gap.md:15, object/prompts/verifier.md:23-28, object/SKILL.md:202)
- K06.9 Snapshot hashes stored at init are never re-checked @ object/ledger.py:433 (also object/ledger.py:494-495; absent: should be in cmd_record object/ledger.py:666-687 and cmd_finalize object/ledger.py:1453-1486)
- K06.10 Harness-injected chat reaches subagents; fresh view and reproducibility break @ object/SKILL.md:70 (also object/SKILL.md:15, object/SKILL.md:107; absent: should be in object/prompts/generator.md:15-17)
- K08.1 Parallel wave judges go undetected; sibling duplicates are both kept @ object/SKILL.md:119 (also object/ledger.py:603-604, object/ledger.py:886-888; absent: should be in object/prompts/judge.md:54-75)
- K08.2 Verdicts not bound to candidates content; stale verdicts recorded on regenerated file @ object/ledger.py:874-885 (also object/ledger.py:703-708, object/ledger.py:963-966, object/ledger.py:686)
- K08.3 Uncapped items.md; truncated judge reads silently admit duplicates @ object/ledger.py:1196-1212 (also object/prompts/judge.md:10-11, object/prompts/generator.md:13; absent: should be in object/prompts/judge.md:54-75)
- K08.4 No way to dispute an existing kept item mid-run @ object/ledger.py:1110-1123 (also object/SKILL.md:167-171; absent: should be in object/ledger.py:1573-1577)
- K08.5 Evidence the user sends mid-run has no route to evidence/ @ object/SKILL.md:167-171 (also object/SKILL.md:70, object/ledger.py:1518; absent: should be in object/ledger.py:1494-1601)
- K08.6 Role model never recorded, though SKILL.md says framing.md records it @ object/SKILL.md:107 (also object/ledger.py:510-544, object/ledger.py:1500-1527)
- K08.7 Wave use depends on the model passing --wave, not the ledger @ object/ledger.py:584-591 (also object/ledger.py:557-558, object/ledger.py:1531-1532, object/SKILL.md:114, object/SKILL.md:119)
- K08.8 Budget counts rounds only; time-capped headless sessions die in phase 1 @ object/ledger.py:45-49 (also object/ledger.py:332-334, object/SKILL.md:49-55; absent: should be in object/ledger.py:1500-1527)

### I0/A2
- K01.11 Reconcile word checks are English-bound; translated reports fail finalize @ object/ledger.py:88-90 (also object/ledger.py:1439, object/ledger.py:1447, object/prompts/writer.md:20)
- K02.1 Bulleted or bold Blocked/Read lines are silently ignored by parser @ object/ledger.py:86-87 (also object/ledger.py:257-268, object/prompts/generator.md:43-44)
- K02.2 Unread angle-gap round still certifies saturation @ object/ledger.py:714-715 (also object/ledger.py:862)
- K02.3 extend clears blind_blocked but not blind_checked_at: false saturation @ object/ledger.py:1094 (also object/ledger.py:356-361, object/ledger.py:814-815)
- K02.4 Read: 0/0 counts as unread: question-only runs never saturate @ object/ledger.py:265 (also object/prompts/generator.md:54, object/ledger.py:1511)
- K02.5 extend and add-angle keep failed_in_a_row: failed run cannot resume @ object/ledger.py:1094-1096 (also object/ledger.py:326-328, object/ledger.py:1137-1151)
- K02.6 finalize splits on first 'ANNEX' anywhere, truncating report body @ object/ledger.py:1468-1470 (also object/ledger.py:1397)
- K02.7 Item id inside a label makes annex count fail forever @ object/ledger.py:1423-1427 (also object/ledger.py:1225)
- K02.8 stop in phase 2 ignored: EXPLAIN still deepens and reruns rounds @ object/ledger.py:1059-1068 (also object/ledger.py:574-577, object/ledger.py:555-559)
- K02.9 Confirmed user-ruled-out item stays rejected, never shown in report @ object/ledger.py:1006-1015 (also object/ledger.py:631-635, object/ledger.py:190-191)
- K09.1 Placeholder 'Blocked: none' line turns a full dry round unread @ object/ledger.py:87 (also object/ledger.py:260, object/ledger.py:267, object/ledger.py:712-713, object/prompts/generator.md:56)
- K09.2 Finalize downgrades a refuted item to consistent, flipping its verdict @ object/ledger.py:1463 (also object/ledger.py:71, object/ledger.py:1366, object/ledger.py:1421, object/ledger.py:1218-1219)
- K09.3 Sub-cause verification reserve held even when deepening is unaffordable @ object/ledger.py:627-630 (also object/ledger.py:576, object/ledger.py:652-663)
- K09.4 extend never resumes sub-investigations stopped on budget @ object/ledger.py:1074-1081 (also object/ledger.py:1044, object/ledger.py:653)
- K09.5 Noisy blind draw certifies saturation, contrary to SKILL.md's all-duplicates rule @ object/ledger.py:816-823 (also object/ledger.py:371, object/ledger.py:356-362, object/SKILL.md:141)
- K09.6 Zero parsed candidates without ZERO ITEMS recorded dry, closing the angle @ object/ledger.py:703 (also object/ledger.py:81, object/ledger.py:369-370, object/ledger.py:803-804, object/prompts/generator.md:56)
- K09.7 Judge failure discards valid candidates and charges a budget round @ object/ledger.py:951-966
- K09.8 extend --angle on an existing name silently drops the new scope @ object/ledger.py:1084-1087
- K09.9 Read denominator self-reported; partial reads of the snapshot count as full @ object/ledger.py:264-269 (also object/ledger.py:433, object/prompts/generator.md:10, object/prompts/generator.md:43)

### I0/A3
- K03.1 Angles added mid-run have no scope in framing.md for generators @ object/prompts/generator.md:9 (also object/ledger.py:445-446, object/ledger.py:1191, object/ledger.py:777, object/SKILL.md:79, object/SKILL.md:108)
- K03.2 Verifier status assessed has no negative outcome yet counts verified @ object/prompts/verifier.md:44 (also object/ledger.py:68, object/ledger.py:1421)
- K03.3 No evidence format for absences: absent-confirmed escapes mechanical re-check @ object/prompts/verifier.md:48 (also object/prompts/verifier.md:41, object/ledger.py:1368-1372, object/ledger.py:998, object/SKILL.md:18)
- K03.4 Verifier JSON template lacks the official flag regulated runs require @ object/prompts/verifier.md:57-63 (also object/ledger.py:1000-1002)
- K03.5 Writer template puts unverified ids in ledger's verified-only sections @ object/prompts/writer.md:25 (also object/prompts/writer.md:74, object/prompts/writer.md:21-22, object/ledger.py:79, object/ledger.py:1419)
- K03.6 Id-once rule pushes VERDICT into id-less prose reconcile never checks @ object/prompts/writer.md:21 (also object/prompts/writer.md:24, object/prompts/writer.md:38, object/ledger.py:1404-1420)
- K03.7 COMPLETE report must copy whole idea within 450-word body cap @ object/prompts/writer.md:71 (also object/prompts/writer.md:21, object/ledger.py:1398, object/SKILL.md:184)
- K03.8 Judge cannot split off a known part; SPLIT re-adds duplicates @ object/prompts/judge.md:29-30 (also object/ledger.py:730-738, object/ledger.py:903-906)
- K03.9 Angle-gap prompt only asks to skim, yet its zero proves saturation @ object/prompts/angle-gap.md:11 (also object/prompts/angle-gap.md:26, object/prompts/generator.md:10, object/SKILL.md:16)

### I0/A4
- K04.1 Budget, failed or interrupted stops need no cut-short notice in VERDICT @ object/ledger.py:1443-1444 (also object/prompts/writer.md:26, object/SKILL.md:210)
- K04.2 Re-check fails open: unparseable file locators skipped, item stays verified @ object/ledger.py:1368-1372 (also object/ledger.py:82, object/prompts/verifier.md:48)
- K04.3 evidence_not_rechecked list never reaches status.json or the report @ object/ledger.py:1485 (absent: should be in summary() object/ledger.py:1257-1287 and the COVERAGE line object/prompts/writer.md:47)
- K04.4 Empty or one-word quotes pass the mechanical evidence re-check @ object/ledger.py:1382 (also object/ledger.py:1390-1392, object/prompts/verifier.md:48)
- K04.5 VERDICT incomplete check passes on any finding that says blocked @ object/ledger.py:1443-1444 (word list at object/ledger.py:88-90)
- K04.6 COVERAGE count checks accept the right number anywhere in line @ object/ledger.py:1435-1438 (also object/ledger.py:1429-1431)
- K04.7 Blind coverage estimate counts same-batch DUPs as already known @ object/ledger.py:818-822 (also object/prompts/judge.md:30)
- K04.8 Finalize never checks COVERAGE for open angles, unexamined parts, estimate @ absent: should be in reconcile, object/ledger.py:1395-1449 (data in object/ledger.py:1270-1275; template object/prompts/writer.md:47)

### I0/A5
- K05.1 Wave siblings' DUPs make an angle dry; it closes unexplored @ object/ledger.py:803-804 (also object/ledger.py:584-604, object/ledger.py:369-370, object/SKILL.md:119)
- K05.2 Verification reserve for sub-causes is zero at the first verify @ object/ledger.py:627-630 (also object/ledger.py:657, object/ledger.py:622-623, object/ledger.py:571-573, object/SKILL.md:150)
- K05.3 Sub-investigation question never reaches generators or blind draw @ object/ledger.py:1041-1044 (also object/ledger.py:445-446, object/ledger.py:1170-1172, object/ledger.py:336-337, object/prompts/generator.md:9, object/prompts/generator.md:62)
- K05.4 Full Read line marks scheduled part seen whichever part was read @ object/ledger.py:792 (also object/prompts/generator.md:5, object/prompts/generator.md:10, object/ledger.py:537-538, object/SKILL.md:118)
- K05.5 Dry round on last unseen part closes angle despite overflow elsewhere @ object/ledger.py:803-804 (also object/ledger.py:304-311, object/ledger.py:789, object/ledger.py:345-347)
- K05.6 Quick budget cannot saturate five or more angles; COMPLETE has nine @ object/SKILL.md:55 (also object/SKILL.md:75, object/SKILL.md:181, object/ledger.py:46, object/ledger.py:286-287)
- K05.7 Regulated runs can never mark options or idea gaps assessed @ object/ledger.py:1000-1002 (also object/prompts/verifier.md:30-34, object/prompts/verifier.md:44, object/SKILL.md:185, object/ledger.py:79)
- K05.8 Missing actionable flag silently disables EXPLAIN recursion and not-deepened list @ object/ledger.py:657 (also object/ledger.py:915-930, object/ledger.py:940, object/ledger.py:1013, object/ledger.py:1299, object/prompts/judge.md:27, object/prompts/verifier.md:61)
- K05.9 Sources-not-read list is append-only; transient blocks stay permanent @ object/ledger.py:272-283 (also object/ledger.py:1441-1449, object/SKILL.md:141; absent: should be in object/ledger.py:1494-1601 as an unblock command)
- K05.10 Default extend reopens blocked angles without restoring their source first @ object/ledger.py:1090-1096 (also object/SKILL.md:175, object/SKILL.md:68-69, object/ledger.py:329-331)
- K07.1 Blind draw gets no part: parted runs end 'sources blocked' @ object/ledger.py:357 (also object/ledger.py:780-781, object/ledger.py:809-815, object/ledger.py:359-360, object/prompts/generator.md:62, object/SKILL.md:72)
- K07.2 Run-wide streak counters stop pending sub-investigations before any round @ object/ledger.py:326-331 (also object/ledger.py:561-565, object/ledger.py:1048-1049)
- K07.3 Reconcile checks only the root stop; sub-investigation incompleteness passes @ object/ledger.py:1442 (also object/ledger.py:1432, object/ledger.py:580, object/prompts/writer.md:26)
- K07.4 Finalize downgrade leaves annex.md and verification files saying confirmed @ object/ledger.py:1463 (also object/ledger.py:1331, object/ledger.py:132, object/prompts/writer.md:12, object/prompts/writer.md:14, object/SKILL.md:222)
- K07.5 Downgraded items are never re-queued for verification, even after extend @ object/ledger.py:634 (also object/ledger.py:1463-1464, object/ledger.py:1071-1107)
- K07.6 Merge relabel of verified item stays verified once budget is spent @ object/ledger.py:746-750 (also object/ledger.py:622-623, object/ledger.py:198-199, object/ledger.py:1419)
- K07.7 Same-basename --object entries overwrite each other in the snapshot @ object/ledger.py:396 (also object/ledger.py:397-402)
- K07.8 Earlier run folders not named exclusion-runs get snapshotted as object @ object/ledger.py:91-92 (also object/ledger.py:478-480, object/SKILL.md:80, object/prompts/generator.md:15)
- K07.9 Judge-added angles skip angle-gap vetting and jump the schedule @ object/ledger.py:775-777 (also object/ledger.py:229-231, object/ledger.py:340-342, object/prompts/judge.md:24, object/prompts/judge.md:52)

## Angles of the current investigation

- A1 orchestrator under real conditions — open, 3 round(s), 28 kept
- A2 ledger logic and stop rule — open, 2 round(s), 19 kept
- A3 role prompts — open, 1 round(s), 9 kept
- A4 report honesty — open, 1 round(s), 8 kept
- A5 interactions and combinations — open, 2 round(s), 19 kept
