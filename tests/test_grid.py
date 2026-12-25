"""Tests for grid runs: rounds x cells, exclusion list, scoring, page."""

import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_ledger import ledger, run  # noqa: E402

import grid  # noqa: E402

YES = {"precise": True, "new": True, "specific": True, "grounded": True, "useful": True}
GOOD = 'object/app/a.py:2 "the total is never rounded"'


class GridFixture(unittest.TestCase):
    init_args = ("--rounds", "3", "--cells", "4")
    with_object = True

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.run_dir = os.path.join(self.tmp.name, "run")
        args = ["init", self.run_dir, "--mode", "explore", "--question", "Q <b>?</b>"]
        if self.with_object:
            self.obj = os.path.join(self.tmp.name, "app")
            os.makedirs(self.obj)
            for name in ("a.py", "b.py"):
                with open(os.path.join(self.obj, name), "w", encoding="utf-8") as handle:
                    handle.write("first line\nthe total is never rounded\nlast line\n")
            args += ["--object", self.obj]
        code, data, err = run(*args, *self.init_args)
        self.assertEqual(code, 0, err)
        self.init = data

    def ok(self, *argv):
        code, data, err = run(*argv)
        self.assertEqual(code, 0, err)
        return data

    def state(self):
        return ledger.load(self.run_dir)

    def read(self, name):
        with open(os.path.join(self.run_dir, name), encoding="utf-8") as handle:
            return handle.read()

    def shown(self, name="grid.html"):
        blob = re.search(r'id="data">(.*?)</script>', self.read(name), re.S).group(1)
        return json.loads(blob)

    def propose(self, names, family="Money", files="object/app/a.py; object/app/b.py",
                missing="yes, about 9", list_read=None, **fields):
        """The agent's file for the due draw; `names` is a list, or a number."""
        rnd = self.ok("next", self.run_dir)["round"]
        if isinstance(names, int):
            names = [f"entry {rnd} {i}" for i in range(1, names + 1)]
        total = self.read("exclusions.md").count("\n")
        lines = [f"# Round {rnd}", f"Missing: {missing}",
                 f"List read: {list_read or f'{total}/{total}'}", f"Files read: {files}"]
        for i, name in enumerate(names, 1):
            entry = dict({"Category": family, "Idea": "cents are lost", "Change": "round it",
                          "Where": "object/app/a.py:2"}, **fields)
            lines += [f"## C{rnd}.{i} {name}"] + [f"- {k}: {v}" for k, v in entry.items() if v]
        with open(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("\n".join(lines + ([] if names else ["ZERO ITEMS"])) + "\n")
        return rnd

    def check(self, rnd, i, **over):
        return dict({"candidate": f"C{rnd}.{i}", "criteria": dict(YES), "value": 2,
                     "status": "consistent"}, **over)

    def reject(self, rnd, i, name="specific", **over):
        return self.check(rnd, i, criteria=dict(YES, **{name: False}), reason="why", **over)

    def judge(self, rnd, checks, **over):
        batch = dict({"round": rnd, "kind": "draw", "checks": checks}, **over)
        with open(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"), "w",
                  encoding="utf-8") as handle:
            json.dump(batch, handle)
        return run("record", self.run_dir)

    def applied(self, rnd, checks):
        code, data, err = self.judge(rnd, checks)
        self.assertEqual(code, 0, err)
        return data

    def draw(self, n=4, over=None, **fields):
        rnd = self.propose(n, **fields)
        return self.applied(rnd, [self.check(rnd, i, **(over or {})) for i in range(1, n + 1)])

    def empty(self, **fields):
        self.propose([], missing="no", **fields)
        return self.ok("record", self.run_dir)


class TestRounds(GridFixture):

    def test_each_round_adds_its_cells_then_the_report_follows(self):
        due = self.init["next"]
        self.assertEqual((due["action"], due["grid_round"], due["cells"]), ("draw", "1 of 3", 4))
        self.assertIn("CELLS=4", due["do"][0])
        totals = []
        for _ in range(3):
            data = self.draw(4)
            self.assertTrue(data["round_closed"])
            totals.append(data["progress"]["cells"])
        self.assertEqual(totals, [4, 8, 12])
        self.assertEqual(data["say"], "Round 3 of 3: 4 new, 12 in all")
        self.assertNotEqual(data["next"]["action"], "draw")  # no question in between
        self.assertEqual(self.state()["investigations"][0]["stop"], "budget (3 of 3 rounds)")

    def test_rejected_cells_are_asked_for_again_in_the_same_round(self):
        rnd = self.propose(4)
        data = self.applied(rnd, [self.check(rnd, 1), self.reject(rnd, 2), self.reject(rnd, 3),
                                  self.check(rnd, 4)])
        self.assertFalse(data["round_closed"])
        self.assertEqual((data["next"]["grid_round"], data["next"]["cells"]), ("1 of 3", 2))
        data = self.draw(2)
        self.assertEqual((data["grid_round"], data["round_closed"]), (1, True))
        self.assertEqual(data["next"]["grid_round"], "2 of 3")

    def test_a_refuted_entry_is_not_a_cell_brought(self):
        rnd = self.propose(4)
        checks = [self.check(rnd, i) for i in (1, 2, 3)]
        checks.append(self.check(rnd, 4, status="refuted", evidence=GOOD))
        self.assertEqual(self.applied(rnd, checks)["next"]["cells"], 1)

    def test_a_round_closes_short_after_three_agents(self):
        for _ in range(3):
            data = self.draw(1)
        self.assertEqual((data["round_closed"], data["progress"]["new_per_round"]), (True, "3"))
        self.assertEqual(data["next"]["grid_round"], "2 of 3")

    def test_an_empty_answer_closes_the_round_but_not_the_run(self):
        data = self.empty()
        self.assertEqual((data["outcome"], data["round_closed"]), ("dry", True))
        self.assertEqual(data["next"]["grid_round"], "2 of 3")

    def test_more_than_the_number_asked_is_refused(self):
        self.propose(5)
        self.assertIn("stop at 4", run("fill", self.run_dir)[2])

    def test_more_rounds_during_the_run(self):
        self.assertEqual(self.ok("grid", self.run_dir, "--more", "2")["rounds"], 5)
        self.assertEqual(self.draw(4)["next"]["grid_round"], "2 of 5")

    def test_failed_agent_leaves_a_run_that_goes_on(self):
        data = self.ok("fail", self.run_dir, "--role", "generator", "--kind", "timeout")
        self.assertEqual((data["next"]["round"], data["next"]["grid_round"]), ("02", "1 of 3"))
        self.assertEqual(self.draw(4)["grid_round"], 1)

    def test_what_the_user_wants_goes_to_the_next_agent_once(self):
        self.ok("add-angle", self.run_dir, "Login | who gets in")
        self.assertEqual(self.ok("next", self.run_dir)["want"], "Login | who gets in")
        self.assertNotIn("want", self.draw(4)["next"])


class TestExclusionList(GridFixture):

    def test_each_agent_receives_everything_already_drawn(self):
        rnd = self.propose(4)
        self.applied(rnd, [self.check(rnd, 1), self.check(rnd, 2), self.check(rnd, 3),
                           self.reject(rnd, 4)])
        text = self.read("exclusions.md")
        self.assertIn("### Money (3)", text)
        self.assertIn("K01.1 entry 01 1", text)
        self.assertIn("[GENERIC] entry 01 4: why", text)
        self.assertIn("- Money: 3", text)

    def test_a_name_on_the_list_never_comes_back(self):
        rnd = self.propose(["Écran figé", "Bar chart", "Too vague"])
        self.applied(rnd, [self.check(rnd, 1), self.check(rnd, 2), self.reject(rnd, 3)])
        self.propose(["ecran fige", "Bar charts!"], family="Other")
        filled = self.ok("fill", self.run_dir)
        self.assertEqual(filled["already_listed"], {"C02.1": "K01.1", "C02.2": "K01.2"})
        self.assertFalse(filled["check_needed"])  # no checker is paid for them
        data = self.ok("record", self.run_dir)
        self.assertEqual((data["kept"], data["dup"], data["progress"]["cells"]), (0, 2, 2))

    def test_a_rejected_name_and_a_double_in_the_batch_are_dropped(self):
        rnd = self.propose(["Too vague", "Good"])
        self.applied(rnd, [self.reject(rnd, 1), self.check(rnd, 2)])
        self.propose(["too vague", "New one", "new ones"])
        self.assertEqual(self.ok("fill", self.run_dir)["already_listed"],
                         {"C02.1": "R01.1", "C02.3": "C02.2"})
        data = self.applied("02", [self.check("02", 2)])
        self.assertEqual((data["kept"], data["dup"], data["rejected"]), (1, 2, 0))

    def test_a_name_rewritten_by_the_checker_is_compared_too(self):
        rnd = self.propose(["Bar chart"])
        self.applied(rnd, [self.check(rnd, 1)])
        rnd = self.propose(["Vertical bars"])
        data = self.applied(rnd, [self.check(rnd, 1, label="Bar charts")])
        self.assertEqual((data["kept"], data["dup"]), (0, 1))

    def test_what_the_user_already_knows_is_on_the_list(self):
        self.ok("known", self.run_dir, "Rounding error")
        self.propose(["rounding errors"])
        self.assertEqual(self.ok("fill", self.run_dir)["already_listed"], {"C01.1": "U1"})

    def test_an_agent_that_did_not_read_the_whole_list_is_refused(self):
        for value, message in (("3/40", "got 3/40"), ("2/2", "exclusions.md has")):
            self.propose(2, list_read=value)
            code, _, err = run("fill", self.run_dir)
            self.assertEqual(code, 2)
            self.assertIn(message, err)

    def test_a_checker_that_read_part_of_the_list_is_refused(self):
        rnd = self.propose(1)
        self.assertEqual(self.judge(rnd, [self.check(rnd, 1)], read_exclusions="3/40")[0], 2)


class TestCategories(GridFixture):

    def test_categories_follow_one_another_and_grow(self):
        self.draw(4, family="Money")
        self.draw(4, family="Login")
        data = self.draw(4, family="money")
        self.assertEqual(data["progress"]["categories"], {"Money": 8, "Login": 4})
        self.assertEqual([(r["name"], len(r["cells"])) for r in self.shown()["rows"]],
                         [("Money", 8), ("Login", 4)])

    def test_the_checker_corrects_only_what_it_gives(self):
        rnd = self.propose(1)
        self.applied(rnd, [self.check(rnd, 1, family="Login", why="", label="Better name")])
        item = self.state()["items"][0]
        self.assertEqual((item["label"], item["why"], item["change"]),
                         ("Better name", "cents are lost", "round it"))
        self.assertIn("### Login", self.read("exclusions.md"))

    def test_a_plain_list_needs_no_change_line(self):
        rnd = self.propose(["Radar chart"], Change="", Where="")
        self.assertEqual(self.applied(rnd, [self.check(rnd, 1)])["kept"], 1)


class TestQuality(GridFixture):
    init_args = ("--rounds", "3", "--cells", "10")

    def test_one_no_rejects_with_the_code_of_the_criterion(self):
        self.draw(3)
        rnd = self.propose(5)
        names = ("precise", "specific", "grounded", "useful")
        checks = [self.reject(rnd, i, name) for i, name in enumerate(names, 1)]
        checks.append(self.reject(rnd, 5, "new", of="K01.1"))
        data = self.applied(rnd, checks)
        self.assertEqual((data["kept"], data["dup"], data["rejected"], data["quality"]), (0, 1, 4, 0))
        codes = [i["code"] for i in self.state()["items"] if i["state"] == "rejected"]
        self.assertEqual(codes, ["VAGUE", "GENERIC", "UNGROUNDED", "USELESS"])

    def test_score_is_value_times_reliability(self):
        rnd = self.propose(4)
        data = self.applied(rnd, [
            self.check(rnd, 1, value=3, status="confirmed", evidence=GOOD),
            self.check(rnd, 2, value=2, status="consistent"),
            self.check(rnd, 3, value=1, status="unverified"),
            self.check(rnd, 4, value=3, status="refuted", evidence=GOOD)])
        self.assertEqual(data["quality"], 3 + 1 + 0.25 + 0)

    def test_evidence_that_is_not_there_is_not_verified(self):
        data = self.draw(3, over={"value": 3, "status": "confirmed",
                                  "evidence": 'object/app/a.py:2 "words that are not there"'})
        self.assertEqual(data["quality"], 4.5)
        self.assertEqual(self.state()["items"][0]["verification"]["status"], "consistent")

    def test_faulty_entries_are_all_named_before_the_check(self):
        self.propose(["x" * 76, "ok"], Idea="y" * 201)
        err = run("fill", self.run_dir)[2]
        self.assertIn("C01.1: label has 76", err)
        self.assertIn("C01.2: why has 201", err)
        self.propose(1, family="")
        self.assertIn("family is empty", run("fill", self.run_dir)[2])

    def test_unusable_checks_change_nothing(self):
        rnd = self.propose(1)
        before = self.state()
        cases = [({"criteria": {"precise": True}}, "true or false"),
                 ({"criteria": dict(YES, precise="yes")}, "true or false"),
                 ({"why": "x" * 201}, "201 characters"), ({"label": "x" * 76}, "label has 76"),
                 ({"value": 0}, "value"), ({"status": "assessed"}, "status"),
                 ({"status": "confirmed"}, "needs evidence"),
                 ({"criteria": dict(YES, useful=False)}, "reason"),
                 ({"criteria": dict(YES, new=False), "of": "K99.1", "reason": "x"}, "of")]
        for over, message in cases:
            code, _, err = self.judge(rnd, [self.check(rnd, 1, **over)])
            self.assertEqual(code, 2, over)
            self.assertIn(message, err)
        self.assertIn("exactly one check", self.judge(rnd, [])[2])
        self.assertEqual(before, self.state())

    def test_unverified_entries_wait_for_the_verifier(self):
        self.draw(3, over={"status": "unverified"})
        self.ok("stop", self.run_dir)
        self.assertEqual(self.ok("next", self.run_dir)["items"], ["K01.1", "K01.2", "K01.3"])

    def test_the_log_shows_the_decisions(self):
        rnd = self.propose(1)
        self.applied(rnd, [self.reject(rnd, 1)])
        self.assertIn("- C01.1: GENERIC", self.read("log.md"))


class TestStop(GridFixture):

    def test_the_user_stops_early(self):
        self.draw(4)
        self.assertEqual(self.ok("grid", self.run_dir, "--finish")["stop"], "budget (1 of 3 rounds)")

    def test_an_empty_last_round_is_saturation_only_if_everything_was_read(self):
        self.draw(4, files="object/app/a.py")
        self.assertIn("object/app/b.py", self.read("exclusions.md").split("no agent has read")[1])
        self.empty(files="object/app/a.py")
        self.empty(files="object/app/a.py")
        self.assertEqual(self.state()["investigations"][0]["stop"], "incomplete (files not read)")

    def test_an_empty_last_round_with_everything_read(self):
        for _ in range(3):
            data = self.empty()
        self.assertEqual(self.state()["investigations"][0]["stop"],
                         "saturation (the last round found nothing new)")
        self.assertEqual(data["next"]["action"], "report")

    def test_agents_that_read_nothing_block_the_run(self):
        for _ in range(3):
            data = self.empty(files="none")
        self.assertEqual(data["outcome"], "unread")
        self.assertEqual(self.state()["investigations"][0]["stop"], ledger.BLOCKED_STOP)
        self.assertEqual(grid.new_per_round(self.state()), [])


class TestPageAndReport(GridFixture):

    def test_fill_shows_entries_before_the_check(self):
        self.propose(3)
        self.assertTrue(self.ok("fill", self.run_dir)["check_needed"])
        self.ok("next", self.run_dir)  # a compacted context asks again: nothing is lost
        now = self.shown()["now"]
        self.assertEqual((now["role"], now["checking"][0]), ("Checker", ["Money", "entry 01 1"]))

    def test_page_is_live_and_escapes_untrusted_text(self):
        rnd = self.propose(["</script><img src=x onerror=alert(1)>"])
        self.applied(rnd, [self.check(rnd, 1)])
        page = self.read("grid.html")
        self.assertIn('http-equiv="refresh"', page)
        self.assertNotIn("<img", page)
        self.assertNotIn("Q <b>", page)
        self.assertEqual(self.shown()["rows"][0]["cells"][0]["title"],
                         "</script><img src=x onerror=alert(1)>")

    def test_whole_run_ends_in_a_reconciled_report_and_can_resume(self):
        for _ in range(3):
            data = self.draw(4, over={"value": 3, "status": "confirmed", "evidence": GOOD})
        self.assertEqual(data["next"]["action"], "report")
        self.assertIn("grid", self.ok("status", self.run_dir))
        body = ("QUESTION\nQ\n\nVERDICT\n[budget] More to find. [K01.1] leads.\n\n"
                "COVERAGE\n3 rounds, budget | verified 12 of 12 | files read 2/2{}\n")
        for extra, ok in (("", False), (" | new per round 4, 4, 4", True)):
            with open(os.path.join(self.run_dir, "report.md"), "w", encoding="utf-8") as handle:
                handle.write(body.format(extra))
            code, data, _ = run("finalize", self.run_dir)
            self.assertEqual(data["ok"], ok, data["problems"])
        self.assertNotIn('http-equiv="refresh"', self.read("grid.html"))
        shown = self.shown("report.html")
        final = shown["report"]
        self.assertEqual((final["verdict"], final["notice"], final["best"]),
                         ("More to find. leads.", "budget", "K01.1"))
        self.assertEqual(len(shown["rows"][0]["cells"]), 12)
        self.assertTrue(shown["rows"][0]["cells"][0]["proof"].startswith("object/app/a.py:2"))
        data = self.ok("extend", self.run_dir)  # "encore": one more round
        self.assertEqual((data["rounds"], data["next"]["grid_round"]), (4, "4 of 4"))
        self.assertTrue(os.path.exists(os.path.join(self.run_dir, "report-1.md")))
        self.assertIn("entry 01 1", self.read("exclusions.md"))

    def test_pages_follow_the_language(self):
        self.assertIn('<html lang="en">', self.read("grid.html"))
        path = os.path.join(self.tmp.name, "fr")
        self.ok("init", path, "--mode", "explore", "--question", "Q", "--title", "Short", "--language", "fr")
        with open(os.path.join(path, "grid.html"), encoding="utf-8") as handle:
            shown = handle.read()
        self.assertIn("Au travail maintenant", shown)
        self.assertIn('"question": "Short"', shown)

    def test_the_terminal_view_shows_categories_and_rounds(self):
        self.draw(4)
        text = self.ok("grid", self.run_dir)
        self.assertIn("new cells per round: 4", text)
        self.assertRegex(text, r"Money +\+\+\+\+  4")


class TestSizes(GridFixture):
    with_object = False
    init_args = ("--profile", "quick")

    def size(self, *extra):
        path = os.path.join(self.tmp.name, "r" + "".join(extra))
        code, _, err = run("init", path, "--mode", "explore", "--question", "Q", *extra)
        if code:
            return err
        state = ledger.load(path)
        return (state["grid"]["planned"], state["grid"]["cells"], state["budget"]["profile"])

    def test_levels(self):
        self.assertEqual(self.size("--profile", "quick"), (2, 6, "quick"))
        self.assertEqual(self.size(), (10, 30, "standard"))
        self.assertEqual(self.size("--rounds", "6", "--cells", "5"), (6, 5, "custom"))
        self.assertIn("angle run", self.size("--profile", "deep"))
        self.assertIn("1 to 100", self.size("--rounds", "101"))
        self.assertIn("1 to 50", self.size("--cells", "0"))
        self.assertIn("leave --angle out", self.size("--angle", "a", "--angle", "b", "--angle", "c",
                                                     "--rounds", "5"))

    def test_a_run_of_version_3_is_not_misread(self):
        state = self.state()
        state["grid"] = {"rows": 4, "cells": 3}
        with open(os.path.join(self.run_dir, "state.json"), "w", encoding="utf-8") as handle:
            json.dump(state, handle)
        self.assertIn("version 3", run("next", self.run_dir)[2])


if __name__ == "__main__":
    unittest.main()
