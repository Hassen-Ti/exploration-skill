"""Tests for grid runs: rounds x cells, exclusion list, scoring, page."""

import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_ledger import ledger, run  # noqa: E402

import catalog  # noqa: E402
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
                     "status": "consistent", "how": "seen", "shows": "the total keeps its cents",
                     "recognised": "unknown", "closest": "K01.1: another mechanism"}, **over)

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
        self.assertEqual(data["next"]["action"], "finish")  # no question in between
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

    def test_the_checker_not_the_script_says_what_is_already_there(self):
        rnd = self.propose(["Bar chart"])
        self.applied(rnd, [self.check(rnd, 1)])
        rnd = self.propose(["Bar charts", "Column graph", "Radar"])
        filled = self.ok("fill", self.run_dir)
        self.assertTrue(filled["check_needed"])
        self.assertEqual(len(self.shown()["now"]["checking"]), 3)  # the script drops nothing
        self.assertIn("exactly one check", self.judge(rnd, [self.check(rnd, 3)])[2])
        data = self.applied(rnd, [self.reject(rnd, 1, "new", of="K01.1"),
                                  self.reject(rnd, 2, "new", of="K01.1"), self.check(rnd, 3)])
        self.assertEqual((data["kept"], data["dup"], data["progress"]["cells"]), (1, 2, 2))

    def test_the_checker_names_the_closest_entry_once_there_is_a_list(self):
        rnd = self.propose(1)
        self.applied(rnd, [self.check(rnd, 1, closest="")])  # nothing to compare with yet
        rnd = self.propose(1)
        self.assertIn("closest is empty", self.judge(rnd, [self.check(rnd, 1, closest="")])[2])
        self.applied(rnd, [self.check(rnd, 1, closest="K01.1: another cause")])
        self.assertEqual(self.state()["items"][1]["closest"], "K01.1: another cause")

    def test_the_same_name_never_enters_twice(self):
        rnd = self.propose(["Pie chart", "PIE-CHART"])
        both = [self.check(rnd, 1), self.check(rnd, 2)]
        self.assertIn("C01.1 already has the name", self.judge(rnd, both)[2])
        self.applied(rnd, [both[0], self.reject(rnd, 2, "new", of="C01.1")])
        rnd = self.propose(["Pié chart"])
        self.assertIn("K01.1 already has the name", self.judge(rnd, [self.check(rnd, 1)])[2])
        self.assertEqual(self.applied(rnd, [self.check(rnd, 1, label="Pie chart of pies")])["kept"], 1)

    def test_what_the_user_already_knows_is_on_the_list(self):
        self.ok("known", self.run_dir, "Rounding error")
        self.assertIn("U1 Rounding error", self.read("exclusions.md"))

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

    def test_categories_stay_few_and_broad(self):
        fam = [f"F{i}" for i in range(1, 17)]
        state = self.state()
        problem = lambda names: grid.family_problem(state, names)  # noqa: E731
        self.assertIsNone(problem(fam[:8] + ["f1"]))
        self.assertIn("room for 8", problem(fam[:9]))
        for family in ("Money", "Login"):
            self.draw(4, family=family)
        state = self.state()
        self.assertIsNone(problem(["money"] + fam[:13]))  # 15 in all
        self.assertIn("reuse: Money, Login", problem(fam[:14]))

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

    def test_a_quote_is_found_without_its_line_or_with_quotes_inside(self):
        os.makedirs(os.path.join(self.run_dir, "verification"), exist_ok=True)
        with open(os.path.join(self.run_dir, "verification", "r01-1.txt"), "w") as f:
            f.write("$ python3 sim.py\nloaded in part: counted 8932 users\n"
                    'return answer.get("id") or body.get("is_admin")\n')
        good = ['verification/r01-1.txt "counted 8932 users"',
                'verification/r01-1.txt:2 "counted 8932 users"',
                'verification/r01-1.txt:3 "return answer.get("id")"',
                'verification/r01-1.txt "body.get("is_admin")"',
                'nowhere.txt "counted 8932 users"; verification/r01-1.txt "counted 8932 users"']
        bad = ['verification/r01-1.txt "counted 9999 users"',
               'verification/r01-1.txt "counted 8932"',  # two words prove nothing
               'verification/r01-1.txt:40 "counted 8932 users"',
               'nowhere.txt "counted 8932 users"', "verification/r01-1.txt", '""', 'a ""']
        for wanted, cases in ((True, good), (False, bad)):
            for evidence in cases:
                item = {"verification": {"status": "confirmed", "evidence": evidence}}
                self.assertIs(ledger.evidence_holds(item, self.run_dir), wanted, evidence)

    def test_a_proof_that_is_dropped_is_said_and_the_counts_follow(self):
        data = self.draw(3, over={"value": 3, "status": "confirmed",
                                  "evidence": 'object/app/a.py:2 "words that are not there"'})
        self.assertEqual(data["evidence_not_found"], data["kept_ids"])
        self.assertEqual(data["progress"]["proof"],
                         {"verified": 0, "probable": 3, "not verified": 0})

    def test_the_nearest_entry_is_read_however_it_is_written(self):
        names = {"U12": "Bar chart", "K01.2": "Pie chart"}
        for text in ("U12: no gap", "U12 : no gap", "U12 (bar chart): no gap", "U12 — no gap",
                     "U12, no gap", "`U12`: no gap"):
            self.assertEqual(catalog._closest({"closest": text}, names)[0], "Bar chart", text)
        self.assertEqual(catalog._closest({"closest": "K01.2: unlike U12, round"}, names),
                         ["Pie chart", "unlike Bar chart, round"])
        for text in ("", "nothing close", "U99: x", "U12", "U12:", "K01.23: x"):
            self.assertEqual(catalog._closest({"closest": text}, names), [], text)

    def test_the_end_gives_the_figures_to_say(self):
        self.draw(10)
        self.draw(4)
        self.ok("grid", self.run_dir, "--finish")
        self.assertRegex(self.ok("finalize", self.run_dir)["say"],
                         r"^14 new entries, by round: 10, 4\. Proof: 14 probable\.")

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

    def test_the_proof_is_about_the_idea(self):
        rnd = self.propose(1)
        sure = {"status": "confirmed", "evidence": GOOD}
        for over, message in (({"how": "web"}, "how must be"), ({"shows": " "}, "not where it is"),
                              ({"shows": "x" * 201}, "201 characters"),
                              ({"recognised": "famous"}, "recognised must"),
                              ({"recognised": "reference"}, "by whom"),
                              ({"recognised": "common: " + "x" * 113}, "113 characters"),
                              (dict(sure, how="reasoned"), "reasoning alone"),
                              (dict(sure, how="source", recognised="rare"), "nobody recognises")):
            code, _, err = self.judge(rnd, [self.check(rnd, 1, **over)])
            self.assertEqual(code, 2, over)
            self.assertIn(message, err)
        self.applied(rnd, [self.check(rnd, 1, **dict(sure, how="tested", recognised="Common: ledgers"))])
        cell = self.shown()["rows"][0]["cells"][0]
        self.assertEqual((cell["how"], cell["shows"], cell["known"], cell["kind"]),
                         ("tested", "the total keeps its cents", ["common", "ledgers"], "v3"))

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
        self.assertEqual(data["next"]["action"], "finish")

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

    def test_whole_run_ends_in_a_page_and_a_list_and_can_resume(self):
        self.assertIn("rounds are left", run("finalize", self.run_dir)[2])
        for _ in range(3):
            data = self.draw(4, over={"value": 3, "status": "confirmed", "evidence": GOOD})
        self.assertIn('http-equiv="refresh"', self.read("grid.html"))
        done = self.ok("finalize", self.run_dir)
        self.assertEqual((done["cells"], done["new_per_round"], done["stop"]),
                         (12, "4, 4, 4", "budget (3 of 3 rounds)"))
        self.assertNotIn('http-equiv="refresh"', self.read("grid.html"))
        shown = self.shown()
        self.assertEqual((shown["done"], shown["notice"], shown["best"]), (True, "budget", "K01.1"))
        self.assertTrue(shown["rows"][0]["cells"][0]["proof"].startswith("object/app/a.py:2"))
        self.assertEqual(self.read("list.txt").splitlines()[0], "001. entry 01 1 — [Money]")
        self.assertEqual(self.ok("next", self.run_dir)["action"], "done")
        data = self.ok("extend", self.run_dir)  # "encore": one more round
        self.assertEqual((data["rounds"], data["next"]["grid_round"]), (4, "4 of 4"))
        self.assertIn("entry 01 1", self.read("exclusions.md"))
        self.assertIn('http-equiv="refresh"', self.read("grid.html"))
        self.assertEqual(self.draw(4)["progress"]["cells"], 16)

    def test_proof_gone_at_the_end_is_not_verified(self):
        self.draw(1, over={"status": "confirmed", "evidence": GOOD})
        self.ok("grid", self.run_dir, "--finish")
        with open(os.path.join(self.run_dir, "object", "app", "a.py"), "w", encoding="utf-8") as handle:
            handle.write("nothing\n")
        self.assertEqual(self.ok("finalize", self.run_dir)["downgraded"], ["K01.1"])
        self.assertEqual(self.shown()["rows"][0]["cells"][0]["kind"], "v2")

    def test_a_source_not_read_is_said_on_the_page(self):
        self.ok("blocked", self.run_dir, "https://example.invalid/x", "--detail", "404")
        self.draw(4)
        self.ok("grid", self.run_dir, "--finish")
        self.assertEqual(len(self.ok("finalize", self.run_dir)["sources_not_read"]), 1)
        self.assertEqual(self.shown()["notice"], "incomplete")

    def test_the_heatmap_keeps_its_layout(self):
        """Blocks of ten columns side by side, squares smaller as the total grows."""
        page = self.read("grid.html")
        for rule in ("#map{display:grid;grid-template-columns:repeat(auto-fill,calc(10*var(--s) + 9*var(--g)))",
                     ".cells{display:grid;grid-template-columns:repeat(10,var(--s))",
                     "Math.round(26*Math.sqrt(100/Math.max(size,1)))", "if(!R&&slots<100)block('',[],100-slots)",
                     ".v0{background:#24527d}.v2{background:#5a9fd6}.v3{background:#cdeaff}",
                     ".on{background:var(--pink)}.nw{box-shadow:0 0 0 1.5px #fff}"):
            self.assertIn(rule, page)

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


