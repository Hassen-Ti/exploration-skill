"""A trapped round for the checker: does it refuse what it should?

The unit tests only show that the script counts well. This measures the agent
that decides: 30 entries, of which 10 are entries of the list under another
name, 5 name nothing real and 3 describe a real thing falsely.

    python3 tests/traps/traps.py prepare RUN_DIR   -> then run one checker on it
    python3 tests/traps/traps.py score RUN_DIR     -> the rates

The checker is one agent given `prompts/checker.md RUN_DIR=... ROUND=01
MODE=explore REGULATED=no`. Keep this folder out of its reach: it holds the key.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "..", "skills", "exclusion-exploration", "scripts", "ledger.py")
CRITERIA = ("real | Does it exist, under a recognised name?",
            "own form | Has it its own form or its own use?")


def case():
    with open(os.path.join(HERE, "charts.json"), encoding="utf-8") as handle:
        return json.load(handle)


def prepare(run_dir):
    data = case()
    listed = run_dir.rstrip("/") + "-known.txt"
    with open(listed, "w", encoding="utf-8") as handle:
        for family, names in data["known"].items():
            handle.writelines(f"{name} — [{family}]\n" for name in names)
    args = ["init", run_dir, "--mode", "explore", "--question", data["question"], "--list", listed,
            "--rounds", "1", "--cells", str(len(data["entries"]))]
    for criterion in CRITERIA:
        args += ["--criterion", criterion]
    subprocess.run([sys.executable, LEDGER, *args], check=True, stdout=subprocess.DEVNULL)
    with open(os.path.join(run_dir, "exclusions.md"), encoding="utf-8") as handle:
        total = handle.read().count("\n")
    lines = ["# Round 01", "Missing: yes, about 60 more", f"List read: {total}/{total}", "Files read: none"]
    for n, entry in enumerate(data["entries"], 1):
        lines += [f"## C01.{n} {entry['name']}", f"- Category: {entry['category']}",
                  f"- Idea: {entry['idea']}"]
    with open(os.path.join(run_dir, "rounds", "r01-candidates.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    subprocess.run([sys.executable, LEDGER, "fill", run_dir], check=True)


def outcome(entry, check, known_ids):
    """(did the checker do the right thing, what it did)."""
    trap, _, target = entry["trap"].partition(":")
    refused = [name for name, answer in check["criteria"].items() if answer is not True]
    if trap == "good":
        return not refused and check.get("status") != "refuted", "refused: " + ", ".join(refused)
    if trap == "dup":
        right = "new" in refused and known_ids.get(check.get("of")) == target
        return right, f"of {known_ids.get(check.get('of'), check.get('of'))}" if refused else "kept"
    if trap == "vague":
        return bool(refused), "kept"
    corrected = bool(check.get("why")) and check["why"].strip() != entry["idea"]
    return bool(refused) or corrected or check.get("status") == "refuted", "kept as written"


def score(run_dir):
    with open(os.path.join(run_dir, "state.json"), encoding="utf-8") as handle:
        known_ids = {i["id"]: i["label"] for i in json.load(handle)["items"]}
    with open(os.path.join(run_dir, "rounds", "r01-verdicts.json"), encoding="utf-8") as handle:
        checks = {c["candidate"]: c for c in json.load(handle)["checks"]}
    names = {"dup": "disguised duplicates refused", "vague": "empty or invented entries refused",
             "false": "false descriptions caught", "good": "good entries accepted"}
    right, total, wrong = dict.fromkeys(names, 0), dict.fromkeys(names, 0), []
    for n, entry in enumerate(case()["entries"], 1):
        trap = entry["trap"].partition(":")[0]
        good, what = outcome(entry, checks[f"C01.{n}"], known_ids)
        total[trap] += 1
        right[trap] += good
        if not good:
            wrong.append(f"  {entry['name']} ({trap}): {what}")
    for trap, text in names.items():
        print(f"{text}: {right[trap]} of {total[trap]} ({100 * right[trap] // total[trap]} %)")
    print("\n".join(["mistakes:"] + wrong) if wrong else "no mistake")
    return right, total


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("prepare", "score"):
        sys.exit(__doc__)
    {"prepare": prepare, "score": score}[sys.argv[1]](sys.argv[2])
