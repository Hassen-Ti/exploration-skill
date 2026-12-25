"""Small driver for scratch runs of the copied ledger (no network)."""
import json, os, subprocess, sys
WORK = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(WORK, "ledger.py")

def L(*args):
    cmd = [sys.executable, "-I", LEDGER, *args]
    p = subprocess.run(cmd, capture_output=True, text=True)
    shown = " ".join(a if " " not in a else repr(a) for a in args)
    print(f"$ ledger.py {shown}\n  rc={p.returncode}")
    out = (p.stdout.strip() + ("\n  stderr: " + p.stderr.strip() if p.stderr.strip() else ""))
    print("  " + out.replace("\n", "\n  ")[:1500])
    return p

def run_dir(name):
    d = os.path.join(WORK, "runs", name)
    if os.path.exists(d):
        import shutil; shutil.rmtree(d)
    return d

def init(d, angles=("A1n | s1", "A2n | s2", "A3n | s3"), extra=()):
    a = []
    for s in angles: a += ["--angle", s]
    return L("init", d, "--mode", "explore", "--question", "q", "--profile", "quick", *a, *extra)

def write_round(d, rnd, angle_label, read_line, body="ZERO ITEMS", verdicts=None, kind="items", angle=None):
    with open(os.path.join(d, "rounds", f"r{rnd}-candidates.md"), "w") as f:
        f.write(f"# Round {rnd} — {angle_label} — candidates\n{read_line}\n{body}\n")
    if verdicts is not None:
        batch = {"round": rnd, "kind": kind, "verdicts": verdicts}
        if angle: batch["angle"] = angle
        with open(os.path.join(d, "rounds", f"r{rnd}-verdicts.json"), "w") as f:
            json.dump(batch, f)

def state(d):
    with open(os.path.join(d, "state.json")) as f:
        return json.load(f)