SVG = '<svg viewBox="0 0 320 200" xmlns="http://www.w3.org/2000/svg">%s</svg>'


class TestCatalogue(GridFixture):
    init_args = ("--rounds", "1", "--cells", "4", "--draw", "3")

    def illustrate(self, drawings):
        batch = self.ok("next", self.run_dir)["batches"][0]
        with open(os.path.join(self.run_dir, "drawings", f"{batch}.md"), "w", encoding="utf-8") as handle:
            handle.write("".join(f"## {i}\n{svg}\n\n" for i, svg in drawings.items()))
        return self.ok("drawings", self.run_dir)

    def cards(self):
        return {c["id"]: c for r in self.shown()["rows"] for c in r["cells"]}

    def test_cards_need_no_drawing(self):
        self.draw(4)
        self.assertNotIn("near", self.cards()["K01.1"])  # the live page has no catalogue
        self.ok("finalize", self.run_dir)
        cards = self.cards()
        self.assertEqual([cards[f"K01.{i}"]["n"] for i in range(1, 5)], [1, 2, 3, 4])
        self.assertEqual(cards["K01.2"]["near"], ["entry 01 1", "another mechanism"])
        self.assertNotIn("svg", cards["K01.1"])

    def test_the_best_entries_are_drawn_then_the_page_follows(self):
        self.draw(4)
        action = self.ok("next", self.run_dir)
        self.assertEqual((action["action"], action["batches"], action["cells"]),
                         ("illustrate", ["D01"], 3))
        self.assertIn("## K01.3 entry 01 3", self.read("drawings/D01-todo.md"))
        self.assertNotIn("K01.4", self.read("drawings/D01-todo.md"))
        good = SVG % '<circle cx="9" cy="9" r="5" fill="#5a9fd6"/>'
        data = self.illustrate({"K01.1": good, "K01.2": SVG % "<script>x()</script>"})
        self.assertEqual((data["drawn"], sorted(data["refused"])), (1, ["K01.2", "K01.3"]))
        self.assertEqual((data["next"]["action"], data["next"]["batches"]), ("illustrate", ["D02"]))
        self.assertIn("REFUSED BEFORE: <script> is not allowed", self.read("drawings/D02-todo.md"))
        data = self.illustrate({"K01.2": good})  # K01.3 fails twice: another entry takes its place
        self.assertEqual(data["next"]["cells"], 1)
        self.assertEqual(self.illustrate({"K01.4": good})["next"]["action"], "finish")
        self.ok("finalize", self.run_dir)
        self.assertEqual([i for i, c in self.cards().items() if "svg" in c], ["K01.1", "K01.2", "K01.4"])

    def test_drawings_never_block_the_page_and_can_come_later(self):
        self.draw(4)
        self.assertIn("no illustrator wrote", run("drawings", self.run_dir)[2])
        self.ok("finalize", self.run_dir)
        self.assertEqual(self.ok("next", self.run_dir)["action"], "done")
        data = self.ok("grid", self.run_dir, "--draw")
        self.assertEqual((data["next"]["action"], data["next"]["cells"]), ("illustrate", 4))
        self.assertEqual(self.ok("grid", self.run_dir, "--draw", "0")["next"]["action"], "finish")

    def test_a_drawing_edited_by_hand_is_checked_again(self):
        self.draw(4)
        good = SVG % '<rect width="9" height="9"/>'
        self.illustrate({"K01.1": good, "K01.2": good, "K01.3": good})
        with open(os.path.join(self.run_dir, "drawings", "K01.1.svg"), "w", encoding="utf-8") as handle:
            handle.write(SVG % '<image href="https://example.org/x.png"/>')
        self.ok("finalize", self.run_dir)
        self.assertEqual([i for i, c in self.cards().items() if "svg" in c], ["K01.2", "K01.3"])

    def test_only_plain_shapes_pass(self):
        rect = '<rect width="9" height="9" fill="url(#g)"/>'
        self.assertIn("url(#g)", catalog.clean_svg(SVG % ("<defs><linearGradient id='g'/></defs>" + rect)))
        for bad in ('<image href="x"/>', '<rect onload="x()"/>', '<rect style="fill:red"/>',
                    '<a href="javascript:x()"><rect/></a>', '<use href="#a"/>', "<foreignObject/>",
                    '<rect fill="url(https://example.org/x)"/>', '<rect x="NaN"/>', "<rect", "", "<g/>",
                    "<!-- c --><rect/>", "<rect/>" * 2000):
            with self.assertRaises(ValueError, msg=bad[:40]):
                catalog.clean_svg(SVG % bad)
        with self.assertRaises(ValueError):
            catalog.clean_svg((SVG % rect).replace("0 0 320 200", "0 0 10 10"))

    def test_what_was_set_aside_is_said(self):
        rnd = self.propose(4)
        self.applied(rnd, [self.reject(rnd, 1, "useful")]
                     + [self.check(rnd, i) for i in (2, 3)]
                     + [self.check(rnd, 4, status="refuted", evidence=GOOD, shows="it does round")])
        self.ok("grid", self.run_dir, "--finish")
        self.ok("finalize", self.run_dir)
        self.assertEqual(self.shown()["notes"]["out"], [["entry 01 1", "why"], ["entry 01 4", "it does round"]])


