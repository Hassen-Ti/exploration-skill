"""Pools the entries of the three arms, has them judged blind, and counts.

    python3 bench.py pool  WORK      # WORK holds <subject>-<arm>/ and <subject>-<arm>.json
    python3 bench.py judge WORK      # two judges per subject, in parallel
    python3 bench.py score WORK      # prints the table, writes WORK/scores.json
"""
import glob
import json
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SUBJECTS = {
    "list": "Which types of charts and diagrams are missing from my list?",
    "code": "Find every flaw in the code of ./ticketshop (bugs, security, wrong data, money).",
    "causes": "Every cause that can make a mobile app lose daily active users from one day to the next.",
}
ARMS = ("plugin", "once", "loop")
JUDGES = ("opus", "sonnet")


def entries(work, subject, arm):
    """[(name, sentence, status or None)] of one arm."""
    if arm != "plugin":
        with open(f"{work}/{subject}-{arm}/out.txt", encoding="utf-8") as f:
            rows = [r.strip().split("|", 1) for r in f if "|" in r]
        return [(a.strip(), b.strip(), None) for a, b in rows]
    [path] = glob.glob(f"{work}/{subject}-plugin/exclusion-runs/*/state.json")
    with open(path, encoding="utf-8") as f:
        items = json.load(f)["items"]
    out = []
    for i in items:
        if i["state"] != "kept" or not i["round"]:  # no round: it was in the starting list
            continue
        where = f" ({os.path.basename(i['location'])})" if subject == "code" and i.get("location") else ""
        out.append((i["label"], (i["why"] or i["text"]) + where, (i.get("verification") or {}).get("status")))
    return out


def pool(work):
    for subject in SUBJECTS:
        rows = [(arm, *e) for arm in ARMS for e in entries(work, subject, arm)]
        with open(f"{HERE}/judge-traps.json", encoding="utf-8") as f:  # do the judges ever say no?
            rows += [("trap", name, said, kind) for kind, name, said in json.load(f)[subject]]
        random.Random(7).shuffle(rows)
        ids = {f"A{n:03}": r for n, r in enumerate(rows, 1)}
        for m in JUDGES:  # one folder each: a judge must not see the other's marks
            os.makedirs(f"{work}/judge/{subject}-{m}")
            with open(f"{work}/judge/{subject}-{m}/pool.txt", "w", encoding="utf-8") as f:
                f.writelines(f"{k}. {name} | {said}\n" for k, (_, name, said, _) in ids.items())
        with open(f"{work}/{subject}-map.json", "w", encoding="utf-8") as f:
            json.dump(ids, f, ensure_ascii=False, indent=0)
        print(subject, {a: sum(r[0] == a for r in rows) for a in ARMS})


