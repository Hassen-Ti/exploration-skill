import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
def show(d, tag):
    s = state(d); inv = s["investigations"][0]
    print(f"[{tag}] total_rounds={s['counters']['total_rounds']} angles={[(a['id'], a['status'], a['rounds']) for a in inv['angles']]}")
A = ("A1n | s1", "A2n | s2", "A3n | s3", "A4n | s4")
print("== generator failure inside a 4-wave ==")
d = run_dir("K01.1"); init(d, angles=A)
p = L("next", d, "--wave", "4")
for rnd, ang in (("01","A1"),("02","A2"),("03","A3"),("04","A4")):
    write_round(d, rnd, ang, "Read: 10/10 (x)")      # wave generators write in parallel
write_round(d, "01", "A1", "Read: 10/10 (x)", verdicts=[], angle="A1")
L("record", d)
L("fail", d, "--role", "generator", "--kind", "other", "--note", "A2 generator failed twice")
print("rounds/ now:", sorted(os.listdir(os.path.join(d, "rounds"))))
L("next", d)
print("-- r03-candidates.md header:", open(os.path.join(d, "rounds", "r03-candidates.md")).readline().strip())
print("-- judge of r03 labels it from the file header (A3):")
write_round(d, "03", "A3", "Read: 10/10 (x)", verdicts=[], angle="A3")
L("record", d)
print("-- judge re-run with the refusal message, labels A2:")
write_round(d, "03", "A3", "Read: 10/10 (x)", verdicts=[], angle="A2")
L("record", d)
show(d, "after r03 recorded as A2")
L("next", d)
print("-- r04-candidates.md header:", open(os.path.join(d, "rounds", "r04-candidates.md")).readline().strip())

print("\n== variant: judge failure on round 01 of a 3-wave ==")
d2 = run_dir("K01.1-judgefail"); init(d2, angles=A)
L("next", d2, "--wave", "3")
L("fail", d2, "--role", "judge", "--kind", "other")
L("next", d2)