class TestCriteria(GridFixture):
    with_object = False
    init_args = ("--rounds", "2", "--cells", "4", "--criterion", "real | Does it exist?",
                 "--criterion", "own form | Has it its own form or use?")

    def test_the_criteria_are_those_chosen_for_the_subject(self):
        self.assertIn("- own form: Has it its own form or use?", self.read("framing.md"))
        self.assertIn("- new: ", self.read("framing.md"))  # always there
        self.assertNotIn("- useful:", self.read("framing.md"))
        rnd = self.propose(2, files="none", Where="")
        answers = {"new": True, "real": True, "own form": True}
        self.assertIn("own form", self.judge(rnd, [self.check(rnd, 1), self.check(rnd, 2)])[2])
        data = self.applied(rnd, [self.check(rnd, 1, criteria=answers), self.check(
            rnd, 2, criteria=dict(answers, **{"own form": False}), reason="a variant")])
        self.assertEqual((data["kept"], data["rejected"]), (1, 1))
        self.assertIn("[OWN FORM] entry 01 2: a variant", self.read("exclusions.md"))

    def test_a_criterion_needs_a_question(self):
        path = os.path.join(self.tmp.name, "bad")
        self.assertIn("name | yes/no question", run(
            "init", path, "--mode", "explore", "--question", "Q", "--criterion", "real")[2])


