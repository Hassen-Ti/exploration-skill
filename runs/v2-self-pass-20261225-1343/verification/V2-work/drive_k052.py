"""K05.2 reproduction on a scratch run (EXPLAIN quick, no network, local copy of ledger.py)."""
import json, os, shutil, subprocess, sys
W = sys.argv[1]; R = os.path.join(W, "k052"); L = [sys.executable, "-I", os.path.join(W, "ledger.py")]
def run(*a, show=True):
    p = subprocess.run(L + list(a), capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    return json.loads(p.stdout) if p.stdout.strip().startswith("{") else out
def st(): return json.load(open(os.path.join(R, "state.json")))
shutil.rmtree(R, ignore_errors=True)
run("init", R, "--mode", "explain", "--question", "why", "--angle", "A | a", "--angle", "B | b",
    "--angle", "C | c", "--profile", "quick", "--presence", "headless", "--effect", "x")
os.makedirs(os.path.join(R, "rounds"), exist_ok=True)
def rnd(n_keep, kind="items"):
    due = run("next", R)
    r = due["round"]
    cands = [f"C{r}.{k+1}" for k in range(n_keep)]
    with open(os.path.join(R, "rounds", f"r{r}-candidates.md"), "w") as h:
        h.write(f"# Round {r}\n\nRead: 10/10\n\n" + ("".join(f"## {c} cand\n\ntext\n\n" for c in cands) or "ZERO ITEMS\n"))
    v = {"round": r, "kind": kind, "verdicts": [
        {"candidate": c, "verdict": "KEEP", "label": f"cause {c}", "priority": 2, "cost": 2,
         "actionable": False, "item": "Mechanism: m. Prediction: p."} for c in cands]}
    if kind == "items": v["angle"] = due["angle"]
    json.dump(v, open(os.path.join(R, "rounds", f"r{r}-verdicts.json"), "w"))
    res = run("record", R)
    print(f"record r{r} {due['action']} {due.get('angle','')}: kept {res.get('kept')} outcome {res.get('outcome')}")
    return res
for k in (4, 4, 4, 0, 0, 0): rnd(k)
rnd(0, kind="angles")
s = st()
print("investigations stop:", [(i["id"], i["stop"]) for i in s["investigations"]],
      "total_rounds", s["counters"]["total_rounds"], "kept", sum(1 for i in s["items"] if i["state"] == "kept"))
nxt = run("next", R)
print("next (first verify):", nxt["action"], "items", len(nxt["items"]), "remaining", nxt["remaining"],
      "max_verifications", st()["budget"]["max_verifications"], "reserve expected", st()["budget"]["max_verifications"] // 3)
# Record the whole first queue as the verifiers would: first item confirmed and not actionable.
os.makedirs(os.path.join(R, "verification"), exist_ok=True)
for b, batch in enumerate(nxt["batches"]):
    res = [{"item": i, "status": "confirmed" if i == nxt["items"][0] else "consistent",
            "evidence": "x:1 \"q\"", "actionable": False, "weight": 0.5} for i in batch]
    p = os.path.join(R, "verification", f"B{b}.json"); json.dump({"batch": f"B{b}", "results": res}, open(p, "w"))
    out = run("verified", R, p)
    print(f"verified B{b}: remaining {out['remaining']} next {out['next']['action']} next_items {out['next'].get('items')}")
d = run("next", R); print("next:", d)
if d.get("action") == "deepen":
    print("deepen:", run("deepen", R))
    # Sub-investigation round that keeps one item, then a dry round to let it stop.
    for k in (1, 0, 0, 0):
        nx = run("next", R)
        if nx.get("action") not in ("round",): break
        rnd(k)
    nx = run("next", R); print("next after sub-rounds:", nx)
s = st()
print("verifications_used", s["counters"]["verifications_used"], "of", s["budget"]["max_verifications"])
for i in s["items"]:
    if i["state"] == "kept" and i["inv"] != "I0":
        print("sub item", i["id"], i["inv"], "verification", i["verification"])
