"""Runs that aim at a coverage: witnesses measure the bag, the measure drives the run."""

import os
import random
import unittest

from test_grid import GridFixture
from test_ledger import run

import grid


class CoverageFixture(GridFixture):
    init_args = ("--rounds", "6", "--cells", "4", "--target", "80")
    with_object = False

    def rounds(self, n):
        for _ in range(n):
            data = self.draw(4, files="none")
        return data

    def witness(self, again, new, twice=0, bad=0, files="none", **fields):
        """A blind agent that finds `again` listed entries and `new` ones."""
        listed = [i["id"] for i in grid.on_list(self.state())]
        n = again + new + twice + bad
        rnd = self.blind_file([f"witness {self.due()['round']} {i}" for i in range(1, n + 1)],
                              files=files, **fields)
        checks = [self.reject(rnd, i, "new", of=listed[(i - 1) % again if again else 0])
                  for i in range(1, again + twice + 1)]
        checks += [self.reject(rnd, i) for i in range(again + twice + 1, again + twice + bad + 1)]
        checks += [self.check(rnd, i) for i in range(again + twice + bad + 1, n + 1)]
        return self.applied(rnd, checks)

    def due(self):
        return self.ok("next", self.run_dir)

    def blind_file(self, names, head="", files="none", family="Money"):
        due = self.due()
        self.assertEqual(due["action"], "witness")
        lines = [f"# Round {due['round']}"] + ([head] if head else []) + [f"Files read: {files}"]
        for i, name in enumerate(names, 1):
            lines += [f"## C{due['round']}.{i} {name}", f"- Category: {family}", "- Idea: x"]
        with open(os.path.join(self.run_dir, "rounds", f"r{due['round']}-candidates.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("\n".join(lines + ([] if names else ["ZERO ITEMS"])) + "\n")
        return due["round"]

    def stop(self):
        return self.state()["investigations"][0]["stop"]


class TestSchedule(CoverageFixture):

    def test_a_witness_is_asked_after_two_rounds_and_told_nothing(self):
        self.assertEqual(self.rounds(1)["next"]["action"], "draw")
        due = self.rounds(1)["next"]
        self.assertEqual((due["action"], due["after_round"], due["cells"]), ("witness", 2, 20))
        self.assertIn("prompts/witness.md", due["do"][0])
        self.assertIn("WITNESS=yes", due["do"][2])
        self.assertNotIn("entry 01", " ".join(due["do"]))
        self.assertNotIn("entry 01", self.read("framing.md"))

    def test_under_the_target_the_search_goes_on_until_the_bag_says_to_measure(self):
        self.rounds(2)
        data = self.witness(again=4, new=6)  # 40% covered: a bag of about 19
        self.assertEqual(data["progress"]["coverage"]["percent"], 40)
        self.assertEqual(data["progress"]["coverage"]["bag_at_least"], 19)
        self.assertEqual(data["next"]["grid_round"], "3 of 6")
        self.assertIn("the search goes on", data["say"])
        due = self.rounds(1)["next"]  # 18 found, more than 80% of 19: worth measuring
        self.assertEqual(due["action"], "witness")

    def test_a_large_bag_is_not_measured_at_every_round(self):
        self.rounds(2)
        self.witness(again=1, new=9)
        actions = [self.rounds(1)["next"]["action"] for _ in range(3)]
        self.assertEqual(actions, ["draw", "draw", "witness"])

    def test_the_target_needs_two_witnesses_then_the_run_stops_by_itself(self):
        self.rounds(2)
        data = self.witness(again=8, new=2)
        self.assertEqual(data["next"]["action"], "witness")
        self.assertIn("one more measure", data["say"])
        data = self.witness(again=9, new=1)
        self.assertEqual(data["next"]["action"], "finish")
        self.assertIn("reached", data["say"])
        self.assertEqual(self.stop(), "target (85% covered, 80% asked)")
        self.assertEqual(data["progress"]["rounds"], "2 of 6")
        say = self.ok("finalize", self.run_dir)["say"]
        for text in ("11 new entries, by round: 4, 4, and 3 from the measures", "Coverage: 85%, 17 of the 20",
                     "at least about", "was reached", "probably lower"):
            self.assertIn(text, say)

    def test_a_lucky_witness_does_not_stop_the_run(self):
        self.rounds(2)
        self.witness(again=8, new=2)
        data = self.witness(again=4, new=6)
        self.assertEqual(data["progress"]["coverage"]["percent"], 60)
        self.assertEqual(data["next"]["grid_round"], "3 of 6")

    def test_the_rounds_given_are_a_ceiling_and_the_end_is_measured(self):
        while True:
            due = self.due()
            if due["action"] == "finish":
                break
            self.witness(again=2, new=8) if due["action"] == "witness" else self.rounds(1)
        state = self.state()
        self.assertEqual(sum(r["closed"] for r in state["grid"]["rounds"]), 6)
        self.assertEqual(state["grid"]["witnesses"][-1]["after"], 6)
        self.assertEqual(self.stop(), "budget (6 of 6 rounds)")
        self.assertIn("NOT reached", self.ok("finalize", self.run_dir)["say"])

    def test_a_dry_round_is_measured_not_believed(self):
        self.rounds(1)
        self.propose([], files="none", missing="no")
        self.assertEqual(self.ok("record", self.run_dir)["next"]["action"], "witness")
        self.assertEqual(self.witness(again=2, new=8)["next"]["action"], "draw")


class TestCounting(CoverageFixture):

    def test_only_entries_on_the_list_count_as_found_again(self):
        self.rounds(2)
        data = self.witness(again=3, new=3, twice=2, bad=2)
        self.assertEqual({k: data["progress"]["coverage"][k] for k in ("again", "brought", "percent")},
                         {"again": 3, "brought": 6, "percent": 50})
        self.assertEqual(data["progress"]["new_from_witnesses"], 3)
        self.assertEqual(data["progress"]["cells"], 11)  # what is new is not wasted

    def test_a_repeat_inside_the_batch_or_of_a_rejected_entry_does_not_count(self):
        rnd = self.propose(4, files="none")
        self.applied(rnd, [self.check(rnd, i) for i in (1, 2, 3)] + [self.reject(rnd, 4)])
        self.draw(1, files="none")
        self.rounds(1)
        rnd = self.blind_file(["a", "b", "c"])
        data = self.applied(rnd, [self.check(rnd, 1), self.reject(rnd, 2, "new", of=f"C{rnd}.1"),
                                  self.reject(rnd, 3, "new", of="R01.4")])
        self.assertEqual((data["progress"]["coverage"]["again"], data["progress"]["coverage"]["brought"]), (0, 1))
        self.assertIsNone(data["progress"]["coverage"]["bag_at_least"])
        self.assertIn("much larger", data["say"])

    def test_a_witness_that_brings_nothing_measures_nothing(self):
        self.rounds(2)
        self.blind_file([])
        data = self.ok("record", self.run_dir)
        self.assertNotIn("coverage", data["progress"])
        self.assertIn("says nothing", data["say"])
        self.assertEqual(data["next"]["grid_round"], "3 of 6")

    def test_a_witness_that_saw_the_list_is_refused(self):
        self.rounds(2)
        for head in ("List read: 9/9", "Seen: list.txt"):
            self.blind_file(["a"], head=head)
            code, _, err = run("fill", self.run_dir)
            self.assertEqual(code, 2)
            self.assertIn("measures nothing", err)
        self.blind_file(["a"])
        self.assertEqual(self.ok("fill", self.run_dir)["proposed"], 1)
        self.assertTrue(self.state()["grid"]["now"]["witness"])

    def test_the_list_of_the_user_can_be_found_again(self):
        path = os.path.join(self.tmp.name, "mine.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("Bar chart — [Bars]\nPie chart — [Parts]\n")
        self.run_dir = os.path.join(self.tmp.name, "mine")
        self.ok("init", self.run_dir, "--mode", "explore", "--question", "Q", "--rounds", "1",
                "--cells", "4", "--target", "80", "--list", path)
        self.rounds(1)
        self.assertEqual(self.witness(again=6, new=0)["progress"]["coverage"]["again"], 6)


class TestPage(CoverageFixture):

    def test_the_page_shows_the_witness_at_work_then_the_measure(self):
        self.rounds(2)
        now = self.shown()["now"]
        self.assertEqual((now["role"], now["witness"], now["cells"]), ("Agent", True, 20))
        self.witness(again=5, new=5)
        shown = self.shown()
        self.assertEqual(shown["cover"], {"p": 50, "b": 16})
        self.assertEqual(shown["new"], [4, 4])  # a measure is not a round
        self.assertEqual([c["turn"] for r in shown["rows"] for c in r["cells"]], [1] * 4 + [2] * 9)


class TestOptions(CoverageFixture):

    def test_the_target_is_checked(self):
        for value in ("0", "49", "100"):
            code, _, err = run("init", os.path.join(self.tmp.name, "x"), "--mode", "explore",
                               "--question", "Q", "--target", value)
            self.assertEqual((code, "50 to 99" in err), (2, True))
        code, _, err = run("init", os.path.join(self.tmp.name, "x"), "--mode", "explore", "--question",
                           "Q", "--target", "90", *sum((["--angle", f"a{i} | b"] for i in range(3)), []))
        self.assertEqual((code, "grid run" in err), (2, True))
        self.assertEqual(run("grid", self.run_dir, "--finish", "--target", "90")[0], 2)

    def test_rounds_asked_for_after_the_target_are_all_done(self):
        self.rounds(2)
        for _ in range(2):
            self.witness(again=8, new=0)
        self.assertEqual(self.due()["action"], "finish")
        self.assertEqual(self.ok("grid", self.run_dir, "--more", "3")["next"]["grid_round"], "3 of 5")
        actions = [self.rounds(1)["next"]["action"] for _ in range(3)]
        self.assertEqual(actions, ["draw", "draw", "finish"])


class TestLater(CoverageFixture):
    init_args = ("--rounds", "2", "--cells", "4")

    def test_without_a_target_nothing_changes(self):
        data = self.rounds(2)
        self.assertEqual(data["next"]["action"], "finish")
        self.assertNotIn("coverage", data["progress"])
        self.assertNotIn("target", data["progress"])
        self.assertIsNone(self.shown()["cover"])
        self.assertIn("stopped where it was asked to", self.ok("finalize", self.run_dir)["say"])

    def test_a_finished_run_can_be_measured(self):
        self.rounds(2)
        self.ok("finalize", self.run_dir)
        self.assertEqual(self.ok("grid", self.run_dir, "--target", "90")["next"]["action"], "witness")
        data = self.witness(again=5, new=5)
        self.assertEqual(data["next"]["action"], "finish")  # no round was given
        self.assertEqual(self.stop(), "budget (2 of 2 rounds)")
        self.ok("finalize", self.run_dir)
        self.assertEqual(self.shown()["cover"], {"p": 50, "b": 16})
        self.assertIn("Coverage: 50%", self.ok("grid", self.run_dir))

    def test_a_target_with_rounds_measures_first_then_searches(self):
        self.rounds(2)
        self.ok("finalize", self.run_dir)
        self.ok("grid", self.run_dir, "--target", "90", "--more", "2")
        self.assertEqual(self.witness(again=5, new=5)["next"]["grid_round"], "3 of 4")


class TestWithAnObject(CoverageFixture):
    with_object = True

    def test_files_nobody_read_keep_the_run_going(self):
        for _ in range(2):
            self.draw(4, files="object/app/a.py")
        data = self.witness(again=8, new=0, files="object/app/a.py")
        self.assertEqual(data["next"]["action"], "draw")
        self.assertEqual(data["next"]["files_never_read"], 1)

    def test_a_witness_that_read_nothing_is_asked_for_again(self):
        self.draw(4)
        self.draw(4)
        data = self.witness(again=8, new=0)
        self.assertEqual((data["outcome"], data["next"]["action"]), ("unread", "witness"))
        self.assertIn("nothing was measured", data["say"])


class TestEstimate(unittest.TestCase):

    @staticmethod
    def bag(found, again, new):
        state = {"items": [{"state": "kept", "angle": "A", "round": "01"}] * (found + new),
                 "grid": {"witnesses": [{"draw": "02", "after": 1, "again": again, "new": new, "listed": found}]}}
        return grid.coverage(state)

    def test_the_size_of_a_known_bag_is_found(self):
        """300 balls, 120 taken out, 60 drawn again: right on average."""
        rng, sizes = random.Random(7), []
        for _ in range(400):
            taken = set(rng.sample(range(300), 120))
            again = sum(ball in taken for ball in rng.sample(range(300), 60))
            sizes.append(self.bag(120, again, 60 - again)["bag_at_least"])
        self.assertAlmostEqual(sum(sizes) / len(sizes), 300, delta=12)

    def test_the_bag_is_never_smaller_than_the_list(self):
        self.assertEqual(self.bag(50, 20, 0)["bag_at_least"], 50)
        self.assertEqual(self.bag(5, 1, 9)["bag_at_least"], 32)


if __name__ == "__main__":
    unittest.main()