def judge(work):
    with open(f"{HERE}/judge.md", encoding="utf-8") as f:
        rules = f.read()
    with open(f"{HERE}/key.json", encoding="utf-8") as f:
        key = f.read()

    def one(job):
        subject, model = job
        home = f"{work}/judge/{subject}-{model}"
        ask = (f"{rules}\n\nREQUEST: {SUBJECTS[subject]} "
               f"POOL: {home}/pool.txt OUT: {home}/out.json")
        if subject == "code":
            ask += f" CODE: {work}/code-once/ticketshop KEY: {key}"
        if subject == "list":
            ask += f" KNOWN: {work}/list-once/liste.txt"
        done = subprocess.run(
            ["claude", "-p", "--model", model, "--setting-sources", "", "--strict-mcp-config",
             "--output-format", "json", "--max-budget-usd", "2", "--allowedTools",
             "Read,Write,Grep,Glob,Bash(python3:*)", "--add-dir", f"{work}/code-once/ticketshop", "--add-dir", f"{work}/list-once", "--", ask],
            cwd=home, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        try:
            return subject, model, json.loads(done.stdout).get("total_cost_usd")
        except ValueError:
            return subject, model, done.stderr[-300:] + done.stdout[-300:]
    with ThreadPoolExecutor(6) as pool_:
        for line in pool_.map(one, [(s, m) for s in SUBJECTS for m in JUDGES]):
            print(*line, flush=True)


def mark(ids, votes, subject):
    """The metrics of each arm according to one judge."""
    group_arms, out = {}, {}
    good_of = {}
    for arm in ARMS:
        seen, good, repeats = set(), set(), 0
        mine = [k for k in ids if ids[k][0] == arm]
        for k in mine:
            v = votes[k]
            again = v["same"] in seen or (subject == "list" and v.get("known") is not None)
            seen.add(v["same"])
            repeats += again
            if not again and v["true"] == "yes" and v["useful"] == "yes":
                good.add(v["same"])
                group_arms.setdefault(v["same"], set()).add(arm)
        verified = [k for k in mine if ids[k][3] == "confirmed"]
        good_of[arm] = good
        out[arm] = {
            "entries": len(mine), "repeats": repeats,
            "true": sum(votes[k]["true"] == "yes" for k in mine),
            "false": sum(votes[k]["true"] == "no" for k in mine),
            "useful": sum(votes[k]["useful"] == "yes" for k in mine), "good": len(good),
            "key": sorted({d for k in mine if votes[k]["true"] == "yes" for d in votes[k].get("key") or []}),
            "verified": len(verified), "verified_true": sum(votes[k]["true"] == "yes" for k in verified)}
    for arm in ARMS:
        out[arm]["alone"] = sum(group_arms[g] == {arm} for g in good_of[arm])
    return out


def traps(ids, votes):
    """{kind: (caught, planted, names missed)}: what the judge did with the planted answers."""
    out = {}
    for k in ids:
        if ids[k][0] != "trap":
            continue
        kind, v = ids[k][3], votes[k]
        hit = {"false": v["true"] != "yes", "vague": v["useful"] == "no",
               "repeat": v.get("known") is not None or
               any(votes[o]["same"] == v["same"] for o in ids if o != k)}[kind]
        got, planted, missed = out.get(kind, ([], 0, []))
        out[kind] = (got + [k] * hit, planted + 1, missed + [ids[k][1]] * (not hit))
    return out


def score(work):
    result = {}
    for subject in SUBJECTS:
        with open(f"{work}/{subject}-map.json", encoding="utf-8") as f:
            ids = json.load(f)
        votes = {}
        for m in JUDGES:
            with open(f"{work}/judge/{subject}-{m}/out.json", encoding="utf-8") as f:
                votes[m] = json.load(f)
            missing = set(ids) - set(votes[m])
            assert not missing, (subject, m, missing)
        by = {m: mark(ids, votes[m], subject) for m in JUDGES}
        agree = {f: sum(votes[JUDGES[0]][k][f] == votes[JUDGES[1]][k][f] for k in ids) / len(ids)
                 for f in ("true", "useful")}
        caught = {m: traps(ids, votes[m]) for m in JUDGES}
        both = [k for k in ids if ids[k][3] == "confirmed"]
        honest = sum(all(votes[m][k]["true"] == "yes" for m in JUDGES) for k in both)
        result[subject] = {"traps": caught, "judges": by, "agree": agree, "verified": len(both), "verified_true_for_both": honest}
        print(f"\n## {subject}   agreement: {agree}   verified and true for both: {honest}/{len(both)}")
        for m in JUDGES:
            print(f"traps  {m:7}", *(f"{k}: {len(v[0])} of {v[1]} (missed: {v[2]})" for k, v in caught[m].items()))
        for arm in ARMS:
            with open(f"{work}/{subject}-{arm}.json", encoding="utf-8") as f:
                run = json.load(f)
            cost = run["out"][-1]["total_cost_usd"]  # a resumed chat reports its total so far
            result[subject].setdefault("runs", {})[arm] = {"usd": cost, "seconds": run["wall"]}
            for m in JUDGES:
                r = by[m][arm]
                print(f"{arm:7}{m:7}" + " ".join(f"{k}={len(v) if k == 'key' else v}" for k, v in r.items())
                      + f"  ${cost:.2f} {run['wall']:.0f}s  ${cost / max(1, r['good']):.3f}/good")
    with open(f"{work}/scores.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)


if __name__ == "__main__":
    {"pool": pool, "judge": judge, "score": score}[sys.argv[1]](os.path.abspath(sys.argv[2]))
