import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
print("== init without --object; three dry ZERO ITEMS rounds with 'Read: 0/0' ==")
d = run_dir("K02.4"); init(d)
print("snapshot:", state(d)["snapshot"])
for rnd, ang in (("01", "A1"), ("02", "A2"), ("03", "A3")):
    write_round(d, rnd, ang, "Read: 0/0", verdicts=[], angle=ang)
    L("record", d)
s = state(d)
print("stop:", s["investigations"][0]["stop"], "| phase:", s["phase"])
print("angles:", [(a["id"], a["status"], a["rounds"]) for a in s["investigations"][0]["angles"]])
print("sources:", s["sources"])
print("unread_in_a_row:", s["counters"]["unread_in_a_row"])
L("next", d)
