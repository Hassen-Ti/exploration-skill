"""K03.7: a COMPLETE report written per writer.md's template, with a 600-word user plan copied
unchanged into IDEA (FINAL VERSION), run through finalize on a scratch run."""
import json, os, shutil, subprocess, sys
W = sys.argv[1]; R = os.path.join(W, "k037"); L = [sys.executable, "-I", os.path.join(W, "ledger.py")]
def run(*a):
    p = subprocess.run(L + list(a), capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")
shutil.rmtree(R, ignore_errors=True)
print(run("init", R, "--mode", "complete", "--question", "what did we forget in the plan",
          "--angle", "assumptions | a", "--angle", "risks | b", "--angle", "first step | c",
          "--profile", "quick", "--presence", "headless", "--goal", "launch | 100 users | 1 month")[0])
print("stop:", run("stop", R)[1].replace("\n", " ")[:200])
print("next:", run("next", R)[1].replace("\n", " "))
print("status rc:", run("status", R)[0])
plan = " ".join(f"word{n}" for n in range(600))  # stands for a 600-word user plan, kept unchanged
s = json.load(open(os.path.join(R, "state.json")))
rounds = s["counters"]["total_rounds"]; stop = s["investigations"][0]["stop"]
report = f"""QUESTION
What did we forget in the plan?

VERDICT
Incomplete: the run was interrupted; nothing confirmed.

ASSUMED GOAL AND LIMITS
launch | 100 users | 1 month

IDEA (FINAL VERSION)
{plan}

WHAT WAS ADDED
none

DECISIONS FOR YOU
none

REJECTED
none

REMAINING BLIND SPOTS
all angles open

COVERAGE
complete, quick | {rounds} rounds, stop {stop} | angles 0 closed / 3 open / 0 blocked | verified 0 of 0 | not measured | no failures | all sources read

ANNEX — all items
<leave this line as it is>
"""
open(os.path.join(R, "report.md"), "w").write(report)
body = report.partition("ANNEX")[0]
print("body words (text.split):", len(body.split()), "| idea section words:", len(plan.split()))
rc, out = run("finalize", R)
print("finalize rc:", rc); print(out)
