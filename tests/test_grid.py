"""Tests for grid runs: draws without replacement, scoring, stop rule, page."""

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


class GridFixture(unittest.TestCase):
    init_args = ("--rows", "4", "--cells", "10")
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

    def propose(self, n, angle=None, files="object/app/a.py; object/app/b.py", rnd=None):
        rnd = rnd or self.ok("next", self.run_dir)["round"]
        lines = [f"# Round {rnd}", f"Angle: {angle or 'angle ' + rnd} | scope {rnd}",
                 f"Files read: {files}"]
        lines += [f"## C{rnd}.{i} idea {i}" for i in range(1, n + 1)] or ["ZERO ITEMS"]
        with open(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        return rnd

    def check(self, rnd, i, **over):
        base = {"candidate": f"C{rnd}.{i}", "criteria": dict(YES), "label": f"idea {rnd}-{i}",
                "location": "object/app/a.py:2", "swap_test": "false for a bakery",
                "why": "cents are lost", "change": "round it", "value": 2, "status": "consistent", "item": "text"}
        base.update(over)
        return base

    def judge(self, rnd, checks, **over):
        batch = dict({"round": rnd, "kind": "draw", "checks": checks}, **over)
        with open(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"), "w",
                  encoding="utf-8") as handle:
            json.dump(batch, handle)
        return run("record", self.run_dir)

    def draw(self, n=3, angle=None, **over):
        rnd = self.propose(n, angle)
        code, data, err = self.judge(rnd, [self.check(rnd, i, **over) for i in range(1, n + 1)])
        self.assertEqual(code, 0, err)
        return data


class TestDraw(GridFixture):

    def test_init_without_angles_is_a_grid(self):
        self.assertEqual(self.init["next"]["action"], "draw")
        self.assertTrue(os.path.exists(self.init["page"]))
        self.assertIn("draw.md", self.init["next"]["do"][0])
        self.assertIn("No angle is fixed here", self.read("framing.md"))

    def test_each_agent_gets_everything_already_drawn(self):
        self.draw(3, "Rounding")
        text = self.read("exclusions.md")
        self.assertIn("idea 01-1", text)
        self.assertIn("A1 Rounding", text)

    def test_fill_shows_ideas_before_the_check(self):
        self.propose(3, "Rounding")
        data = self.ok("fill", self.run_dir)
        self.assertEqual((data["angle"], data["ideas"]), ("Rounding", 3))
        now = self.state()["grid"]["now"]
        self.assertEqual((now["role"], now["titles"][0]), ("Checker", "idea 1"))
        self.ok("next", self.run_dir)  # a compacted context asks again: nothing is lost
        self.assertEqual(self.state()["grid"]["now"]["role"], "Checker")

    def test_taken_angle_is_refused_before_the_check(self):
        self.draw(3, "Rounding")
        self.propose(3, "rounding")
        code, _, err = run("fill", self.run_dir)
        self.assertEqual(code, 2)
        self.assertIn("already taken", err)

    def test_more_than_the_ceiling_is_refused(self):
        self.propose(11)
        self.assertIn("stop at 10", run("fill", self.run_dir)[2])

    def test_weak_angle_keeps_its_ideas_but_fills_no_row(self):
        data = self.draw(2)
        self.assertEqual(data["row"], "weak")
        self.assertEqual(data["next"]["row"], 1)
        self.assertIn("idea 01-1", self.read("exclusions.md"))
        self.assertIn("loose ideas", self.ok("grid", self.run_dir))

    def test_same_angle_under_another_name_fills_no_row(self):
        self.draw(3, "Rounding")
        rnd = self.propose(3, "Cents")
        code, data, err = self.judge(rnd, [self.check(rnd, i) for i in (1, 2, 3)],
                                     angle_same_as="A1")
        self.assertEqual(code, 0, err)
        self.assertEqual((data["row"], data["kept"]), ("weak", 3))

    def test_empty_draw_needs_no_checker(self):
        rnd = self.propose(0, "none")
        self.assertFalse(self.ok("fill", self.run_dir)["check_needed"])
        data = self.ok("record", self.run_dir)
        self.assertEqual((data["round"], data["outcome"], data["row"]), (rnd, "dry", "empty"))

    def test_failed_agent_leaves_a_run_that_goes_on(self):
        data = self.ok("fail", self.run_dir, "--role", "generator", "--kind", "timeout")
        self.assertEqual((data["next"]["action"], data["next"]["round"]), ("draw", "02"))

    def test_wanted_angle_comes_first(self):
        self.ok("add-angle", self.run_dir, "Login | who gets in")
        due = self.ok("next", self.run_dir)
        self.assertEqual(due["angle"], "Login | who gets in")
        self.assertNotIn("angle", self.draw(3, "Login")["next"])


class TestQuality(GridFixture):

    def test_one_no_rejects_with_the_code_of_the_criterion(self):
        self.draw(3)
        rnd = self.propose(5)
        names = ("precise", "specific", "grounded", "useful")
        checks = [self.check(rnd, i + 1, criteria=dict(YES, **{name: False}), reason="why")
                  for i, name in enumerate(names)]
        checks.append(self.check(rnd, 5, criteria=dict(YES, new=False), of="K01.1", reason="same"))
        code, data, err = self.judge(rnd, checks)
        self.assertEqual(code, 0, err)
        self.assertEqual((data["kept"], data["dup"], data["rejected"], data["quality"]), (0, 1, 4, 0))
        codes = [i["code"] for i in self.state()["items"] if i["state"] == "rejected"]
        self.assertEqual(codes, ["VAGUE", "GENERIC", "UNGROUNDED", "USELESS"])
        self.assertIn("[GENERIC]", self.read("exclusions.md"))

    def test_score_is_value_times_reliability(self):
        rnd = self.propose(4)
        good = 'object/app/a.py:2 "the total is never rounded"'
        code, data, err = self.judge(rnd, [
            self.check(rnd, 1, value=3, status="confirmed", evidence=good),
            self.check(rnd, 2, value=2, status="consistent"),
            self.check(rnd, 3, value=1, status="unverified"),
            self.check(rnd, 4, value=3, status="refuted", evidence=good)])
        self.assertEqual(code, 0, err)
        self.assertEqual(data["quality"], 3 + 1 + 0.25 + 0)

    def test_evidence_that_is_not_there_is_not_verified(self):
        rnd = self.propose(3)
        checks = [self.check(rnd, i, value=3, status="confirmed",
                             evidence='object/app/a.py:2 "words that are not there"')
                  for i in (1, 2, 3)]
        code, data, err = self.judge(rnd, checks)
        self.assertEqual(code, 0, err)
        self.assertEqual(data["quality"], 4.5)
        self.assertEqual(self.state()["items"][0]["verification"]["status"], "consistent")

    def test_unusable_checks_change_nothing(self):
        rnd = self.propose(1)
        before = self.state()
        cases = [({"criteria": {"precise": True}}, "true or false"),
                 ({"criteria": dict(YES, precise="yes")}, "true or false"),
                 ({"swap_test": ""}, "swap_test"), ({"change": " "}, "change"), ({"why": ""}, "why"),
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

    def test_unverified_ideas_wait_for_the_verifier(self):
        rnd = self.propose(3)
        self.judge(rnd, [self.check(rnd, i, status="unverified") for i in (1, 2, 3)])
        self.ok("stop", self.run_dir)
        self.assertEqual(self.ok("next", self.run_dir)["items"], ["K01.1", "K01.2", "K01.3"])


class TestStop(GridFixture):

    def fill_grid(self):
        for _ in range(4):
            data = self.draw(3, value=3)
        return data["next"]

    def test_full_grid_waits_for_the_user(self):
        done = self.fill_grid()
        self.assertEqual((done["action"], done["reason"]), ("grid-done", "grid full"))
        self.assertEqual(run("record", self.run_dir)[0], 2)
        data = self.ok("grid", self.run_dir, "--next", "--want-angle", "Login")
        self.assertEqual((data["grid"], data["next"]["row"], data["next"]["angle"]), (2, 1, "Login"))
        self.assertIn("idea 01-1", self.read("exclusions.md"))  # the list carries over

    def test_finishing_a_rich_grid_is_not_called_complete(self):
        self.fill_grid()
        self.assertTrue(self.ok("grid", self.run_dir, "--finish")["stop"].startswith("budget"))

    def test_next_is_refused_while_a_grid_is_open(self):
        self.assertEqual(run("grid", self.run_dir, "--next")[0], 2)

    def test_low_yield_proposes_to_stop_then_respects_a_go_on(self):
        for _ in range(5):
            data = self.draw(1, value=1)
        self.assertEqual(data["next"]["reason"], "low yield")
        self.assertEqual(self.ok("grid", self.run_dir, "--next")["next"]["action"], "draw")
        self.assertEqual(self.draw(1, value=1)["next"]["action"], "draw")

    def test_novel_commonplaces_count_for_nothing(self):
        for _ in range(5):
            data = self.draw(10, criteria=dict(YES, specific=False), reason="true anywhere")
        self.assertEqual(data["next"]["reason"], "low yield")

    def test_low_yield_is_complete_only_if_everything_was_read(self):
        for _ in range(5):
            rnd = self.propose(1, files="object/app/a.py")
            self.judge(rnd, [self.check(rnd, 1, value=1)])
        self.assertIn("object/app/b.py", self.read("exclusions.md").split("no agent has read")[1])
        self.assertEqual(self.ok("grid", self.run_dir, "--finish")["stop"],
                         "incomplete (files not read)")

    def test_low_yield_with_everything_read(self):
        for _ in range(5):
            self.draw(1, value=1)
        self.assertEqual(self.ok("grid", self.run_dir, "--finish")["stop"],
                         "saturation (low yield)")

    def test_agents_that_read_nothing_block_the_run(self):
        for _ in range(3):
            self.propose(0, "none", files="none")
            data = self.ok("record", self.run_dir)
        self.assertEqual(self.state()["investigations"][0]["stop"], ledger.BLOCKED_STOP)
        self.assertEqual(self.state()["grid"]["draws"], [])
        self.assertEqual(data["outcome"], "unread")

    def test_weak_angles_cannot_go_on_forever(self):
        for _ in range(6):
            data = self.draw(2, value=3)
        self.assertIn("draw limit", data["next"]["reason"])


class TestHeadless(GridFixture):
    init_args = ("--rows", "3", "--cells", "10", "--grids", "2", "--presence", "headless")

    def test_planned_grids_run_then_end_without_asking(self):
        for _ in range(3):
            data = self.draw(3, value=3)
        self.assertEqual((data["next"]["action"], data["next"]["grid"]), ("draw", 2))
        for _ in range(3):
            data = self.draw(3, value=3)
        self.assertEqual(data["next"]["action"], "report")


class TestEstimate(GridFixture):
    init_args = ("--rows", "10", "--cells", "10")

    def test_removal_estimate_is_a_floor(self):
        self.assertIn("not measured", grid.remaining(self.state()))
        for n in (10,) * 5 + (4,) * 5:
            self.draw(n, value=3)
        # n1 = 50, n2 = 20: 20 x 20 / (50 - 20) = 13.3
        self.assertEqual(grid.remaining(self.state()), "at least 13 more")

    def test_no_estimate_when_nothing_slows_down(self):
        for _ in range(10):
            self.draw(5, value=3)
        self.assertIn("not slowing down", grid.remaining(self.state()))


class TestPageAndReport(GridFixture):

    def test_page_is_live_and_escapes_untrusted_text(self):
        rnd = self.propose(1)
        self.judge(rnd, [self.check(rnd, 1, label="</script><img src=x onerror=alert(1)>")])
        page = self.read("grid.html")
        self.assertIn('http-equiv="refresh"', page)
        self.assertNotIn("<img", page)
        self.assertNotIn("Q <b>", page)
        data = json.loads(re.search(r'id="data">(.*?)</script>', page, re.S).group(1))
        self.assertEqual(data["grids"][0]["loose"][0]["title"],
                         "</script><img src=x onerror=alert(1)>")

    def test_whole_run_ends_in_a_reconciled_report_and_can_resume(self):
        good = 'object/app/a.py:2 "the total is never rounded"'
        for _ in range(4):
            self.draw(3, value=3, status="confirmed", evidence=good)
        self.assertEqual(self.ok("grid", self.run_dir, "--finish")["next"]["action"], "report")
        self.assertIn("grid", self.ok("status", self.run_dir))
        body = ("QUESTION\nQ\n\nVERDICT\n[budget] More to find. [K01.1] leads.\n\n"
                "COVERAGE\n4 rounds, budget | verified 12 of 12 | not measured{}\n")
        for extra, ok in (("", False), (" | files read 2/2", True)):
            with open(os.path.join(self.run_dir, "report.md"), "w", encoding="utf-8") as handle:
                handle.write(body.format(extra))
            code, data, _ = run("finalize", self.run_dir)
            self.assertEqual(data["ok"], ok, data["problems"])
        self.assertNotIn('http-equiv="refresh"', self.read("grid.html"))
        page = self.read("report.html")
        shown = json.loads(re.search(r'id="data">(.*?)</script>', page, re.S).group(1))
        final = shown["report"]
        self.assertEqual(shown["frame"], 10)
        self.assertEqual((final["verdict"], final["notice"], final["best"]),
                         ("More to find. leads.", "budget", "K01.1"))
        self.assertEqual([len(r["cells"]) for r in shown["grids"][0]["rows"]], [3, 3, 3, 3])
        self.assertTrue(shown["grids"][0]["rows"][0]["cells"][0]["proof"].startswith("object/app/a.py:2"))
        data = self.ok("extend", self.run_dir)
        self.assertEqual((data["grid"], data["next"]["action"]), (2, "draw"))
        self.assertTrue(os.path.exists(os.path.join(self.run_dir, "report-1.md")))


class TestLevels(GridFixture):
    init_args = ("--profile", "quick")

    def size(self, *extra):
        path = os.path.join(self.tmp.name, "r" + "".join(extra))
        code, _, err = run("init", path, "--mode", "explore", "--question", "Q", *extra)
        if code:
            return err
        state = ledger.load(path)
        return (state["grid"]["rows"], state["grid"]["cells"], state["budget"]["profile"])

    def test_pages_follow_the_language(self):
        self.assertIn('<html lang="en">', self.read("grid.html"))
        path = os.path.join(self.tmp.name, "fr")
        self.ok("init", path, "--mode", "explore", "--question", "Q", "--title", "Short", "--language", "fr")
        with open(os.path.join(path, "grid.html"), encoding="utf-8") as handle:
            shown = handle.read()
        self.assertIn("Au travail maintenant", shown)
        self.assertIn('"question": "Short"', shown)

    def test_the_frame_is_always_ten_by_ten(self):
        self.draw(3)
        data = json.loads(re.search(r'id="data">(.*?)</script>', self.read("grid.html"), re.S).group(1))
        self.assertEqual((data["frame"], len(data["grids"][0]["rows"][0]["cells"])), (10, 3))

    def test_three_levels(self):
        self.assertEqual(self.size("--profile", "quick"), (4, 3, "quick"))
        self.assertEqual(self.size(), (10, 10, "standard"))
        self.assertEqual(self.size("--rows", "6", "--cells", "5"), (6, 5, "custom"))
        self.assertIn("angle run", self.size("--profile", "deep"))

    def test_a_short_row_needs_two_valid_ideas(self):
        self.assertEqual(self.draw(2)["row"], "filled")
        self.assertEqual(self.draw(1)["row"], "weak")


class TestQuestionOnly(GridFixture):
    with_object = False
    init_args = ("--rows", "3", "--cells", "10")

    def test_a_question_without_files_can_saturate(self):
        for _ in range(4):
            self.propose(0, "none", files="none")
            self.ok("record", self.run_dir)
        self.propose(0, "none", files="none")
        self.assertEqual(self.ok("record", self.run_dir)["next"]["action"], "grid-done")
        self.assertEqual(self.ok("grid", self.run_dir, "--finish")["stop"],
                         "saturation (low yield)")

    def test_sizes_and_mixed_options_are_checked(self):
        for extra in (["--rows", "11"], ["--cells", "2"],
                      ["--angle", "a", "--angle", "b", "--angle", "c", "--rows", "5"]):
            code, _, _ = run("init", os.path.join(self.tmp.name, "r2"), "--mode", "explore",
                             "--question", "Q", *extra)
            self.assertEqual(code, 2, extra)


if __name__ == "__main__":
    unittest.main()
