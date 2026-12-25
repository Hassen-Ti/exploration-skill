"""Tests for skills/exclusion-exploration/scripts/ledger.py (stdlib unittest).

Run: python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("LEDGER_DIR") or os.path.join(
    HERE, "..", "skills", "exclusion-exploration", "scripts"))

import ledger  # noqa: E402


def run(*argv):
    """Run the CLI; return (exit code, parsed JSON or text, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ledger.main([str(a) for a in argv])
    text = out.getvalue()
    try:
        data = json.loads(text) if text.strip() else None
    except json.JSONDecodeError:
        data = text
    return code, data, err.getvalue()


class RunFixture(unittest.TestCase):
    """A temporary run with helpers that play the generator and the judge."""

    angles = ["alpha | first scope", "beta | second scope", "gamma | third scope"]
    mode = "explore"
    profile = "standard"
    extra_init = ()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.obj = os.path.join(self.tmp.name, "object.md")
        with open(self.obj, "w", encoding="utf-8") as handle:
            handle.write("line one\nthe budget is ten rounds\nline three\n")
        self.run_dir = os.path.join(self.tmp.name, "run")
        args = ["init", self.run_dir, "--mode", self.mode, "--question", "Q?",
                "--profile", self.profile, "--object", self.obj]
        for angle in self.angles:
            args += ["--angle", angle]
        code, data, err = run(*args, *self.extra_init)
        self.assertEqual(code, 0, err)
        self.init = data

    def state(self):
        with open(os.path.join(self.run_dir, "state.json"), encoding="utf-8") as h:
            return json.load(h)

    def next(self, *extra):
        code, data, err = run("next", self.run_dir, *extra)
        self.assertEqual(code, 0, err)
        return data

    def play(self, keeps=0, dups=(), quality=0, kind="items", angle=None,
             priority=2, extra_verdicts=(), n_candidates=None, new_angles=(),
             read="3/3", blocked=(), read_files="object.md"):
        """Write a candidates file and a verdict file for the due round.
        `read` is the generator's `Read:` line (None leaves it out) and
        `blocked` its `Blocked:` lines."""
        due = self.next()
        rnd = due["round"]
        if angle is None:
            angle = due.get("angle", "BLIND" if kind == "blind" else None)
        verdicts = []
        n = 0
        for _ in range(keeps):
            n += 1
            label = f"item {rnd}.{n}"
            v = {"candidate": f"C{rnd}.{n}", "verdict": "KEEP", "label": label,
                 "location": "object/object.md:2", "priority": priority, "cost": 1,
                 "item": "Mechanism: m. Prediction: p."}
            if kind in ("blind", "items"):
                v["angle"] = due.get("angle") or "A1"
            verdicts.append(v)
        for target in dups:
            n += 1
            verdicts.append({"candidate": f"C{rnd}.{n}", "verdict": "DUP",
                             "of": target})
        for _ in range(quality):
            n += 1
            verdicts.append({"candidate": f"C{rnd}.{n}", "verdict": "NOTEST",
                             "label": "vague", "reason": "vague"})
        verdicts.extend(extra_verdicts)
        n_cand = n + len(extra_verdicts) if n_candidates is None else n_candidates
        cands = [f"## C{rnd}.{i} title" for i in range(1, n_cand + 1)]
        with open(os.path.join(self.run_dir, "rounds", f"r{rnd}-candidates.md"),
                  "w", encoding="utf-8") as handle:
            head = [f"# Round {rnd}"]
            if read is not None:
                head.append(f"Read: {read} ({read_files})")
            head += [f"Blocked: {b}" for b in blocked]
            handle.write("\n".join(head) + "\n"
                         + ("\n".join(cands) or "ZERO ITEMS") + "\n")
        batch = {"round": rnd, "kind": kind, "angle": angle, "verdicts": verdicts,
                 "new_angles": list(new_angles)}
        with open(os.path.join(self.run_dir, "rounds", f"r{rnd}-verdicts.json"),
                  "w", encoding="utf-8") as handle:
            json.dump(batch, handle)
        return run("record", self.run_dir)


class TestInit(RunFixture):

    def test_files_and_snapshot(self):
        for name in ("state.json", "framing.md", "log.md", "exclusions.md",
                     "items.md", "object/object.md"):
            self.assertTrue(os.path.exists(os.path.join(self.run_dir, name)), name)
        self.assertEqual(self.init["next"]["angle"], "A1")
        with open(os.path.join(self.run_dir, "framing.md"), encoding="utf-8") as h:
            self.assertIn("A2 beta: second scope", h.read())

    def test_refuses_to_overwrite_a_run(self):
        code, _, err = run("init", self.run_dir, "--mode", "explore", "--question",
                           "Q", "--angle", "a", "--angle", "b", "--angle", "c")
        self.assertEqual(code, 2)
        self.assertIn("already holds a run", err)

    def test_angle_count(self):
        code, _, err = run("init", os.path.join(self.tmp.name, "r2"), "--mode",
                           "explore", "--question", "Q", "--angle", "a")
        self.assertEqual(code, 2)
        self.assertIn("3 to 10", err)


class TestValidation(RunFixture):

    def test_missing_verdict_is_refused_and_changes_nothing(self):
        before = self.state()
        code, _, err = self.play(keeps=1, n_candidates=3)
        self.assertEqual(code, 2)
        self.assertIn("exactly one verdict", err)
        self.assertEqual(before, self.state())

    def test_dup_of_unknown_item(self):
        code, _, err = self.play(dups=["K99.1"])
        self.assertEqual(code, 2)
        self.assertIn("unknown item", err)

    def test_long_label_and_missing_scores(self):
        bad = {"candidate": "C01.1", "verdict": "KEEP",
               "label": " ".join(["w"] * 13), "priority": 2, "cost": 1}
        code, _, err = self.play(extra_verdicts=[bad])
        self.assertEqual(code, 2)
        self.assertIn("label", err)
        bad = {"candidate": "C01.1", "verdict": "KEEP", "label": "ok"}
        code, _, err = self.play(extra_verdicts=[bad])
        self.assertIn("priority", err)

    def test_wrong_angle(self):
        code, _, err = self.play(keeps=1, angle="A3")
        self.assertEqual(code, 2)
        self.assertIn("scheduled on A1", err)

    def test_opposite_only_in_explain(self):
        bad = {"candidate": "C01.1", "verdict": "OPPOSITE", "reason": "x"}
        code, _, err = self.play(extra_verdicts=[bad])
        self.assertEqual(code, 2)
        self.assertIn("EXPLAIN", err)

    def test_more_than_ten_candidates(self):
        code, _, err = self.play(keeps=11)
        self.assertEqual(code, 2)
        self.assertIn("stop at 10", err)


class TestLoop(RunFixture):

    def test_within_batch_dup_and_split(self):
        split = {"candidate": "C01.3", "verdict": "SPLIT", "into": [
            {"label": "part a", "priority": 2, "cost": 1, "angle": "A1"},
            {"label": "part b", "priority": 2, "cost": 1, "angle": "A1"}]}
        code, data, err = self.play(
            keeps=1, extra_verdicts=[
                {"candidate": "C01.2", "verdict": "DUP", "of": "C01.1",
                 "detail": "same, line 3"}, split])
        self.assertEqual(code, 0, err)
        self.assertEqual(data["kept_ids"], ["K01.1", "K01.2", "K01.3"])
        item = [i for i in self.state()["items"] if i["id"] == "K01.1"][0]
        self.assertTrue(item["details"])

    def test_dry_round_closes_noisy_needs_two(self):
        self.play(keeps=2)                          # A1 productive
        code, data, _ = self.play()                 # A2: zero items -> dry
        self.assertEqual(data["outcome"], "dry")
        self.assertEqual(data["angle_status"], "closed")
        code, data, _ = self.play(quality=3)        # A3: all NOTEST -> noisy
        self.assertEqual(data["outcome"], "noisy")
        self.assertEqual(data["angle_status"], "open")

    def test_v1_false_saturation_does_not_happen(self):
        """K01.1: v1 stopped with 'saturation' at round 7 in this scenario."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = os.path.join(tmp.name, "run6")
        args = ["init", self.run_dir, "--mode", "explore", "--question", "Q"]
        for name in "ABCDEF":
            args += ["--angle", name]
        self.assertEqual(run(*args)[0], 0)
        for keeps in (6, 4, 0, 3, 2, 0):            # first pass, one per angle
            self.assertEqual(self.play(keeps=keeps)[0], 0)
        code, data, _ = self.play()                 # round 7: empty on A1
        self.assertEqual(code, 0)
        self.assertNotEqual(data["next"]["action"], "phase-1-done")
        st = self.state()
        self.assertIsNone(st["investigations"][0]["stop"])

    def test_scheduler_prefers_overflow_then_yield(self):
        self.play(keeps=3)
        self.play(keeps=10)                         # A2 hits the cap
        self.play(keeps=5)
        self.assertEqual(self.next()["angle"], "A2")
        self.play(keeps=1)                          # A2 now yields 1
        self.assertEqual(self.next()["angle"], "A3")

    def test_saturation_needs_angle_gap_and_blind(self):
        for _ in range(3):
            self.play()                              # all three dry -> closed
        self.assertEqual(self.next()["action"], "angle-gap")
        code, data, err = self.play(kind="angles", angle=None)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.next()["action"], "blind")
        code, data, err = self.play(kind="blind", angle="BLIND")
        self.assertEqual(code, 0, err)
        action = self.next()
        self.assertEqual(action["action"], "report")
        self.assertEqual(self.state()["investigations"][0]["stop"], "saturation")

    def test_blind_draw_finding_new_items_reopens(self):
        self.play(keeps=1)
        self.play()
        self.play()
        code, data, _ = self.play(dups=["K01.1"])   # A1 dry now
        self.assertEqual(self.next()["action"], "angle-gap")
        self.play(kind="angles", angle=None)
        code, data, err = self.play(kind="blind", angle="BLIND", keeps=1,
                                    dups=["K01.1"])
        self.assertEqual(code, 0, err)
        st = self.state()
        self.assertEqual(st["investigations"][0]["coverage_estimate"],
                         "1/2 blind items already known")
        self.assertEqual(self.next()["action"], "round")   # angle reopened

    def test_angle_gap_adds_an_angle(self):
        for _ in range(3):
            self.play()
        code, data, err = self.play(kind="angles", angle=None, keeps=1)
        self.assertEqual(code, 0, err)
        self.assertEqual(data["new_angles"], ["A4"])
        self.assertEqual(self.next()["angle"], "A4")

    def test_budget_stop_then_verify_then_report(self):
        st = self.state()
        limit = st["investigations"][0]["round_limit"]
        self.assertEqual(limit, 24)
        for _ in range(limit):
            code, _, err = self.play(keeps=1)
            self.assertEqual(code, 0, err)
        action = self.next()
        self.assertEqual(action["action"], "verify")
        self.assertEqual(self.state()["investigations"][0]["stop"], "budget")
        self.assertEqual(len(action["items"]), 20)
        self.assertEqual(len(action["batches"]), 4)

    def test_two_failures_stop_and_still_report(self):
        run("fail", self.run_dir, "--role", "generator", "--kind", "timeout")
        code, data, _ = run("fail", self.run_dir, "--role", "judge")
        self.assertEqual(code, 0)
        self.assertEqual(self.state()["investigations"][0]["stop"],
                         "failed (PHASE 1)")
        self.assertEqual(data["next"]["action"], "report")

    def test_wave(self):
        action = self.next("--wave", "4")
        self.assertEqual(action["action"], "wave")
        self.assertEqual([r["angle"] for r in action["rounds"]], ["A1", "A2", "A3"])
        self.assertEqual([r["round"] for r in action["rounds"]], ["01", "02", "03"])


class TestVerifyAndFinalize(RunFixture):

    def _to_phase_2(self):
        self.play(keeps=2, priority=3)
        self.play(dups=["K01.1"])
        self.play()
        code, data, _ = self.play(dups=["K01.2"])   # A1 dry
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND")
        return self.next()

    def _results(self, results, name="V1"):
        path = os.path.join(self.run_dir, "verification", f"{name}.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"batch": name, "results": results}, handle)
        return run("verified", self.run_dir, path)

    def test_verified_needs_evidence(self):
        action = self._to_phase_2()
        self.assertEqual(action["action"], "verify")
        code, _, err = self._results([{"item": "K01.1", "status": "confirmed"}])
        self.assertEqual(code, 2)
        self.assertIn("needs evidence", err)

    def test_full_finalize_with_recheck(self):
        self._to_phase_2()
        code, _, err = self._results([
            {"item": "K01.1", "status": "confirmed",
             "evidence": 'object/object.md:2 "the budget is ten rounds"'},
            {"item": "K01.2", "status": "confirmed",
             "evidence": 'object/object.md:2 "a quote that is not there"'}])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.next()["action"], "report")
        run("status", self.run_dir)
        total = self.state()["counters"]["total_rounds"]
        report = (
            "QUESTION\nQ?\n\nVERDICT\nTwo findings [K01.1].\n\n"
            "KEY FINDINGS\n- [K01.2] second\n\nTO SETTLE\n\n"
            f"COVERAGE\nexplore, standard | {total} rounds, saturation | "
            "verified 2 of 2 | not measured\n\nACTION\nFix.\n\nANNEX — all items\n")
        with open(os.path.join(self.run_dir, "report.md"), "w", encoding="utf-8") as h:
            h.write(report)
        code, data, _ = run("finalize", self.run_dir)
        self.assertEqual(code, 1)
        self.assertEqual(data["downgraded"], ["K01.2"])
        self.assertTrue(any("K01.2 is in KEY FINDINGS" in p for p in data["problems"]))
        # Writer re-run: K01.2 moves to TO SETTLE, verified count is now 1.
        report = report.replace("KEY FINDINGS\n- [K01.2] second\n\nTO SETTLE\n",
                                "KEY FINDINGS\n\nTO SETTLE\n- [K01.2] second\n")
        report = report.replace("verified 2 of 2", "verified 1 of 2")
        with open(os.path.join(self.run_dir, "report.md"), "w", encoding="utf-8") as h:
            h.write(report)
        code, data, _ = run("finalize", self.run_dir)
        self.assertEqual(code, 0, data)
        with open(os.path.join(self.run_dir, "report.md"), encoding="utf-8") as h:
            final = h.read()
        self.assertEqual(final.count("| K01.1 |"), 1)
        self.assertEqual(self.next()["action"], "done")

    def test_regulated_needs_official(self):
        st = self.state()
        st["regulated"] = True
        with open(os.path.join(self.run_dir, "state.json"), "w") as h:
            json.dump(st, h)
        self._to_phase_2()
        code, _, err = self._results([
            {"item": "K01.1", "status": "confirmed",
             "evidence": "https://example.org/rule \"the rule says so\""}])
        self.assertEqual(code, 2)
        self.assertIn("official", err)

    def test_extend_resumes_and_marks(self):
        self._to_phase_2()
        code, data, err = run("extend", self.run_dir, "--angle", "delta | new")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["next"]["angle"], "A4")
        self.play(keeps=1)
        run("status", self.run_dir)
        with open(os.path.join(self.run_dir, "annex.md"), encoding="utf-8") as h:
            self.assertIn("(+resume)", h.read())


class TestExplain(RunFixture):
    mode = "explain"
    angles = ["observation is wrong | measurement", "supplier | cost", "transport | fees"]

    def test_deepen_breadth_first(self):
        keep = {"candidate": "C01.1", "verdict": "KEEP", "label": "supplier change",
                "priority": 3, "cost": 1, "actionable": False, "angle": "A1"}
        self.play(extra_verdicts=[keep])
        for _ in range(2):
            self.play()
        self.play(dups=["K01.1"])
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND")
        action = self.next()
        self.assertEqual(action["action"], "verify")
        # A third of the 20 verifications is held back for sub-causes.
        self.assertLessEqual(len(action["items"]), 20)
        path = os.path.join(self.run_dir, "verification", "V1.json")
        with open(path, "w") as h:
            json.dump({"batch": "V1", "results": [{
                "item": "K01.1", "status": "confirmed", "actionable": False,
                "evidence": 'object/object.md:2 "the budget is ten rounds"'}]}, h)
        self.assertEqual(run("verified", self.run_dir, path)[0], 0)
        self.assertEqual(self.next()["action"], "deepen")
        code, data, err = run("deepen", self.run_dir)
        self.assertEqual(code, 0, err)
        self.assertEqual(data["deepened"], ["I1"])
        nxt = self.next()
        self.assertEqual(nxt["investigation"], "I1")
        with open(os.path.join(self.run_dir, "exclusions.md"), encoding="utf-8") as h:
            self.assertIn("Parent causes", h.read())


class TestUnreadableSource(RunFixture):
    """A source that cannot be read must never pass for an exhausted angle,
    and the report must say that it was not read."""

    URL = "https://github.com/example/private-repo"

    def _report(self, verdict, coverage_extra=""):
        run("status", self.run_dir)
        st = self.state()
        total = st["counters"]["total_rounds"]
        stop = st["investigations"][0]["stop"]
        text = (f"QUESTION\nQ?\n\nVERDICT\n{verdict}\n\nCOVERAGE\nexplore, standard | "
                f"{total} rounds, {stop} | verified 0 of 0 | not measured | "
                f"{coverage_extra}\n\n"
                "ACTION\nRead the source.\n\nANNEX — all items\n")
        with open(os.path.join(self.run_dir, "report.md"), "w", encoding="utf-8") as h:
            h.write(text)
        return run("finalize", self.run_dir)

    def test_blocked_source_is_reported_not_called_saturation(self):
        """The failure on purpose: every generator gets HTTP 403 and reads
        nothing. Before the fix this run ended on 'saturation' in 5 rounds,
        with every angle closed: a report claiming full coverage."""
        for _ in range(12):
            if self.next()["action"] != "round":
                break
            code, data, err = self.play(read="0/0", blocked=[f"{self.URL} — HTTP 403"])
            self.assertEqual(code, 0, err)
            self.assertEqual(data["outcome"], "unread")
        st = self.state()
        inv = st["investigations"][0]
        self.assertEqual(inv["stop"], "incomplete (sources blocked)")
        self.assertFalse([a for a in inv["angles"] if a["status"].startswith("closed")])
        self.assertEqual(st["counters"]["total_rounds"], 3)
        self.assertEqual(st["sources"][0]["source"], self.URL)
        status = run("status", self.run_dir)[1]
        self.assertEqual(status["sources_not_read"][0]["source"], self.URL)
        self.assertEqual(self.next()["action"], "report")
        # A report that hides it is refused ...
        code, data, _ = self._report("Nothing confirmed. Strongest lead: none.")
        self.assertEqual(code, 1)
        self.assertTrue(any("VERDICT" in p and "not read" in p for p in data["problems"]))
        self.assertTrue(any("COVERAGE" in p and "not read" in p for p in data["problems"]))
        # ... and one that says it passes; the annex lists the source.
        code, data, _ = self._report(
            "[incomplete] 1 source could not be read: the run is not complete.",
            "1 source not read (see annex)")
        self.assertEqual(code, 0, data)
        with open(os.path.join(self.run_dir, "report.md"), encoding="utf-8") as h:
            self.assertIn(self.URL, h.read())

    def test_partial_read_does_not_close_the_angle(self):
        code, data, err = self.play(read="40/1200")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["outcome"], "unread")
        self.assertEqual(data["angle_status"], "open")

    def test_missing_read_line_counts_as_unread(self):
        code, data, err = self.play(read=None)
        self.assertEqual(code, 0, err)
        self.assertEqual(data["outcome"], "unread")

    def test_full_read_still_closes(self):
        code, data, _ = self.play(read="1200/1200")
        self.assertEqual(data["outcome"], "dry")
        self.assertEqual(data["angle_status"], "closed")

    def test_productive_round_keeps_its_items_and_logs_the_source(self):
        code, data, err = self.play(keeps=2, blocked=["evidence/sales.csv — empty file"])
        self.assertEqual(code, 0, err)
        self.assertEqual(data["outcome"], "productive")
        self.assertEqual(self.state()["sources"][0]["source"], "evidence/sales.csv")

    def test_two_unread_rounds_block_one_angle_and_the_run_goes_on(self):
        for _ in range(6):
            due = self.next()
            if due["action"] != "round":
                break
            if due["angle"] == "A1":
                self.play(read="0/0", blocked=["object/part-a — permission denied"])
            else:
                self.play()                          # A2, A3 read fully, dry
        statuses = {a["id"]: a["status"] for a in self.state()["investigations"][0]["angles"]}
        self.assertEqual(statuses, {"A1": "blocked", "A2": "closed", "A3": "closed"})
        self.assertEqual(self.next()["action"], "angle-gap")
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND")
        self.assertEqual(self.next()["action"], "report")
        self.assertEqual(self.state()["investigations"][0]["stop"],
                         "incomplete (sources blocked)")

    def test_unread_blind_draw_does_not_measure_coverage(self):
        for _ in range(3):
            self.play()
        self.play(kind="angles", angle=None)
        code, data, err = self.play(kind="blind", angle="BLIND", read="0/0",
                                    blocked=[f"{self.URL} — timeout"])
        self.assertEqual(code, 0, err)
        self.assertEqual(data["outcome"], "unread")
        self.assertIsNone(self.state()["investigations"][0]["coverage_estimate"])
        self.assertEqual(self.next()["action"], "blind")    # retried once
        self.play(kind="blind", angle="BLIND", read="0/0")
        inv = self.state()["investigations"][0]
        self.assertIn("not measured", inv["coverage_estimate"])
        self.assertEqual(inv["stop"], "incomplete (sources blocked)")

    def test_source_blocked_at_framing_must_be_reported(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = os.path.join(tmp.name, "run-b")
        code, _, err = run("init", self.run_dir, "--mode", "explore", "--question", "Q?",
                           "--object", self.obj, "--angle", "a", "--angle", "b",
                           "--angle", "c", "--blocked-source", f"{self.URL} | HTTP 404")
        self.assertEqual(code, 0, err)
        for _ in range(3):
            self.play()
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND")
        self.assertEqual(self.state()["investigations"][0]["stop"], "saturation")
        code, data, _ = self._report("Nothing confirmed.")
        self.assertEqual(code, 1)
        code, data, _ = self._report("[incomplete] Nothing confirmed. 1 source could "
                                     "not be read.",
                                     "1 source not read")
        self.assertEqual(code, 0, data)

    def test_orchestrator_can_record_a_blocked_source(self):
        code, data, err = run("blocked", self.run_dir, "https://example.org/doc",
                              "--detail", "proxy refused")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.state()["sources"][0]["origin"], "orchestrator")


class TestKnownDefects(RunFixture):

    def test_snapshot_skips_vcs_caches_and_the_run_itself(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        project = os.path.join(tmp.name, "project")
        for sub in (".git", "node_modules", "__pycache__", "src"):
            os.makedirs(os.path.join(project, sub))
            with open(os.path.join(project, sub, "f.txt"), "w") as h:
                h.write("x\n")
        run_dir = os.path.join(project, "exclusion-runs", "r1")
        code, _, err = run("init", run_dir, "--mode", "explore", "--question", "Q",
                           "--object", project, "--angle", "a", "--angle", "b",
                           "--angle", "c")
        self.assertEqual(code, 0, err)
        copied = os.listdir(os.path.join(run_dir, "object", "project"))
        self.assertEqual(copied, ["src"])


class TestComplete(RunFixture):
    mode = "complete"
    angles = ["unstated assumptions | a", "objections | b", "risks | c"]

    def test_decisions_angle_is_accepted(self):
        decision = {"candidate": "C01.1", "verdict": "KEEP", "label": "pick a pricing model",
                    "priority": 2, "cost": 1, "angle": "decisions"}
        code, data, err = self.play(extra_verdicts=[decision])
        self.assertEqual(code, 0, err)
        item = [i for i in self.state()["items"] if i["id"] == "K01.1"][0]
        self.assertEqual(item["angle"], "decisions")

    def test_complete_report_template_passes_finalize(self):
        """The COMPLETE template must hold every section finalize requires."""
        for _ in range(3):
            self.play()
        self.play(kind="angles", angle=None)
        self.play(kind="blind", angle="BLIND")
        self.assertEqual(self.next()["action"], "report")
        run("status", self.run_dir)
        with open(os.path.join(HERE, "..", "skills", "exclusion-exploration", "prompts",
                               "writer.md"), encoding="utf-8") as h:
            template = h.read().split("## Template, COMPLETE")[1].split("```")[1]
        heads = [line for line in template.splitlines() if line.isupper()]
        body = "\n\n".join(f"{h}\nnothing" for h in heads if h != "COVERAGE")
        total = self.state()["counters"]["total_rounds"]
        report = (body + f"\n\nCOVERAGE\ncomplete, standard | {total} rounds, saturation"
                  " | verified 0 of 0 | not measured\n\nANNEX — all items\n")
        with open(os.path.join(self.run_dir, "report.md"), "w", encoding="utf-8") as h:
            h.write(report)
        code, data, _ = run("finalize", self.run_dir)
        self.assertEqual(code, 0, data)


if __name__ == "__main__":
    unittest.main()
