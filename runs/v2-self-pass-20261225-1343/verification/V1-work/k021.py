import sys, os, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
spec = importlib.util.spec_from_file_location("ledger", LEDGER); led = importlib.util.module_from_spec(spec); spec.loader.exec_module(led)
cases = ["Read: 10/10\n- Blocked: https://github.com/x — 404",
         "Read: 10/10\n**Blocked:** https://github.com/x — 404",
         "Read: 10/10\n* Blocked: https://github.com/x — 404",
         "Read: 10/10\nBlocked: https://github.com/x — 404",
         "**Read:** 10/10",
         "- Read: 10/10"]
for c in cases:
    print(repr(c), "->", led.read_access(c))
print("\n== end-to-end: dry round with bulleted Blocked line ==")
d = run_dir("K02.1"); init(d)
L("next", d)
write_round(d, "01", "A1", "Read: 10/10 (x)\n- Blocked: https://github.com/x — 404", verdicts=[], angle="A1")
L("record", d)
s = state(d)
print("sources:", s["sources"])
print("A1 status:", [ (a["id"], a["status"]) for a in s["investigations"][0]["angles"]])
print("rounds:", [(r["round"], r.get("outcome")) for r in s["rounds"]])
print("\n== control: plain Blocked line ==")
d2 = run_dir("K02.1-control"); init(d2)
write_round(d2, "01", "A1", "Read: 10/10 (x)\nBlocked: https://github.com/x — 404", verdicts=[], angle="A1")
L("record", d2)
s2 = state(d2)
print("sources:", s2["sources"])
print("A1 status:", [ (a["id"], a["status"]) for a in s2["investigations"][0]["angles"]])
