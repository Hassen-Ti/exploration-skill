"""Robustness tests for ledger.py: one test per defect found by the v2
traceability check (T1/T2) and by the v2 self-pass, written to fail first.

Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import subprocess
import sys
import unittest

from test_ledger import RunFixture, ledger, run


def _write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


class Base(RunFixture):

    def drain(self, verify=True):
        """Play dry rounds until phase 1 ends; verify everything as
        `consistent`; return the next action."""
        for _ in range(60):
            action = self.next()
            kind = action["action"]
            if kind == "round":
                self.play()
            elif kind == "angle-gap":
                self.play(kind="angles", angle=None)
            elif kind == "blind":
                self.play(kind="blind", angle="BLIND")
            elif kind == "verify" and verify:
                self.results([{"item": i, "status": "consistent"} for i in action["items"]],
                             name=f"V{self.state()['counters']['verifications_used']}")
            else:
                return action
        self.fail("drain did not end")

    def results(self, results, name="V1", **extra):
        path = os.path.join(self.run_dir, "verification", f"{name}.json")
        _write(path, json.dumps(dict({"batch": name, "results": results}, **extra)))
        return run("verified", self.run_dir, path)

    def keep(self, rnd, n, label, angle="A1", **extra):
        return dict({"candidate": f"C{rnd}.{n}", "verdict": "KEEP", "label": label,
                     "priority": 2, "cost": 1, "angle": angle,
                     "location": "object/object.md:2"}, **extra)

    def report(self, verdict="Nothing confirmed.", sections="", coverage_extra="",
               mode="explore"):
        run("status", self.run_dir)
        st = self.state()
        total = st["counters"]["total_rounds"]
        stop = st["investigations"][0]["stop"]
        kept = [i for i in st["items"] if i["state"] == "kept"]
        verified = sum(1 for i in kept if (i.get("verification") or {}).get("status")
                       in ledger.VERIFIED)
        text = (f"QUESTION\nQ?\n\nVERDICT\n{verdict}\n\n{sections}"
                f"COVERAGE\n{mode}, standard | {total} rounds, {stop} | verified "
                f"{verified} of {len(kept)} | not measured | {coverage_extra}\n\n"
                "ACTION\nDo it.\n\nANNEX — all items\n")
        _write(os.path.join(self.run_dir, "report.md"), text)
        return run("finalize", self.run_dir)


class TestParsing(Base):

    def test_bulleted_or_bold_access_lines_are_read(self):
        text = ("# Round 01\n- **Read:** 3/3 (object.md)\n* Blocked: https://x.org — 403\n"
                "ZERO ITEMS\n")
        access, blocked = ledger.read_access(text)
        self.assertEqual(access, "partial")
        self.assertEqual(blocked, [("https://x.org", "403")])
        self.assertEqual(ledger.read_access("**Read**: 3/3 (a)\n")[0], "full")
        self.assertEqual(ledger.read_access("Read: 1,621/1,621 (a)\n")[0], "full")
        self.assertEqual(ledger.read_access("Read: 1 621/2 220 (a)\n")[0], "partial")

    def test_unread_angle_gap_does_not_certify_saturation(self):
        for _ in range(3):
            self.play()
        code, data, err = self.play(kind="angles", angle=None, read="0/0")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["outcome"], "unread")
        self.assertEqual(self.next()["action"], "angle-gap")

    def test_question_only_run_can_saturate(self):
        self.run_dir = os.path.join(self.tmp.name, "noobj")
        code, _, err = run("init", self.run_dir, "--mode", "explore", "--question", "Q",
                           "--angle", "a", "--angle", "b", "--angle", "c")
        self.assertEqual(code, 0, err)
        code, data, _ = self.play(read="0/0")
        self.assertEqual(data["outcome"], "dry")
        code, data, _ = self.play(read="0/0", blocked=["https://x.org — 404"])
        self.assertEqual(data["outcome"], "unread")

    def test_part_must_be_named_in_the_read_line(self):
        self.run_dir = os.path.join(self.tmp.name, "parts")
        run("init", self.run_dir, "--mode", "explore", "--question", "Q",
            "--object", self.obj, "--angle", "a", "--angle", "b", "--angle", "c",
            "--part", "p1", "--part", "p2")
        code, data, _ = self.play(read_files="object.md")     # due part p1, not read
        self.assertEqual(data["outcome"], "unread")
        self.assertEqual(self.state()["investigations"][0]["angles"][0]["parts_seen"], [])

    def test_every_part_must_be_dry_before_closing(self):
        self.run_dir = os.path.join(self.tmp.name, "parts2")
        run("init", self.run_dir, "--mode", "explore", "--question", "Q",
            "--object", self.obj, "--angle", "a", "--angle", "b", "--angle", "c",
            "--part", "p1", "--part", "p2")
        self.play(keeps=10, read_files="p1")      # A1 on p1: rich, overflowing
        self.play(read_files="p1")                # A2 on p1: dry
        self.play(read_files="p1")                # A3 on p1: dry
        due = self.next()
        self.assertEqual((due["angle"], due["part"]), ("A1", "p2"))
        self.play(read_files="p2")                # A1 on p2: dry, but p1 was rich
        self.assertEqual(self.state()["investigations"][0]["angles"][0]["status"], "open")


class TestStopsAndResume(Base):

    def test_extend_after_unreadable_blind_draw_runs_a_new_blind_draw(self):
        for _ in range(3):
            self.play()
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND", read="0/0")
        self.play(kind="blind", angle="BLIND", read="0/0")
        self.assertTrue(self.state()["investigations"][0]["stop"].startswith("incomplete"))
        self.drain(verify=False)
        code, data, err = run("extend", self.run_dir)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.next()["action"], "blind")

    def test_extend_resumes_a_run_stopped_by_failures(self):
        run("fail", self.run_dir, "--role", "generator")
        run("fail", self.run_dir, "--role", "judge")
        self.assertEqual(self.state()["investigations"][0]["stop"], "failed (PHASE 1)")
        run("extend", self.run_dir)
        self.assertEqual(self.next()["action"], "round")

    def test_extend_never_shrinks_the_round_limit(self):
        self.drain()
        before = self.state()["investigations"][0]["round_limit"]
        run("extend", self.run_dir, "--profile", "quick")
        self.assertGreaterEqual(self.state()["investigations"][0]["round_limit"], before)

    def test_extend_reopens_blocked_angles_only_when_asked(self):
        for _ in range(6):
            due = self.next()
            if due["action"] != "round":
                break
            if due["angle"] == "A1":
                self.play(read="0/0")
            else:
                self.play()
        self.assertEqual(self.state()["investigations"][0]["angles"][0]["status"], "blocked")
        run("extend", self.run_dir)
        self.assertEqual(self.state()["investigations"][0]["angles"][0]["status"], "blocked")
        run("extend", self.run_dir, "--retry-blocked")
        self.assertEqual(self.state()["investigations"][0]["angles"][0]["status"], "open")

    def test_finalize_force_needs_three_failed_attempts(self):
        self.drain()
        _write(os.path.join(self.run_dir, "report.md"), "nothing useful\n")
        for _ in range(3):
            self.assertEqual(run("finalize", self.run_dir)[0], 1)
            if _ == 0:
                code, _d, err = run("finalize", self.run_dir, "--force")
                self.assertEqual(code, 2)
                self.assertIn("3", err)
        code, data, _ = run("finalize", self.run_dir, "--force")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["forced"])
        with open(os.path.join(self.run_dir, "report.md"), encoding="utf-8") as h:
            self.assertIn("RECONCILIATION FAILED", h.read())
        self.assertEqual(self.next()["action"], "done")


class TestWave(Base):

    def test_sibling_duplicates_in_a_wave_do_not_close_an_angle(self):
        self.next("--wave", "4")
        self.play(keeps=2)                                    # r01 A1: K01.1, K01.2
        code, data, err = self.play(dups=["K01.1", "K01.2"])  # r02 A2: only siblings
        self.assertEqual(code, 0, err)
        self.assertEqual(data["outcome"], "stale")
        self.assertEqual(data["angle_status"], "open")

    def test_a_failed_wave_member_keeps_the_plan(self):
        self.next("--wave", "4")
        run("fail", self.run_dir, "--role", "generator")      # r01 A1 failed
        due = self.next()
        self.assertEqual((due["round"], due["angle"]), ("02", "A2"))
        self.play()
        due = self.next()
        self.assertEqual((due["round"], due["angle"]), ("03", "A3"))


class TestEvidence(Base):

    def _one_kept(self):
        self.play(keeps=1)
        return self.drain(verify=False)

    def test_evidence_without_a_checkable_locator_is_downgraded(self):
        self._one_kept()
        self.results([{"item": "K01.1", "status": "confirmed", "evidence": "see the code"}])
        code, data, _ = self.report("[K01.1] matters.")
        self.assertEqual(data["downgraded"], ["K01.1"])

    def test_a_one_word_quote_is_not_enough(self):
        self._one_kept()
        self.results([{"item": "K01.1", "status": "confirmed",
                       "evidence": 'object/object.md:2 "the"'}])
        code, data, _ = self.report("[K01.1] matters.")
        self.assertEqual(data["downgraded"], ["K01.1"])

    def test_url_evidence_is_flagged_as_not_rechecked(self):
        self._one_kept()
        self.results([{"item": "K01.1", "status": "confirmed",
                       "evidence": 'https://example.org/doc "the budget is ten rounds"'}])
        code, data, _ = self.report("[K01.1] matters.")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["evidence_not_rechecked"], ["K01.1"])
        with open(os.path.join(self.run_dir, "status.json"), encoding="utf-8") as h:
            self.assertEqual(json.load(h)["evidence_not_rechecked"], ["K01.1"])
        with open(os.path.join(self.run_dir, "report.md"), encoding="utf-8") as h:
            self.assertIn("not re-checked", h.read())

    def test_absence_claims_are_rechecked(self):
        self.play(keeps=2)
        self.drain(verify=False)
        self.results([
            {"item": "K01.1", "status": "absent-confirmed",
             "evidence": 'absent: "budget is ten" in object/object.md'},
            {"item": "K01.2", "status": "absent-confirmed",
             "evidence": 'absent: "timeout" in object/object.md'}])
        code, data, _ = self.report("[K01.2] matters.")
        self.assertEqual(data["downgraded"], ["K01.1"])

    def test_regulated_official_only_for_outside_sources(self):
        st = self.state()
        st["regulated"] = True
        _write(os.path.join(self.run_dir, "state.json"), json.dumps(st))
        self.play(keeps=3)
        self.drain(verify=False)
        code, _, err = self.results([
            {"item": "K01.1", "status": "confirmed",
             "evidence": 'object/object.md:2 "the budget is ten rounds"'},
            {"item": "K01.2", "status": "assessed", "evidence": "criterion: cost < 1 day"}])
        self.assertEqual(code, 0, err)
        code, _, err = self.results([
            {"item": "K01.3", "status": "confirmed",
             "evidence": 'https://example.org "the budget is ten rounds"'}], name="V2")
        self.assertEqual(code, 2)
        self.assertIn("official", err)

    def test_assessed_no_belongs_in_ruled_out(self):
        self._one_kept()
        self.results([{"item": "K01.1", "status": "assessed-no",
                       "evidence": "criterion: costs more than it saves"}])
        code, data, _ = self.report("Nothing confirmed.",
                                    "RULED OUT\n- [K01.1] not worth it\n\n")
        self.assertEqual(code, 0, data)


class TestReconcile(Base):

    def test_annex_word_in_the_body_does_not_cut_the_report(self):
        self.drain()
        code, data, _ = self.report("Nothing confirmed; see the ANNEX below.")
        self.assertEqual(code, 0, data)

    def test_an_id_inside_a_label_does_not_break_the_annex(self):
        self.play(keeps=1)
        self.play(extra_verdicts=[self.keep("02", 1, "same flaw as K01.1 in the docs",
                                            angle="A2")])
        self.drain()
        code, data, _ = self.report()
        self.assertEqual(code, 0, data)

    def test_a_non_saturation_stop_must_open_the_verdict(self):
        self.run_dir = os.path.join(self.tmp.name, "budget")
        run("init", self.run_dir, "--mode", "explore", "--question", "Q",
            "--object", self.obj, "--angle", "a", "--angle", "b", "--angle", "c",
            "--max-total-rounds", "3")
        self.play(keeps=1)
        self.play(keeps=1)
        self.drain()
        self.assertEqual(self.state()["investigations"][0]["stop"], "budget")
        code, data, _ = self.report("Two leads.")
        self.assertTrue(any("VERDICT" in p and "budget" in p for p in data["problems"]))
        code, data, _ = self.report("[budget] Two leads, nothing confirmed.")
        self.assertEqual(code, 0, data)

    def test_blocked_word_in_a_finding_is_not_the_notice(self):
        for _ in range(3):
            self.play(read="0/0", blocked=["https://x.org — 403"])
        self.drain()
        code, data, _ = self.report("Nothing confirmed. One lead mentions a blocked port.",
                                    coverage_extra="1 source not read")
        self.assertEqual(code, 1)

    def test_coverage_counts_need_their_unit(self):
        self.drain()
        run("status", self.run_dir)
        total = self.state()["counters"]["total_rounds"]
        text = (f"QUESTION\nQ?\n\nVERDICT\nNothing confirmed.\n\nCOVERAGE\n{total} angles | "
                "saturation | 0 verified | not measured\n\nANNEX — all items\n")
        _write(os.path.join(self.run_dir, "report.md"), text)
        code, data, _ = run("finalize", self.run_dir)
        self.assertTrue(any("round count" in p for p in data["problems"]))
        self.assertTrue(any("verified count" in p for p in data["problems"]))

    def test_coverage_must_give_the_estimate_and_parts_not_examined(self):
        self.drain()
        run("status", self.run_dir)
        total = self.state()["counters"]["total_rounds"]
        text = (f"QUESTION\nQ?\n\nVERDICT\nNothing confirmed.\n\nCOVERAGE\n{total} rounds, "
                "saturation | verified 0 of 0\n\nANNEX — all items\n")
        _write(os.path.join(self.run_dir, "report.md"), text)
        code, data, _ = run("finalize", self.run_dir)
        self.assertTrue(any("coverage estimate" in p for p in data["problems"]))

    def test_verdict_may_repeat_a_finding_id(self):
        self.play(keeps=2)
        self.drain(verify=False)
        self.results([{"item": i, "status": "confirmed",
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}
                      for i in ("K01.1", "K01.2")])
        code, data, _ = self.report("[K01.1] matters most.",
                                    "KEY FINDINGS\n- [K01.1] first\n- [K01.2] second\n\n")
        self.assertEqual(code, 0, data)
        code, data, _ = self.report("[K01.1] matters most.",
                                    "KEY FINDINGS\n- [K01.2] second\n\n"
                                    "TO SETTLE\n- [K01.2] again\n\n")
        self.assertTrue(any("K01.2 appears 2 times" in p for p in data["problems"]))

    def test_verdict_must_cite_a_verified_id_when_there_is_one(self):
        self.play(keeps=1)
        self.drain(verify=False)
        self.results([{"item": "K01.1", "status": "confirmed",
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        code, data, _ = self.report("Something matters.",
                                    "KEY FINDINGS\n- [K01.1] first\n\n")
        self.assertTrue(any("VERDICT" in p and "verified" in p for p in data["problems"]))

    def test_fallback_model_must_be_reported(self):
        self.drain()
        code, _, err = run("note", self.run_dir, "judge r02 ran on a fallback model",
                           "--kind", "fallback")
        self.assertEqual(code, 0, err)
        code, data, _ = self.report()
        self.assertTrue(any("fallback" in p for p in data["problems"]))
        code, data, _ = self.report(coverage_extra="fallback: judge r02")
        self.assertEqual(code, 0, data)

    def test_confirmed_user_ruled_out_item_comes_back(self):
        self.run_dir = os.path.join(self.tmp.name, "ruled")
        run("init", self.run_dir, "--mode", "explore", "--question", "Q",
            "--object", self.obj, "--angle", "a", "--angle", "b", "--angle", "c",
            "--ruled-out", "the budget")
        self.drain(verify=False)
        self.results([{"item": "X1", "status": "confirmed",
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        code, data, _ = self.report()
        self.assertTrue(any("X1" in p for p in data["problems"]))
        code, data, _ = self.report("[X1] you ruled it out, but it is confirmed.")
        self.assertEqual(code, 0, data)
        with open(os.path.join(self.run_dir, "report.md"), encoding="utf-8") as h:
            self.assertIn("| X1 |", h.read())


class TestStateAndCommands(Base):

    def test_split_can_point_a_part_at_a_known_item(self):
        self.play(keeps=1)
        split = {"candidate": "C02.1", "verdict": "SPLIT", "into": [
            {"label": "new part", "priority": 2, "cost": 1, "angle": "A2"},
            {"of": "K01.1", "detail": "same as K01.1, in the docs"}]}
        code, data, err = self.play(extra_verdicts=[split])
        self.assertEqual(code, 0, err)
        self.assertEqual(data["kept_ids"], ["K02.1"])
        k011 = [i for i in self.state()["items"] if i["id"] == "K01.1"][0]
        self.assertTrue(any("docs" in d for d in k011["details"]))

    def test_blind_estimate_ignores_same_batch_duplicates(self):
        for _ in range(3):
            self.play()
        self.play(kind="angles", angle=None)
        code, _, err = self.play(kind="blind", angle="BLIND", keeps=1, dups=["C05.1"])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.state()["investigations"][0]["coverage_estimate"],
                         "0/1 blind items already known")

    def test_init_warns_when_the_budget_cannot_saturate(self):
        args = ["--mode", "explore", "--question", "Q", "--profile", "quick"]
        code, data, _ = run("init", os.path.join(self.tmp.name, "w5"), *args,
                            *sum([["--angle", n] for n in "abcde"], []))
        self.assertIn("warning", data)
        code, data, _ = run("init", os.path.join(self.tmp.name, "w4"), *args,
                            *sum([["--angle", n] for n in "abcd"], []))
        self.assertNotIn("warning", data)

    def test_blocked_source_can_be_resolved(self):
        run("blocked", self.run_dir, "https://x.org/doc", "--detail", "403")
        run("blocked", self.run_dir, "https://x.org/doc", "--resolved",
            "--detail", "copied to evidence/doc.html")
        self.assertEqual(run("status", self.run_dir)[1]["sources_not_read"], [])

    def test_find_lists_unfinished_runs(self):
        root = os.path.join(self.tmp.name, "proj")
        run("init", os.path.join(root, "exclusion-runs", "r1"), "--mode", "explore",
            "--question", "Q1", "--angle", "a", "--angle", "b", "--angle", "c")
        code, data, err = run("find", root)
        self.assertEqual(code, 0, err)
        self.assertEqual([r["question"] for r in data["runs"]], ["Q1"])

    def test_next_says_what_to_do(self):
        steps = " ".join(self.next()["do"])
        self.assertIn("prompts/generator.md", steps)
        self.assertIn("prompts/judge.md", steps)
        self.assertIn("KIND=items", steps)
        self.assertIn("record", steps)

    def test_reframe_updates_state_and_files(self):
        code, _, err = run("reframe", self.run_dir, "--scope", "A2 | a sharper scope",
                           "--question", "Q2?")
        self.assertEqual(code, 0, err)
        st = self.state()
        self.assertEqual(st["investigations"][0]["angles"][1]["scope"], "a sharper scope")
        self.assertEqual(st["investigations"][0]["question"], "Q2?")
        with open(os.path.join(self.run_dir, "exclusions.md"), encoding="utf-8") as h:
            self.assertIn("a sharper scope", h.read())
        with open(os.path.join(self.run_dir, "framing.md"), encoding="utf-8") as h:
            self.assertIn("Correction", h.read())

    def test_exclusions_give_every_angle_its_scope(self):
        with open(os.path.join(self.run_dir, "exclusions.md"), encoding="utf-8") as h:
            self.assertIn("first scope", h.read())

    def test_concurrent_commands_lose_nothing(self):
        procs = [subprocess.Popen([sys.executable, ledger.__file__, "known", self.run_dir,
                                   f"item {n}"], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.PIPE) for n in range(12)]
        for proc in procs:
            _, err = proc.communicate(timeout=60)
            self.assertEqual(proc.returncode, 0, err)
        users = [i for i in self.state()["items"] if i["id"].startswith("U")]
        self.assertEqual(len(users), 12)

    def test_provisional_report_exists_from_the_first_round(self):
        self.play(keeps=1)
        path = os.path.join(self.run_dir, "report.provisional.md")
        with open(path, encoding="utf-8") as h:
            text = h.read()
        self.assertIn("PROVISIONAL", text)
        self.assertIn("K01.1", text)


class TestSelfPassRound06(Base):
    """Defects the v2 self-pass found in its round 06 (orchestrator angle)."""

    def test_next_mid_wave_does_not_dispatch_a_generated_round_again(self):
        first = self.next("--wave", "3")
        self.assertEqual([r["round"] for r in first["rounds"]], ["01", "02", "03"])
        _write(os.path.join(self.run_dir, "rounds", "r01-candidates.md"), "Read: 1/1\n")
        again = self.next("--wave", "3")
        self.assertEqual([r["round"] for r in again["rounds"]], ["02", "03"])
        self.assertEqual(again["awaiting_judge"], ["01"])

    def test_a_batch_file_is_recorded_once(self):
        self.play(keeps=1)
        self.drain(verify=False)
        code, _, err = self.results([{"item": "K01.1", "status": "consistent"}])
        self.assertEqual(code, 0, err)
        code, _, err = self.results([{"item": "K01.1", "status": "consistent"}])
        self.assertEqual(code, 2)
        self.assertIn("already recorded", err)
        self.assertEqual(self.state()["counters"]["verifications_used"], 1)

    def test_known_does_not_add_the_same_item_twice(self):
        run("known", self.run_dir, "The budget")
        code, data, _ = run("known", self.run_dir, "the  budget")
        self.assertEqual(data["already"], "U1")
        self.assertEqual(len([i for i in self.state()["items"] if i["id"][0] == "U"]), 1)

    def test_known_after_the_last_check_is_still_verified(self):
        self.drain()
        self.assertEqual(self.state()["phase"], 3)
        run("known", self.run_dir, "a late item from the user")
        action = self.next()
        self.assertEqual(action["action"], "verify")
        self.assertIn("U1", action["items"])

    def test_after_stop_the_cheap_checks_come_first(self):
        self.play(extra_verdicts=[
            self.keep("01", 1, "dear", priority=3, cost=3),
            self.keep("01", 2, "cheap", priority=1, cost=1)])
        run("stop", self.run_dir)
        self.assertEqual(self.next()["items"][0], "K01.2")

    def test_an_object_changed_during_the_run_is_reported(self):
        self.drain()
        with open(os.path.join(self.run_dir, "object", "object.md"), "a",
                  encoding="utf-8") as h:
            h.write("edited\n")
        code, data, _ = self.report()
        self.assertEqual(data["snapshot_changed"], ["object/object.md"])
        self.assertTrue(any("changed" in p for p in data["problems"]))
        code, data, _ = self.report(coverage_extra="object changed: object.md")
        self.assertEqual(code, 0, data)


class TestSelfPassRound07(Base):
    """Defects the v2 self-pass found in its round 07 (interactions angle)."""

    def test_a_parted_run_gives_the_blind_draw_a_part(self):
        self.run_dir = os.path.join(self.tmp.name, "parts")
        run("init", self.run_dir, "--mode", "explore", "--question", "Q",
            "--object", self.obj, "--angle", "a", "--angle", "b", "--angle", "c",
            "--part", "p1", "--part", "p2")
        for _ in range(12):
            due = self.next()
            if due["action"] == "round":
                self.play(read_files=due["part"])
            elif due["action"] == "angle-gap":
                self.play(kind="angles", angle=None)
            else:
                break
        self.assertEqual(due["action"], "blind")
        self.assertEqual(due["part"], "p1")
        code, data, _ = self.play(kind="blind", angle="BLIND", read_files="p1")
        self.assertEqual(data["outcome"], "dry")

    def test_one_investigation_failing_does_not_stop_the_next(self):
        st = self.state()
        st["investigations"].append(dict(st["investigations"][0], id="I1", stop=None,
                                         depth=1, parent_item=None,
                                         round_limit=st["investigations"][0]["round_limit"]))
        _write(os.path.join(self.run_dir, "state.json"), json.dumps(st))
        run("fail", self.run_dir, "--role", "generator")
        run("fail", self.run_dir, "--role", "generator")
        nxt = self.next()
        self.assertEqual((nxt["action"], nxt["investigation"]), ("round", "I1"))

    def test_a_sub_investigation_stop_must_show_in_the_verdict(self):
        self.drain()
        st = self.state()
        st["investigations"].append(dict(st["investigations"][0], id="I1",
                                         stop="budget", depth=1))
        _write(os.path.join(self.run_dir, "state.json"), json.dumps(st))
        code, data, _ = self.report()
        self.assertTrue(any("[budget]" in p for p in data["problems"]))

    def test_a_downgraded_item_is_checked_again_after_extend(self):
        self.play(keeps=1)
        self.drain(verify=False)
        self.results([{"item": "K01.1", "status": "confirmed",
                       "evidence": 'object/object.md:2 "not in the file at all"'}])
        code, data, _ = self.report("[K01.1] matters.")
        self.assertEqual(data["downgraded"], ["K01.1"])
        with open(os.path.join(self.run_dir, "annex.md"), encoding="utf-8") as h:
            self.assertIn("consistent", h.read())
        run("extend", self.run_dir)
        action = self.drain(verify=False)
        self.assertEqual(action["action"], "verify")
        self.assertIn("K01.1", action["items"])

    def test_relabelling_a_verified_item_drops_its_status(self):
        self.play(keeps=1)
        self.drain(verify=False)
        self.results([{"item": "K01.1", "status": "confirmed",
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        run("extend", self.run_dir, "--angle", "delta | a fresh look")
        self.play(extra_verdicts=[{"candidate": f"C{self.next()['round']}.1",
                                   "verdict": "DUP", "of": "K01.1", "merge": True,
                                   "label": "a wider claim"}])
        item = [i for i in self.state()["items"] if i["id"] == "K01.1"][0]
        self.assertEqual(item["verification"]["status"], "consistent")

    def test_two_objects_with_the_same_name_are_both_kept(self):
        for d in ("a", "b"):
            os.makedirs(os.path.join(self.tmp.name, d))
            _write(os.path.join(self.tmp.name, d, "README.md"), f"{d}\n")
        rd = os.path.join(self.tmp.name, "same")
        code, data, err = run("init", rd, "--mode", "explore", "--question", "Q",
                              "--object", os.path.join(self.tmp.name, "a", "README.md"),
                              "--object", os.path.join(self.tmp.name, "b", "README.md"),
                              "--angle", "a", "--angle", "b", "--angle", "c")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["snapshot_files"], 2)
        self.assertEqual(sorted(os.listdir(os.path.join(rd, "object"))),
                         ["README.md", "b-README.md"])

    def test_an_earlier_run_inside_the_object_is_not_snapshotted(self):
        proj = os.path.join(self.tmp.name, "proj")
        old = os.path.join(proj, "runs", "old")
        os.makedirs(old)
        _write(os.path.join(proj, "code.py"), "x = 1\n")
        _write(os.path.join(old, "state.json"), "{}")
        _write(os.path.join(old, "framing.md"), "old\n")
        rd = os.path.join(self.tmp.name, "r2")
        code, data, err = run("init", rd, "--mode", "explore", "--question", "Q",
                              "--object", proj, "--angle", "a", "--angle", "b",
                              "--angle", "c")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["snapshot_files"], 1)

    def test_a_file_added_to_the_snapshot_is_reported(self):
        self.drain()
        _write(os.path.join(self.run_dir, "object", "scratch.txt"), "tmp\n")
        code, data, _ = self.report()
        self.assertEqual(data["snapshot_changed"], ["object/scratch.txt (added)"])

    def test_a_judge_made_angle_does_not_jump_the_queue(self):
        self.play(keeps=10, new_angles=[{"name": "delta", "scope": "fourth"}])
        self.play()
        self.play()
        due = self.next()
        self.assertEqual(due["angle"], "A1")              # overflowing, not the new A4
        with open(os.path.join(self.run_dir, "exclusions.md"), encoding="utf-8") as h:
            self.assertIn("added by a judge", h.read())


class TestSelfPassRound08(Base):
    """Defects the v2 self-pass found in its round 08 (orchestrator angle)."""

    def _age(self, name, seconds):
        path = os.path.join(self.run_dir, "rounds", name)
        old = os.path.getmtime(path) - seconds
        os.utime(path, (old, old))

    def test_a_judge_that_ran_before_the_previous_record_is_refused(self):
        self.next("--wave", "2")
        self.play(keeps=1)
        rnd = self.next()["round"]
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"),
               f"# Round {rnd}\nRead: 3/3 (object.md)\nZERO ITEMS\n")
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"), json.dumps(
            {"round": rnd, "kind": "items", "angle": "A2", "verdicts": []}))
        self._age(f"r{rnd}-candidates.md", 30)
        self._age(f"r{rnd}-verdicts.json", 20)
        code, _, err = run("record", self.run_dir)
        self.assertEqual(code, 2)
        self.assertIn("before the previous round", err)

    def test_verdicts_older_than_their_candidates_are_refused(self):
        rnd = self.next()["round"]
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"), json.dumps(
            {"round": rnd, "kind": "items", "angle": "A1", "verdicts": []}))
        self._age(f"r{rnd}-verdicts.json", 30)
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"),
               f"# Round {rnd}\nRead: 3/3 (object.md)\nZERO ITEMS\n")
        code, _, err = run("record", self.run_dir)
        self.assertEqual(code, 2)
        self.assertIn("older than the candidates", err)

    def test_a_judge_that_read_part_of_the_list_is_refused(self):
        rnd = self.next()["round"]
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"),
               f"# Round {rnd}\nRead: 3/3 (object.md)\nZERO ITEMS\n")
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"), json.dumps(
            {"round": rnd, "kind": "items", "angle": "A1", "verdicts": [],
             "read_exclusions": "40/120"}))
        code, _, err = run("record", self.run_dir)
        self.assertEqual(code, 2)
        self.assertIn("40/120", err)

    def test_the_user_can_dispute_a_kept_item(self):
        self.play(keeps=1)
        self.drain()
        code, data, err = run("dispute", self.run_dir, "K01.1", "--note", "not a bug")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["next"]["action"], "verify")
        with open(os.path.join(self.run_dir, "items.md"), encoding="utf-8") as h:
            self.assertIn("disputed by the user: not a bug", h.read())

    def test_mid_run_evidence_can_be_noted(self):
        code, _, err = run("note", self.run_dir, "evidence/log.txt: the user's log",
                           "--kind", "evidence")
        self.assertEqual(code, 0, err)

    def test_the_role_model_is_recorded(self):
        rd = os.path.join(self.tmp.name, "m")
        run("init", rd, "--mode", "explore", "--question", "Q", "--angle", "a",
            "--angle", "b", "--angle", "c", "--role-model", "the session model")
        with open(os.path.join(rd, "framing.md"), encoding="utf-8") as h:
            self.assertIn("Role model: the session model", h.read())

    def test_a_time_budget_stops_divergence_in_time(self):
        st = self.state()
        st["budget"]["max_minutes"] = 10
        st["started_at"] = st.get("started_at", 0) - 9 * 60 if st.get("started_at") else 0
        _write(os.path.join(self.run_dir, "state.json"), json.dumps(st))
        self.assertEqual(self.next()["action"], "report")
        self.assertEqual(self.state()["investigations"][0]["stop"], "budget (time)")

    def test_the_first_round_suggests_a_wave(self):
        self.assertEqual(self.next()["wave_hint"], "next --wave 3")


class TestSelfPassRound09(Base):
    """Defects the v2 self-pass found in its round 09 (ledger angle)."""

    def test_blocked_none_is_not_a_source(self):
        code, data, _ = self.play(blocked=["none"])
        self.assertEqual(data["outcome"], "dry")
        self.assertEqual(run("status", self.run_dir)[1]["sources_not_read"], [])

    def test_a_lost_refutation_is_not_consistent(self):
        self.play(keeps=1)
        self.drain(verify=False)
        self.results([{"item": "K01.1", "status": "refuted",
                       "evidence": 'object/object.md:2 "words that are not there"'}])
        self.report()
        item = [i for i in self.state()["items"] if i["id"] == "K01.1"][0]
        self.assertEqual(item["verification"]["status"], "untestable")

    def test_a_noisy_blind_draw_is_drawn_again(self):
        for _ in range(3):
            self.play()
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND", quality=3)
        self.assertEqual(self.next()["action"], "blind")

    def test_a_malformed_candidates_file_is_refused(self):
        rnd = self.next()["round"]
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"),
               f"# Round {rnd}\nRead: 3/3 (object.md)\n### Item one\n- Mechanism: m\n")
        _write(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"), json.dumps(
            {"round": rnd, "kind": "items", "angle": "A1", "verdicts": []}))
        code, _, err = run("record", self.run_dir)
        self.assertEqual(code, 2)
        self.assertIn("malformed", err)

    def test_a_judge_failure_keeps_the_candidates(self):
        rnd = self.next()["round"]
        cand = os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md")
        _write(cand, f"# Round {rnd}\nRead: 3/3 (object.md)\nZERO ITEMS\n")
        run("fail", self.run_dir, "--role", "judge")
        self.assertTrue(os.path.exists(cand))
        self.assertEqual(self.next()["round"], rnd)
        self.assertEqual(self.state()["counters"]["total_rounds"], 0)

    def test_extend_keeps_the_new_scope_of_an_existing_angle(self):
        self.drain()
        run("extend", self.run_dir, "--angle", "alpha | a sharper scope")
        self.assertEqual(self.state()["investigations"][0]["angles"][0]["scope"],
                         "a sharper scope")

    def test_a_read_total_below_the_snapshot_is_partial(self):
        code, data, _ = self.play(read="2/2")       # the object has 3 lines
        self.assertEqual(data["outcome"], "unread")

    def test_extend_resumes_sub_investigations_cut_by_the_budget(self):
        st = self.state()
        st["investigations"].append(dict(st["investigations"][0], id="I1", stop="budget",
                                         depth=1, parent_item=None))
        _write(os.path.join(self.run_dir, "state.json"), json.dumps(st))
        self.drain()
        run("extend", self.run_dir)
        self.assertIsNone(self.state()["investigations"][1]["stop"])


class TestSelfPassVerified(Base):
    """Items the v2 self-pass confirmed in phase 2, not covered above."""

    def test_an_id_inside_a_file_path_is_not_a_citation(self):
        self.play(keeps=1)
        self.drain(verify=False)
        self.results([{"item": "K01.1", "status": "confirmed",
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        code, data, _ = self.report(
            "[K01.1] matters.", "KEY FINDINGS\n- [K01.1] first → verification/V1-K01.1.txt:3\n\n")
        self.assertEqual(code, 0, data)

    def test_rate_limits_charge_no_round_and_stop_resumably(self):
        run("fail", self.run_dir, "--role", "generator", "--kind", "rate-limit")
        run("fail", self.run_dir, "--role", "generator", "--kind", "rate-limit")
        self.assertEqual(self.state()["counters"]["total_rounds"], 0)
        self.assertIsNone(self.state()["investigations"][0]["stop"])
        run("fail", self.run_dir, "--role", "generator", "--kind", "rate-limit")
        self.assertEqual(self.state()["investigations"][0]["stop"], "failed (rate limit)")
        run("extend", self.run_dir)
        self.assertEqual(self.next()["action"], "round")


class TestExplainRobustness(Base):
    mode = "explain"
    angles = ["observation is wrong | measurement", "supplier | cost", "transport | fees"]

    def test_stop_in_phase_2_blocks_deepening(self):
        self.play(extra_verdicts=[self.keep("01", 1, "supplier change", priority=3,
                                            actionable=False)])
        self.drain(verify=False)
        run("stop", self.run_dir)
        self.results([{"item": "K01.1", "status": "confirmed", "actionable": False,
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        self.assertEqual(self.next()["action"], "report")

    def test_confirmed_cause_needs_the_actionable_flag(self):
        self.play(keeps=1)
        self.drain(verify=False)
        code, _, err = self.results([{"item": "K01.1", "status": "confirmed",
                                      "evidence": 'object/object.md:2 "the budget is ten"'}])
        self.assertEqual(code, 2)
        self.assertIn("actionable", err)

    def test_reserve_holds_at_first_verify_then_is_released(self):
        self.play(keeps=10)
        self.play(keeps=10)
        self.play(keeps=5)
        action = self.drain(verify=False)
        self.assertEqual(action["action"], "verify")
        self.assertEqual(len(action["items"]), 14)            # 20 - 20 // 3
        self.results([{"item": i, "status": "consistent"} for i in action["items"]])
        action = self.next()
        self.assertEqual(action["action"], "verify")
        self.assertEqual(len(action["items"]), 6)

    def test_deepen_survives_a_failed_phase_1_and_a_text_weight(self):
        self.play(extra_verdicts=[self.keep("01", 1, "supplier change", priority=3)])
        run("fail", self.run_dir, "--role", "generator")
        run("fail", self.run_dir, "--role", "generator")
        self.assertEqual(self.state()["investigations"][0]["stop"], "failed (PHASE 1)")
        self.results([{"item": "K01.1", "status": "confirmed", "actionable": False,
                       "weight": "about 40% (12/30)",
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        self.assertEqual(self.next()["action"], "deepen")
        code, data, err = run("deepen", self.run_dir)
        self.assertEqual(code, 0, err)
        nxt = self.next()
        self.assertEqual((nxt["action"], nxt["investigation"]), ("round", "I1"))
        self.assertTrue(nxt["question"].startswith("Why:"))

    def test_unexplained_remainder_gets_its_own_angle(self):
        self.play(extra_verdicts=[self.keep("01", 1, "supplier change", priority=3)])
        self.drain(verify=False)
        self.results([{"item": "K01.1", "status": "confirmed", "actionable": True,
                       "weight": 0.3,
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        nxt = self.next()
        self.assertEqual(nxt["action"], "round")
        self.assertEqual(nxt["angle_name"], "unexplained remainder")

    def test_a_branch_gets_at_least_one_round_per_angle(self):
        self.play(extra_verdicts=[self.keep("01", 1, "supplier change", priority=3)])
        self.drain(verify=False)
        st = self.state()
        total = st["counters"]["total_rounds"]
        st["budget"]["max_total_rounds"] = next(   # exactly 2 rounds left: fewer than 3 angles
            n for n in range(total, 200) if ledger._diverge_limit(n) - total == 2)
        _write(os.path.join(self.run_dir, "state.json"), json.dumps(st))
        self.results([{"item": "K01.1", "status": "confirmed", "actionable": False,
                       "evidence": 'object/object.md:2 "the budget is ten rounds"'}])
        self.assertNotEqual(self.next()["action"], "deepen")


class TestCompleteRobustness(Base):
    mode = "complete"
    angles = ["unstated assumptions | a", "objections | b", "risks | c"]

    def _complete_report(self, idea_words=10, added="", verified_count=0, kept=0):
        run("status", self.run_dir)
        total = self.state()["counters"]["total_rounds"]
        text = ("QUESTION\nQ?\n\nVERDICT\nNothing confirmed.\n\n"
                "ASSUMED GOAL AND LIMITS\ng\n\n"
                "IDEA (FINAL VERSION)\n" + " ".join(["word"] * idea_words) + "\n\n"
                f"WHAT WAS ADDED\n{added}\n\nDECISIONS FOR YOU\n-\n\nREJECTED\n0\n\n"
                "REMAINING BLIND SPOTS\nnone\n\n"
                f"COVERAGE\ncomplete, standard | {total} rounds, saturation | verified "
                f"{verified_count} of {kept} | not measured\n\nANNEX — all items\n")
        _write(os.path.join(self.run_dir, "report.md"), text)
        return run("finalize", self.run_dir)

    def test_the_idea_does_not_count_against_the_word_cap(self):
        self.drain()
        code, data, _ = self._complete_report(idea_words=900)
        self.assertEqual(code, 0, data)

    def test_what_was_added_may_hold_unverified_gaps(self):
        self.play(keeps=1)
        self.drain()
        code, data, _ = self._complete_report(added="- [K01.1] gap → unverified", kept=1)
        self.assertEqual(code, 0, data)


if __name__ == "__main__":
    unittest.main()