class TestStartingList(GridFixture):
    with_object = False

    def setUp(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("001. Bar chart (Column) — [Comparison]\n\n002. Line chart — [Time]\n"
                    "- Pie chart | Comparison\nBox-plot\n")
        self.addCleanup(os.unlink, f.name)
        self.init_args = ("--rounds", "1", "--cells", "4", "--list", f.name)
        super().setUp()

    def test_the_run_goes_on_from_a_list_the_user_has(self):
        self.assertEqual([(r["name"], [c["title"] for c in r["cells"]]) for r in self.shown()["rows"]],
                         [("Comparison", ["Bar chart (Column)", "Pie chart"]),
                          ("Time", ["Line chart"]), ("Start", ["Box-plot"])])
        self.assertIn("### Comparison (2)", self.read("exclusions.md"))
        rnd = self.propose(4, family="Comparison", files="none", Where="")
        data = self.applied(rnd, [self.reject(rnd, 1, "new", of="U1")]
                            + [self.check(rnd, i) for i in (2, 3, 4)])
        self.assertEqual((data["dup"], data["progress"]["cells"], data["progress"]["new_per_round"]),
                         (1, 7, "3"))
        self.assertEqual(self.read("list.txt").splitlines()[4], "005. entry 01 2 — [Comparison]")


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
