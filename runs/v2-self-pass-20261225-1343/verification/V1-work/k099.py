import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
W = os.path.dirname(os.path.abspath(__file__))
print("\n== end-to-end: snapshot of the 7 object files (2220 lines); dry round reads only ledger.py ==")
d = run_dir("K09.9")
init(d, extra=["--object", os.path.join(W, "objcopy", "SKILL.md"), "--object", os.path.join(W, "objcopy", "prompts"), "--object", os.path.join(W, "objcopy", "ledger.py")])
s = state(d); print("snapshot files:", len(s["snapshot"]))
write_round(d, "01", "A1", "Read: 1621/1621 (object/ledger.py)", verdicts=[], angle="A1")
L("record", d)
s = state(d)
print("A1:", [(a["id"], a["status"]) for a in s["investigations"][0]["angles"]][0], "| round 01 read:", s["rounds"][0].get("read"), "outcome:", s["rounds"][0].get("outcome"))
