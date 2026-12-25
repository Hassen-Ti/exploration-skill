#!/usr/bin/env python3
"""Deterministic ledger for an exclusion-exploration run.

The model does the thinking (generate, judge, verify, write). This script
keeps what a model tracks badly across a long run: counters, angle statuses,
the exclusion list, the scheduler, the stop rule, output validation and the
pre-delivery reconciliation. Same state in, same next step out, and every
step is on disk, so a crash, a compaction or a new session can resume.

Standard library only, Python 3.8+. State lives in ``<run_dir>/state.json``;
every write is atomic (temp file + rename). A refused command exits with
status 2 and changes nothing.

Typical loop (see SKILL.md):
  ledger.py init RUN_DIR --mode explore --question "..." --angle "name | scope" ...
  ledger.py next RUN_DIR          -> {"action": "round", "round": "01", ...}
  (generator writes rounds/r01-candidates.md, judge writes rounds/r01-verdicts.json)
  ledger.py record RUN_DIR        -> validates and applies round 01 (a round
                                     that did not read everything never closes)
  ...                             -> "angle-gap", "blind", "verify", "deepen", "report"
  ledger.py verified RUN_DIR verification/V1.json
  ledger.py status RUN_DIR        -> also writes status.json for the writer
  ledger.py finalize RUN_DIR      -> appends the annex, re-checks evidence, reconciles
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION = 2
STATE_FILE = "state.json"

# Budget profiles. max_total_rounds counts every generator call (item, angle-gap
# and blind rounds, failed ones included), recursion included. Divergence stops
# at 80 % of it so that verification and the report always have room.
PROFILES: Dict[str, Dict[str, Any]] = {
    "quick": {"max_total_rounds": 12, "max_verifications": 10, "blind_draw": False},
    "standard": {"max_total_rounds": 30, "max_verifications": 20, "blind_draw": True},
    "deep": {"max_total_rounds": 60, "max_verifications": 40, "blind_draw": True},
}
MAX_ITEMS_PER_ROUND = 10
MAX_DEPTH = 2
NOISY_ROUNDS_TO_CLOSE = 2
LABEL_MAX_WORDS = 12
DEEPEN_TOP = 3
MIN_SUB_ROUNDS = 2
MAX_FAILED_IN_A_ROW = 2
MAX_UNREAD_PER_ANGLE = 2   # unread rounds in a row before an angle is "blocked"
MAX_UNREAD_IN_A_ROW = 3    # unread rounds in a row, any angle, before phase 1 stops
BLOCKED_STOP = "incomplete (sources blocked)"
BODY_MAX_WORDS = 500
QUOTE_WINDOW = 3  # lines around the cited line where the quote may sit

KEEP_CODES = {"KEEP", "SPLIT"}
DUP_CODES = {"DUP", "ALREADY-REJECTED"}
QUALITY_CODES = {"NOMECH", "NOTEST", "OFFTOPIC", "OPPOSITE", "BADLOC"}
ALL_CODES = KEEP_CODES | DUP_CODES | QUALITY_CODES

VERIFIED = {"confirmed", "absent-confirmed", "assessed"}
STATUSES = VERIFIED | {"consistent", "refuted", "untestable", "needs-ok",
                       "not-verified-tool"}
NEEDS_EVIDENCE = VERIFIED | {"refuted"}

SECTIONS = (
    "QUESTION", "ASSUMED GOAL AND LIMITS", "VERDICT", "KEY FINDINGS",
    "RULED OUT", "TO SETTLE", "COVERAGE", "ACTION", "IDEA (FINAL VERSION)",
    "WHAT WAS ADDED", "DECISIONS FOR YOU", "REJECTED", "REMAINING BLIND SPOTS",
    "ANNEX",
)
VERIFIED_ONLY_SECTIONS = {"VERDICT", "KEY FINDINGS", "WHAT WAS ADDED"}
ID_RE = re.compile(r"\b((?:K\d+\.\d+)|(?:U\d+)|(?:X\d+))\b")
CANDIDATE_RE = re.compile(r"^##\s+(C\d+\.\d+)\b", re.MULTILINE)
EVIDENCE_RE = re.compile(r"([^\s\"]+):(\d+)\s*\"([^\"]+)\"")
# The generator's access report. A round that did not read everything it was
# given can never close an angle: an empty answer from a blocked source is not
# proof that the angle is exhausted.
READ_RE = re.compile(r"^\s*Read:\s*(\d+)\s*/\s*(\d+)", re.MULTILINE | re.IGNORECASE)
BLOCKED_RE = re.compile(r"^\s*Blocked:\s*(.+?)\s*$", re.MULTILINE | re.IGNORECASE)
NOT_READ_WORDS = re.compile(
    r"incomplet|partial|partiel|blocked|bloqu|unread|not read|non lu|illisible|"
    r"inaccessible|unreachable|could not be read|pas pu être lu", re.IGNORECASE)
SNAPSHOT_SKIP = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv",
                 "venv", ".mypy_cache", ".pytest_cache", ".tox", "exclusion-runs"}


class LedgerError(Exception):
    """A command was refused; the state was not changed."""


# ---------------------------------------------------------------------------
# State I/O
# ---------------------------------------------------------------------------


def _path(run_dir: str, *parts: str) -> str:
    return os.path.join(run_dir, *parts)


def load(run_dir: str) -> Dict[str, Any]:
    path = _path(run_dir, STATE_FILE)
    if not os.path.exists(path):
        raise LedgerError(f"no run at {run_dir} (missing {STATE_FILE})")
    with open(path, encoding="utf-8") as handle:
        state = json.load(handle)
    if state.get("schema") != SCHEMA_VERSION:
        raise LedgerError(f"state schema {state.get('schema')} is not "
                          f"{SCHEMA_VERSION}: use the ledger of that version")
    return state


def _atomic_write(path: str, text: str) -> None:
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".part")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(tmp, path)


def save(run_dir: str, state: Dict[str, Any]) -> None:
    _atomic_write(_path(run_dir, STATE_FILE),
                  json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    _atomic_write(_path(run_dir, "exclusions.md"), render_exclusions(state))
    _atomic_write(_path(run_dir, "items.md"), render_items(state))


def _append_log(run_dir: str, text: str) -> None:
    with open(_path(run_dir, "log.md"), "a", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n\n")


def emit(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _copy(state: Dict[str, Any]) -> Dict[str, Any]:
    return json.loads(json.dumps(state))


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def words(text: str) -> int:
    return len(text.split())


def _skill_version() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    for up in (("..", "..", ".."), ("..", "..")):
        manifest = os.path.join(here, *up, ".claude-plugin", "plugin.json")
        if os.path.exists(manifest):
            with open(manifest, encoding="utf-8") as handle:
                return str(json.load(handle).get("version", "unknown"))
    return "unknown"


def _inv(state: Dict[str, Any], inv_id: Optional[str] = None) -> Dict[str, Any]:
    if inv_id is None:
        return state["investigations"][state["cursor"]]
    for inv in state["investigations"]:
        if inv["id"] == inv_id:
            return inv
    raise LedgerError(f"unknown investigation {inv_id}")


def _angle(inv: Dict[str, Any], angle_id: str) -> Dict[str, Any]:
    for angle in inv["angles"]:
        if angle["id"] == angle_id:
            return angle
    raise LedgerError(f"unknown angle {angle_id} in {inv['id']}")


def _item(state: Dict[str, Any], item_id: str) -> Dict[str, Any]:
    for item in state["items"]:
        if item["id"] == item_id:
            return item
    raise LedgerError(f"unknown item {item_id}")


def _kept(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [i for i in state["items"] if i["state"] == "kept"]


def _rejected(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [i for i in state["items"] if i["state"] == "rejected"]


def _status(item: Dict[str, Any]) -> str:
    return (item.get("verification") or {}).get("status", "not verified")


def _parse_angle(spec: str) -> Tuple[str, str]:
    name, _, scope = spec.partition("|")
    name, scope = name.strip(), scope.strip()
    if not name:
        raise LedgerError(f"empty angle name in {spec!r}")
    return name, scope


def _new_angle(index: int, name: str, scope: str, origin: str) -> Dict[str, Any]:
    return {
        "id": f"A{index}",
        "name": name,
        "scope": scope,
        "origin": origin,
        "status": "open",
        "rounds": 0,
        "kept": 0,
        "last_yield": None,
        "overflow": False,
        "noisy_streak": 0,
        "unread_streak": 0,
        "parts_seen": [],
    }


def _add_angle(inv: Dict[str, Any], name: str, scope: str,
               origin: str) -> Optional[str]:
    names = {a["name"].strip().lower() for a in inv["angles"]}
    if name.strip().lower() in names:
        return None
    angle = _new_angle(len(inv["angles"]) + 1, name, scope, origin)
    inv["angles"].append(angle)
    return angle["id"]


def _close(inv: Dict[str, Any], angle: Dict[str, Any], status: str) -> None:
    if angle["status"] == "open":
        angle["status"] = status
        inv["closures"] += 1


def _reopen(angle: Dict[str, Any]) -> None:
    angle["status"] = "open"
    angle["noisy_streak"] = 0
    angle["unread_streak"] = 0


def _split_blocked(text: str) -> Tuple[str, str]:
    for sep in (" — ", " – ", " | ", " - "):
        if sep in text:
            source, _, detail = text.partition(sep)
            return source.strip(), detail.strip()
    return text.strip(), ""


def read_access(cand_text: str) -> Tuple[str, List[Tuple[str, str]]]:
    """('full' | 'partial' | 'none' | 'missing', blocked sources) from the
    generator's `Read: N/M` and `Blocked: <source> — <what happened>` lines."""
    blocked = [_split_blocked(b) for b in BLOCKED_RE.findall(cand_text)]
    match = READ_RE.search(cand_text)
    if not match:
        return "missing", blocked
    done, total = int(match.group(1)), int(match.group(2))
    if done == 0 or total == 0:
        return "none", blocked
    if done < total or blocked:
        return "partial", blocked
    return "full", blocked


def _note_source(state: Dict[str, Any], source: str, detail: str, origin: str,
                 where: str) -> None:
    sources = state.setdefault("sources", [])
    for entry in sources:
        if entry["source"] == source:
            if where not in entry["where"]:
                entry["where"].append(where)
            if detail and not entry["detail"]:
                entry["detail"] = detail
            return
    sources.append({"source": source, "detail": detail, "origin": origin,
                    "where": [where]})


def _diverge_limit(max_total_rounds: int) -> int:
    return max(1, (max_total_rounds * 8) // 10)


def _round_id(state: Dict[str, Any], offset: int = 0) -> str:
    return f"{state['counters']['total_rounds'] + 1 + offset:02d}"


def _set_stop(inv: Dict[str, Any], reason: str) -> None:
    if inv["stop"] is None:
        inv["stop"] = reason


# ---------------------------------------------------------------------------
# Scheduler and stop rule (phase 1)
# ---------------------------------------------------------------------------


def _part_for(inv: Dict[str, Any], angle: Dict[str, Any]) -> Optional[str]:
    parts = inv.get("parts") or []
    if not parts:
        return None
    for part in parts:
        if part not in angle["parts_seen"]:
            return part
    return parts[angle["rounds"] % len(parts)]


def schedule(state: Dict[str, Any], offset: int = 0) -> Dict[str, Any]:
    """Next phase-1 action for the current investigation.

    Order: untried angles in declaration order; then open angles whose last
    round hit the item cap; then highest last yield, fewest rounds,
    declaration order. When every angle is closed, a judged angle-gap round
    and (standard and deep profiles) a blind draw must both come back empty
    before the stop is called saturation.
    """
    inv = _inv(state)
    if inv["stop"] is not None:
        return {"action": "phase-1-done", "stop": inv["stop"]}
    if state["counters"]["failed_in_a_row"] >= MAX_FAILED_IN_A_ROW:
        _set_stop(inv, "failed (PHASE 1)")
        return {"action": "phase-1-done", "stop": inv["stop"]}
    if state["counters"].get("unread_in_a_row", 0) >= MAX_UNREAD_IN_A_ROW:
        _set_stop(inv, BLOCKED_STOP)
        return {"action": "phase-1-done", "stop": inv["stop"]}
    if state["counters"]["total_rounds"] + offset >= inv["round_limit"]:
        _set_stop(inv, "budget")
        return {"action": "phase-1-done", "stop": inv["stop"]}

    base = {"round": _round_id(state, offset), "investigation": inv["id"],
            "depth": inv["depth"]}
    open_angles = [a for a in inv["angles"] if a["status"] == "open"]
    if open_angles:
        untried = [a for a in open_angles if a["rounds"] == 0]
        if untried:
            pick = untried[0]
        else:
            order = {a["id"]: n for n, a in enumerate(inv["angles"])}
            pick = sorted(open_angles, key=lambda a: (
                not a["overflow"], -(a["last_yield"] or 0), a["rounds"],
                order[a["id"]]))[0]
        action = dict(base, action="round", angle=pick["id"],
                      angle_name=pick["name"], scope=pick["scope"])
        part = _part_for(inv, pick)
        if part:
            action["part"] = part
        return action
    if inv["gap_checked_at"] != inv["closures"]:
        return dict(base, action="angle-gap")
    if state["budget"]["blind_draw"] and inv["blind_checked_at"] != inv["closures"]:
        return dict(base, action="blind")
    # Every angle is settled. It is saturation only if every one was read.
    if inv.get("blind_blocked") or any(a["status"] == "blocked" for a in inv["angles"]):
        _set_stop(inv, BLOCKED_STOP)
    else:
        _set_stop(inv, "saturation")
    return {"action": "phase-1-done", "stop": inv["stop"]}


def _classify(kept: int, verdicts: List[Dict[str, Any]]) -> str:
    if kept > 0:
        return "productive"
    if all(v["verdict"] in DUP_CODES for v in verdicts):
        return "dry"  # nothing proposed, or only things already known
    return "noisy"  # only badly formed items: not proof of exhaustion


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> Dict[str, Any]:
    run_dir = os.path.abspath(args.run_dir)
    if os.path.exists(_path(run_dir, STATE_FILE)):
        raise LedgerError(f"{run_dir} already holds a run: resume it with "
                          "`next`, or choose a new run directory")
    angles = [_parse_angle(spec) for spec in args.angle]
    if not 3 <= len(angles) <= 10:
        raise LedgerError("give 3 to 10 starting angles (--angle 'name | scope')")
    if len({n.lower() for n, _ in angles}) != len(angles):
        raise LedgerError("angle names must be distinct")
    for sub in ("object", "rounds", "verification", "evidence"):
        os.makedirs(_path(run_dir, sub), exist_ok=True)

    snapshot = []
    for source in args.object:
        if not os.path.exists(source):
            raise LedgerError(f"object not found: {source}")
        target = _path(run_dir, "object", os.path.basename(os.path.normpath(source)))
        if os.path.isdir(source):
            shutil.copytree(source, target, dirs_exist_ok=True,
                            ignore=_snapshot_ignore(run_dir))
        else:
            shutil.copy2(source, target)
        snapshot.extend(_hashes(target, run_dir))

    budget = dict(PROFILES[args.profile])
    if args.max_total_rounds:
        budget["max_total_rounds"] = args.max_total_rounds
    if args.max_verifications:
        budget["max_verifications"] = args.max_verifications
    if args.no_blind:
        budget["blind_draw"] = False
    budget.update(profile=args.profile, max_items_per_round=MAX_ITEMS_PER_ROUND,
                  max_depth=MAX_DEPTH)

    root = _new_investigation("I0", args.question, 0, None,
                              angles, budget["max_total_rounds"], args.part)
    state: Dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "skill_version": _skill_version(),
        "created": datetime.now().isoformat(timespec="minutes"),
        "run_dir": run_dir,
        "mode": args.mode,
        "regulated": bool(args.regulated),
        "budget": budget,
        "counters": {"total_rounds": 0, "verifications_used": 0,
                     "failed_in_a_row": 0, "unread_in_a_row": 0},
        "phase": 1,
        "cursor": 0,
        "investigations": [root],
        "items": [],
        "rounds": [],
        "failures": [],
        "resumes": [],
        "snapshot": snapshot,
        "injections": [],
        "sources": [],
    }
    for spec in args.blocked_source:
        source, detail = _split_blocked(spec)
        _note_source(state, source, detail, "framing", "framing")
    for n, label in enumerate(args.known, start=1):
        state["items"].append(_user_item(f"U{n}", label, "kept"))
    for n, label in enumerate(args.ruled_out, start=1):
        state["items"].append(_user_item(f"X{n}", label, "rejected"))

    framing = _render_framing(state, args)
    _atomic_write(_path(run_dir, "framing.md"), framing)
    _atomic_write(_path(run_dir, "log.md"),
                  f"# Log — {args.question}\n\n{framing}\n## Rounds\n\n")
    save(run_dir, state)
    return {"run_dir": run_dir, "budget": budget,
            "angles": [f"{a['id']} {a['name']}" for a in root["angles"]],
            "snapshot_files": len(snapshot), "next": schedule(_copy(state))}


def _new_investigation(inv_id, question, depth, parent_item, angles,
                       max_rounds_or_limit, parts=None, limit=None):
    return {
        "id": inv_id,
        "question": question,
        "depth": depth,
        "parent_item": parent_item,
        "angles": [_new_angle(n + 1, name, scope, "framing")
                   for n, (name, scope) in enumerate(angles)],
        "parts": list(parts or []),
        "closures": 0,
        "gap_checked_at": -1,
        "blind_checked_at": -1,
        "coverage_estimate": None,
        "stop": None,
        "round_limit": limit if limit is not None
        else _diverge_limit(max_rounds_or_limit),
    }


def _snapshot_ignore(run_dir: str):
    """Leave out version control, caches, dependencies and the run itself
    (a run folder inside the object would copy itself)."""
    def ignore(folder: str, names: List[str]) -> List[str]:
        return [n for n in names if n in SNAPSHOT_SKIP
                or os.path.abspath(os.path.join(folder, n)) == run_dir]
    return ignore


def _hashes(target: str, run_dir: str) -> List[Dict[str, str]]:
    files = []
    if os.path.isdir(target):
        for root, _, names in os.walk(target):
            files.extend(os.path.join(root, n) for n in sorted(names))
    else:
        files.append(target)
    out = []
    for path in files:
        with open(path, "rb") as handle:
            digest = hashlib.sha256(handle.read()).hexdigest()[:16]
        out.append({"file": os.path.relpath(path, run_dir), "sha256": digest})
    return out


def _user_item(item_id: str, label: str, item_state: str) -> Dict[str, Any]:
    return {
        "id": item_id, "inv": "I0", "label": label, "location": "",
        "angle": None, "state": item_state,
        "code": "USER" if item_state == "rejected" else None,
        "origin": "user", "round": None, "priority": 2, "cost": 2,
        "actionable": None, "text": label, "details": [],
        "verification": None, "needs_reverify": False,
    }


def _render_framing(state: Dict[str, Any], args: argparse.Namespace) -> str:
    inv = state["investigations"][0]
    lines = [
        "## Framing", "",
        f"- Question: {args.question}",
        f"- Mode: {args.mode.upper()}"
        + (f" (decisive signal: {args.mode_signal})" if args.mode_signal else ""),
        f"- Profile: {args.profile} — budget {state['budget']}",
        f"- Presence: {args.presence}",
        f"- Regulated topic: {'yes' if args.regulated else 'no'}",
        f"- Skill version: {state['skill_version']}",
    ]
    if args.effect:
        lines.append(f"- Observed effect (EXPLAIN): {args.effect}")
    if args.goal:
        lines.append(f"- Goal / success criterion / limits: {args.goal}")
    for criterion in args.criterion:
        lines.append(f"- Goal criterion: {criterion}")
    for source in args.evidence:
        lines.append(f"- Evidence: {source}")
    for entry in state["sources"]:
        lines.append(f"- Source NOT read: {entry['source']}"
                     + (f" — {entry['detail']}" if entry["detail"] else ""))
    if state["snapshot"]:
        lines.append("- Object snapshot (locators refer to these copies): "
                     + ", ".join(s["file"] for s in state["snapshot"][:20])
                     + (" …" if len(state["snapshot"]) > 20 else ""))
    if inv["parts"]:
        lines.append("- Parts: " + "; ".join(inv["parts"]))
    for item in state["items"]:
        lines.append(f"- User-supplied {item['state']}: {item['id']} {item['label']}")
    lines += ["", "### Angles", ""]
    for angle in inv["angles"]:
        lines.append(f"- {angle['id']} {angle['name']}: {angle['scope']}")
    return "\n".join(lines) + "\n"


def cmd_next(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    action = _next(state, wave=args.wave)
    save(args.run_dir, state)
    return action


def _next(state: Dict[str, Any], wave: int = 1) -> Dict[str, Any]:
    if state["phase"] == 1:
        action = schedule(state)
        if action["action"] == "round" and wave > 1:
            return _wave(state, action, wave)
        if action["action"] != "phase-1-done":
            return action
        pending = [n for n, inv in enumerate(state["investigations"])
                   if inv["stop"] is None]
        if pending:
            state["cursor"] = pending[0]
            return _next(state, wave)
        state["cursor"] = 0
        state["phase"] = 2
    if state["phase"] == 2:
        queue = verify_queue(state)
        if queue:
            return {"action": "verify", "items": queue,
                    "batches": [queue[i:i + 5] for i in range(0, len(queue), 5)],
                    "remaining": _verifications_left(state)}
        if state["mode"] == "explain":
            candidates = _deepen_candidates(state)
            if candidates and _rounds_left(state) >= MIN_SUB_ROUNDS * len(candidates):
                return {"action": "deepen", "items": candidates}
        state["phase"] = 3
    if state["phase"] == 3:
        return {"action": "report", "stop": state["investigations"][0]["stop"]}
    return {"action": "done"}


def _wave(state: Dict[str, Any], first: Dict[str, Any], size: int) -> Dict[str, Any]:
    """First pass only: up to `size` untried angles whose generators may run in
    parallel on the same exclusion list. Their batches must then be judged and
    recorded one after the other, in the order given."""
    inv = _inv(state)
    untried = [a for a in inv["angles"] if a["status"] == "open" and a["rounds"] == 0]
    if not untried or first.get("angle") != untried[0]["id"]:
        return first
    room = inv["round_limit"] - state["counters"]["total_rounds"]
    rounds = []
    for offset, angle in enumerate(untried[:max(1, min(size, room))]):
        entry = {"round": _round_id(state, offset), "angle": angle["id"],
                 "angle_name": angle["name"], "scope": angle["scope"]}
        part = _part_for(inv, angle)
        if part:
            entry["part"] = part
        rounds.append(entry)
    return {"action": "wave", "investigation": inv["id"], "depth": inv["depth"],
            "rounds": rounds,
            "rule": "run these generators in parallel, then judge and record "
                    "the rounds one at a time, in this order"}


def _rounds_left(state: Dict[str, Any]) -> int:
    limit = _diverge_limit(state["budget"]["max_total_rounds"])
    return limit - state["counters"]["total_rounds"]


def _verifications_left(state: Dict[str, Any]) -> int:
    return state["budget"]["max_verifications"] - state["counters"]["verifications_used"]


def verify_queue(state: Dict[str, Any]) -> List[str]:
    """Items still to verify: rewritten items first, then highest priority,
    then cheapest. In EXPLAIN with recursion possible, a third of the budget
    is held back for sub-causes. User-ruled-out items are checked too: a
    wrong exclusion must be able to come back."""
    left = _verifications_left(state)
    if left <= 0:
        return []
    depth = {inv["id"]: inv["depth"] for inv in state["investigations"]}
    reserve = 0
    if state["mode"] == "explain" and state["budget"]["max_depth"] > 0:
        deeper_done = all(inv["stop"] is not None for inv in state["investigations"]) \
            and not _deepen_candidates(state)
        if not deeper_done:
            reserve = state["budget"]["max_verifications"] // 3
    pending = [
        i for i in state["items"]
        if (i["state"] == "kept" or i.get("code") == "USER")
        and (i["verification"] is None or i["needs_reverify"])
    ]
    pending.sort(key=lambda i: (not i["needs_reverify"], -int(i.get("priority") or 2),
                                int(i.get("cost") or 2), i["id"]))
    out = []
    budget_depth0 = left - reserve
    for item in pending:
        is_deep = depth.get(item["inv"], 0) > 0
        if not is_deep and budget_depth0 <= 0:
            continue
        if len(out) >= left:
            break
        out.append(item["id"])
        if not is_deep:
            budget_depth0 -= 1
    return out


def _deepen_candidates(state: Dict[str, Any]) -> List[str]:
    opened = {inv["parent_item"] for inv in state["investigations"]}
    depth = {inv["id"]: inv["depth"] for inv in state["investigations"]}
    ranked = []
    for item in _kept(state):
        if (_status(item) == "confirmed" and item.get("actionable") is False
                and item["id"] not in opened
                and depth.get(item["inv"], 0) < state["budget"]["max_depth"]):
            weight = (item.get("verification") or {}).get("weight") or 0
            ranked.append((-float(weight or 0), -int(item.get("priority") or 2),
                           item["id"]))
    return [r[2] for r in sorted(ranked)[:DEEPEN_TOP]]


def cmd_record(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    due = schedule(_copy(state))
    if state["phase"] != 1 or due["action"] not in ("round", "angle-gap", "blind"):
        raise LedgerError(f"no round is due (next: {_next(_copy(state))['action']})")
    rnd = due["round"]
    cand_path = _path(args.run_dir, "rounds", f"r{rnd}-candidates.md")
    verd_path = _path(args.run_dir, "rounds", f"r{rnd}-verdicts.json")
    for path in (cand_path, verd_path):
        if not os.path.exists(path):
            raise LedgerError(f"missing {os.path.relpath(path, args.run_dir)}")
    with open(cand_path, encoding="utf-8") as handle:
        cand_text = handle.read()
    try:
        with open(verd_path, encoding="utf-8") as handle:
            batch = json.load(handle)
    except json.JSONDecodeError as error:
        raise LedgerError(f"verdicts are not valid JSON: {error}") from error
    summary = apply_batch(state, due, cand_text, batch)
    save(args.run_dir, state)
    _append_log(args.run_dir, _render_round_log(state, summary, cand_text, batch))
    return summary


def apply_batch(state: Dict[str, Any], due: Dict[str, Any], cand_text: str,
                batch: Dict[str, Any]) -> Dict[str, Any]:
    """Validate a judged batch against the candidates file, then apply it.
    All or nothing."""
    rnd = due["round"]
    kind = {"round": "items", "angle-gap": "angles", "blind": "blind"}[due["action"]]
    if str(batch.get("round")) != rnd:
        raise LedgerError(f"verdicts say round {batch.get('round')}, round {rnd} is due")
    if batch.get("kind", "items") != kind:
        raise LedgerError(f"round {rnd} expects kind={kind}, got {batch.get('kind')}")
    if kind == "items" and batch.get("angle") != due["angle"]:
        raise LedgerError(f"round {rnd} is scheduled on {due['angle']}, "
                          f"verdicts say {batch.get('angle')}")
    candidates = CANDIDATE_RE.findall(cand_text)
    if any(not c.startswith(f"C{rnd}.") and not c.startswith(f"C{int(rnd)}.")
           for c in candidates):
        raise LedgerError(f"candidate ids must start with C{rnd}.")
    verdicts = batch.get("verdicts") or []
    _validate(state, kind, candidates, verdicts)

    inv = _inv(state)
    access, blocked = read_access(cand_text)
    for source, detail in blocked:
        _note_source(state, source, detail, "generator", f"r{rnd}")
    if kind == "angles":
        return _apply_angles(state, inv, rnd, candidates, verdicts)

    angle = _angle(inv, due["angle"]) if kind == "items" else None
    kept_ids: List[str] = []
    local: Dict[str, str] = {}
    counter = 0
    touched_angles = set()
    for verdict in verdicts:
        if verdict["verdict"] == "KEEP":
            counter += 1
            item = _make_item(state, inv, rnd, counter, verdict,
                              angle["id"] if angle else None)
            local[verdict["candidate"]] = item["id"]
            kept_ids.append(item["id"])
            touched_angles.add(item["angle"])
        elif verdict["verdict"] == "SPLIT":
            for part in verdict["into"]:
                counter += 1
                item = _make_item(state, inv, rnd, counter,
                                  dict(part, candidate=verdict["candidate"]),
                                  angle["id"] if angle else None)
                kept_ids.append(item["id"])
                touched_angles.add(item["angle"])
            local[verdict["candidate"]] = kept_ids[-1]
    merges = 0
    dups = 0
    for verdict in verdicts:
        code = verdict["verdict"]
        if code == "DUP":
            dups += 1
            target = _item(state, local.get(verdict["of"], verdict["of"]))
            if verdict.get("merge") and verdict.get("label"):
                target["label"] = verdict["label"]
                merges += 1
                if target["verification"] is not None:
                    target["needs_reverify"] = True
            if verdict.get("detail"):
                target["details"].append(f"r{rnd}: {verdict['detail']}")
        elif code in QUALITY_CODES or code == "ALREADY-REJECTED":
            if code == "ALREADY-REJECTED":
                dups += 1
            state["items"].append({
                "id": f"R{rnd}.{verdict['candidate'].split('.')[-1]}",
                "inv": inv["id"], "label": verdict.get("label")
                or verdict.get("reason", ""), "location": verdict.get("location", ""),
                "angle": angle["id"] if angle else None, "state": "rejected",
                "code": code, "origin": verdict["candidate"], "round": rnd,
                "reason": verdict.get("reason", ""), "priority": None, "cost": None,
                "actionable": None, "text": "", "details": [],
                "verification": None, "needs_reverify": False,
            })
    for extra in batch.get("details") or []:
        if extra.get("of"):
            try:
                _item(state, extra["of"])["details"].append(
                    f"r{rnd}: {extra.get('detail', '')}")
            except LedgerError:
                pass
    state["injections"].extend(
        {"round": rnd, "note": note} for note in batch.get("injections") or [])
    for proposal in batch.get("new_angles") or []:
        if proposal.get("name"):
            _add_angle(inv, proposal["name"], proposal.get("scope", ""), "judge")

    outcome = _classify(len(kept_ids), verdicts)
    if outcome != "productive" and access != "full":
        outcome = "unread"  # nothing new, but not everything was read either
    if outcome == "unread":
        state["counters"]["unread_in_a_row"] = \
            state["counters"].get("unread_in_a_row", 0) + 1
    else:
        state["counters"]["unread_in_a_row"] = 0
    if kind == "items":
        angle["rounds"] += 1
        angle["overflow"] = len(candidates) >= MAX_ITEMS_PER_ROUND
        angle["last_yield"] = len(kept_ids)
        angle["kept"] += sum(1 for i in kept_ids if _item(state, i)["angle"] == angle["id"])
        if access == "full" and due.get("part") and due["part"] not in angle["parts_seen"]:
            angle["parts_seen"].append(due["part"])  # a part counts as seen only once read
        all_parts_seen = all(p in angle["parts_seen"] for p in inv.get("parts") or [])
        if outcome != "unread":
            angle["unread_streak"] = 0
        if outcome == "productive":
            angle["noisy_streak"] = 0
        elif outcome == "unread":
            angle["unread_streak"] = angle.get("unread_streak", 0) + 1
            if angle["unread_streak"] >= MAX_UNREAD_PER_ANGLE:
                angle["status"] = "blocked"  # not closed: never counts as exhausted
        elif outcome == "dry" and all_parts_seen:
            _close(inv, angle, "closed")
        elif outcome == "noisy":
            angle["noisy_streak"] += 1
            if angle["noisy_streak"] >= NOISY_ROUNDS_TO_CLOSE and all_parts_seen:
                _close(inv, angle, "closed (noisy)")
    elif outcome == "unread":  # blind draw that could not read: measures nothing
        inv["blind_unread"] = inv.get("blind_unread", 0) + 1
        if inv["blind_unread"] >= MAX_UNREAD_PER_ANGLE:
            inv["coverage_estimate"] = ("not measured (the blind draw could not "
                                        "read the sources)")
            inv["blind_checked_at"] = inv["closures"]
            inv["blind_blocked"] = True
    else:  # blind draw
        inv["blind_unread"] = 0
        known = sum(1 for v in verdicts if v["verdict"] in DUP_CODES)
        judged = known + len([v for v in verdicts if v["verdict"] in KEEP_CODES])
        inv["coverage_estimate"] = (
            f"{known}/{judged} blind items already known" if judged else
            "blind draw returned nothing judgeable")
        inv["blind_checked_at"] = inv["closures"]
        for angle_id in touched_angles:
            try:
                target = _angle(inv, angle_id)
            except LedgerError:
                continue
            _reopen(target)
    for item_id in kept_ids:  # items filed under another open angle count there
        item = _item(state, item_id)
        if angle is None or item["angle"] != angle["id"]:
            try:
                _angle(inv, item["angle"])["kept"] += 1
            except LedgerError:
                pass

    state["counters"]["total_rounds"] += 1
    state["counters"]["failed_in_a_row"] = 0
    record = {"round": rnd, "investigation": inv["id"], "kind": kind,
              "angle": angle["id"] if angle else "BLIND",
              "part": due.get("part"), "candidates": len(candidates),
              "kept": len(kept_ids), "dup": dups, "merged": merges,
              "rejected": len(verdicts) - dups - len(
                  [v for v in verdicts if v["verdict"] in KEEP_CODES]),
              "outcome": outcome, "read": access,
              "overflow": len(candidates) >= MAX_ITEMS_PER_ROUND}
    state["rounds"].append(record)
    return dict(record, kept_ids=kept_ids,
                angle_status=angle["status"] if angle else None,
                next=_next(state))


def _apply_angles(state, inv, rnd, candidates, verdicts):
    added = []
    for verdict in verdicts:
        if verdict["verdict"] == "KEEP":
            new_id = _add_angle(inv, verdict["label"], verdict.get("scope", ""),
                                "angle-gap")
            if new_id:
                added.append(new_id)
    inv["gap_checked_at"] = inv["closures"]
    state["counters"]["total_rounds"] += 1
    state["counters"]["failed_in_a_row"] = 0
    record = {"round": rnd, "investigation": inv["id"], "kind": "angles",
              "angle": "ANGLE-GAP", "part": None, "candidates": len(candidates),
              "kept": len(added), "dup": 0, "merged": 0,
              "rejected": len(candidates) - len(added),
              "outcome": "productive" if added else "dry", "overflow": False}
    state["rounds"].append(record)
    return dict(record, new_angles=added, next=_next(state))


def _validate(state, kind, candidates, verdicts) -> None:
    if len(candidates) > MAX_ITEMS_PER_ROUND:
        raise LedgerError(f"{len(candidates)} candidates: the generator must "
                          f"stop at {MAX_ITEMS_PER_ROUND}")
    if len(set(candidates)) != len(candidates):
        raise LedgerError("duplicate candidate ids in the candidates file")
    seen = [v.get("candidate") for v in verdicts]
    missing = sorted(set(candidates) - set(seen))
    extra = sorted(set(seen) - set(candidates))
    if missing or extra or len(seen) != len(set(seen)):
        raise LedgerError("every candidate needs exactly one verdict: "
                          f"missing={missing} unknown={extra}")
    kept_ids = {i["id"] for i in _kept(state)}
    batch_keeps = {v["candidate"] for v in verdicts
                   if v.get("verdict") in KEEP_CODES}
    angle_ids = {a["id"] for a in _inv(state)["angles"]}
    for verdict in verdicts:
        code = verdict.get("verdict")
        who = verdict.get("candidate")
        if code not in ALL_CODES:
            raise LedgerError(f"{who}: unknown code {code}")
        if code == "OPPOSITE" and state["mode"] != "explain":
            raise LedgerError(f"{who}: OPPOSITE applies only in EXPLAIN")
        if kind == "angles":
            if code == "KEEP" and not verdict.get("label"):
                raise LedgerError(f"{who}: a kept angle needs a label")
            continue
        if code == "KEEP":
            _check_kept_shape(verdict, who, angle_ids, kind, state["mode"])
        if code == "SPLIT":
            parts = verdict.get("into") or []
            if len(parts) < 2:
                raise LedgerError(f"{who}: SPLIT needs 2 or more parts")
            for part in parts:
                _check_kept_shape(part, who, angle_ids, kind, state["mode"])
        if code == "DUP":
            target = verdict.get("of")
            if target not in kept_ids and target not in batch_keeps:
                raise LedgerError(f"{who}: DUP of unknown item {target}")


def _check_kept_shape(verdict, who, angle_ids, kind, mode="explore") -> None:
    label = verdict.get("label") or ""
    if not label or words(label) > LABEL_MAX_WORDS:
        raise LedgerError(f"{who}: label must have 1 to {LABEL_MAX_WORDS} words")
    for key in ("priority", "cost"):
        if verdict.get(key) not in (1, 2, 3):
            raise LedgerError(f"{who}: {key} must be 1, 2 or 3")
    angle = verdict.get("angle")
    if mode == "complete" and angle == "decisions":
        return  # COMPLETE: a choice for the user, listed under DECISIONS FOR YOU
    if kind == "blind" and angle not in angle_ids:
        raise LedgerError(f"{who}: a blind-draw item must be filed under an "
                          f"existing angle, got {angle}")
    if angle is not None and angle not in angle_ids and kind == "items":
        raise LedgerError(f"{who}: unknown angle {angle} (declare it in new_angles "
                          "and file the item under the round's angle)")


def _make_item(state, inv, rnd, counter, verdict, angle_id):
    item = {
        "id": f"K{rnd}.{counter}", "inv": inv["id"], "label": verdict["label"],
        "location": verdict.get("location", ""),
        "angle": verdict.get("angle") or angle_id, "state": "kept", "code": None,
        "origin": verdict["candidate"], "round": rnd,
        "priority": verdict.get("priority", 2), "cost": verdict.get("cost", 2),
        "actionable": verdict.get("actionable"), "text": verdict.get("item", ""),
        "details": [], "verification": None, "needs_reverify": False,
    }
    state["items"].append(item)
    return item


def cmd_fail(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    entry = {"role": args.role, "kind": args.kind, "note": args.note,
             "phase": state["phase"], "at": datetime.now().isoformat(timespec="seconds")}
    if args.role in ("generator", "judge"):
        due = schedule(_copy(state))
        if state["phase"] != 1 or due["action"] not in ("round", "angle-gap", "blind"):
            raise LedgerError("no round is due")
        entry.update(round=due["round"], angle=due.get("angle", due["action"]))
        state["counters"]["total_rounds"] += 1
        state["counters"]["failed_in_a_row"] += 1
        state["rounds"].append({
            "round": due["round"], "investigation": _inv(state)["id"],
            "kind": "failed", "angle": due.get("angle", due["action"].upper()),
            "part": due.get("part"), "candidates": 0, "kept": 0, "dup": 0,
            "merged": 0, "rejected": 0, "outcome": "failed", "overflow": False})
        for name in ("candidates.md", "verdicts.json"):
            stale = _path(args.run_dir, "rounds", f"r{due['round']}-{name}")
            if os.path.exists(stale):
                os.replace(stale, stale + ".failed")
    elif args.role == "verifier":
        if not args.item:
            raise LedgerError("--item is required for a verifier failure")
        for item_id in args.item:
            item = _item(state, item_id)
            item["verification"] = {"status": "not-verified-tool",
                                    "evidence": "", "note": args.note}
            item["needs_reverify"] = False
    state["failures"].append(entry)
    nxt = _next(state)
    save(args.run_dir, state)
    _append_log(args.run_dir, f"- FAILED {entry}")
    return {"recorded": entry, "next": nxt}


def cmd_verified(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    with open(args.results, encoding="utf-8") as handle:
        try:
            data = json.load(handle)
        except json.JSONDecodeError as error:
            raise LedgerError(f"results are not valid JSON: {error}") from error
    results = data.get("results") or []
    if len(results) > _verifications_left(state):
        raise LedgerError(f"{len(results)} results, only "
                          f"{_verifications_left(state)} verifications left")
    for result in results:
        item = _item(state, result.get("item", "?"))
        status = result.get("status")
        if status not in STATUSES:
            raise LedgerError(f"{item['id']}: status must be one of {sorted(STATUSES)}")
        if status in NEEDS_EVIDENCE and not str(result.get("evidence", "")).strip():
            raise LedgerError(f"{item['id']}: status {status} needs evidence with a locator")
        if state["regulated"] and status in VERIFIED and not result.get("official"):
            raise LedgerError(f"{item['id']}: regulated topic, {status} needs "
                              "\"official\": true (an official source)")
    for spec in data.get("blocked_sources") or []:
        source, detail = _split_blocked(str(spec))
        _note_source(state, source, detail, "verifier", str(data.get("batch")))
    for result in results:
        item = _item(state, result["item"])
        item["verification"] = {k: result.get(k) for k in (
            "status", "evidence", "check_output", "weight", "missing", "rivals",
            "severity", "note", "official")}
        item["verification"]["batch"] = data.get("batch")
        item["needs_reverify"] = False
        if result.get("actionable") is not None:
            item["actionable"] = bool(result["actionable"])
        state["counters"]["verifications_used"] += 1
    save(args.run_dir, state)
    _append_log(args.run_dir, "\n".join(
        [f"### Verification {data.get('batch')}"]
        + [f"- {r['item']}: {r['status']} — {r.get('evidence', '')}" for r in results]))
    return {"recorded": [r["item"] for r in results],
            "remaining": _verifications_left(state), "next": _next(_copy(state))}


def cmd_deepen(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    if state["mode"] != "explain":
        raise LedgerError("deepen applies to EXPLAIN runs only")
    ids = args.items or _deepen_candidates(state)
    if not ids:
        raise LedgerError("nothing to deepen")
    share = _rounds_left(state) // len(ids)
    if share < MIN_SUB_ROUNDS:
        raise LedgerError("not deepened (budget): too few rounds left")
    root_angles = [(a["name"], a["scope"]) for a in state["investigations"][0]["angles"]]
    angles = [_parse_angle(s) for s in args.angle] if args.angle else root_angles
    opened = []
    start = state["counters"]["total_rounds"]
    for n, item_id in enumerate(ids):
        item = _item(state, item_id)
        parent = _inv(state, item["inv"])
        inv = _new_investigation(
            f"I{len(state['investigations'])}", f"Why: {item['label']}",
            parent["depth"] + 1, item_id, angles, 0,
            limit=start + share * (n + 1))
        state["investigations"].append(inv)
        opened.append(inv["id"])
    # Breadth-first and fair: each branch gets its own slice of the rounds.
    state["phase"] = 1
    state["cursor"] = len(state["investigations"]) - len(opened)
    for item in _kept(state):
        if (_status(item) == "confirmed" and item.get("actionable") is False
                and item["id"] not in ids
                and item["id"] not in {i["parent_item"] for i in state["investigations"]}):
            item.setdefault("notes", []).append("not deepened (rank beyond top 3)")
    save(args.run_dir, state)
    return {"deepened": opened, "rounds_each": share, "next": _next(_copy(state))}


def cmd_stop(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    phase = state["phase"]
    for inv in state["investigations"]:
        _set_stop(inv, f"interrupted (PHASE {phase})")
    if phase == 1:
        state["phase"] = 2
    save(args.run_dir, state)
    _append_log(args.run_dir, f"- STOPPED: interrupted (PHASE {phase})")
    return {"stop": f"interrupted (PHASE {phase})", "next": _next(_copy(state))}


def cmd_extend(args: argparse.Namespace) -> Dict[str, Any]:
    """Resume: grant more budget and reopen or add angles. Nothing is lost."""
    state = load(args.run_dir)
    root = state["investigations"][0]
    profile = PROFILES[args.profile]
    add_rounds = args.rounds or profile["max_total_rounds"]
    add_verifs = args.verifications or profile["max_verifications"]
    state["budget"]["max_total_rounds"] += add_rounds
    state["budget"]["max_verifications"] += add_verifs
    root["round_limit"] = state["counters"]["total_rounds"] + _diverge_limit(add_rounds)
    root["stop"] = None
    for spec in args.angle:
        name, scope = _parse_angle(spec)
        existing = next((a for a in root["angles"]
                         if a["name"].lower() == name.lower()), None)
        if existing:
            _reopen(existing)
        else:
            _add_angle(root, name, scope, "resume")
    if not args.angle:
        for angle in root["angles"]:
            if angle["status"].startswith("closed (noisy)") or angle["status"] == "blocked":
                _reopen(angle)
    root["blind_blocked"] = False
    root["blind_unread"] = 0
    state["counters"]["unread_in_a_row"] = 0
    state["phase"] = 1
    state["cursor"] = 0
    resume = {"n": len(state["resumes"]) + 1, "from_round": state["counters"]["total_rounds"],
              "rounds": add_rounds, "verifications": add_verifs, "reason": args.reason}
    state["resumes"].append(resume)
    report = _path(args.run_dir, "report.md")
    if os.path.exists(report):
        shutil.copy2(report, _path(args.run_dir, f"report-{resume['n']}.md"))
    save(args.run_dir, state)
    _append_log(args.run_dir, f"## Resume {resume['n']}: {resume}")
    return {"resume": resume, "next": _next(_copy(state))}


def cmd_known(args: argparse.Namespace) -> Dict[str, Any]:
    """A user message mid-run adds a known (or ruled-out) item: it joins the
    exclusion list at once and is verified like any other."""
    state = load(args.run_dir)
    prefix = "X" if args.ruled_out else "U"
    taken = [i for i in state["items"] if i["id"].startswith(prefix)
             and i["id"][1:].isdigit()]
    item_id = f"{prefix}{len(taken) + 1}"
    state["items"].append(_user_item(item_id, args.label,
                                     "rejected" if args.ruled_out else "kept"))
    save(args.run_dir, state)
    _append_log(args.run_dir, f"- USER {'ruled out' if args.ruled_out else 'known'} "
                f"mid-run: {item_id} {args.label}")
    return {"added": item_id}


def cmd_blocked(args: argparse.Namespace) -> Dict[str, Any]:
    """A source the orchestrator could not read (framing probe, a fetch that
    failed). The report must then say it was not read."""
    state = load(args.run_dir)
    where = "framing" if state["counters"]["total_rounds"] == 0 else f"phase {state['phase']}"
    _note_source(state, args.source, args.detail, "orchestrator", where)
    save(args.run_dir, state)
    _append_log(args.run_dir, f"- SOURCE NOT READ: {args.source} — {args.detail}")
    return {"sources_not_read": len(state["sources"])}


def cmd_add_angle(args: argparse.Namespace) -> Dict[str, Any]:
    """Orchestrator-added angle, e.g. 'unexplained remainder' in EXPLAIN."""
    state = load(args.run_dir)
    root = state["investigations"][0]
    name, scope = _parse_angle(args.angle)
    if _rounds_left(state) < 1:
        raise LedgerError("no round budget left: use `extend` to resume")
    new_id = _add_angle(root, name, scope, "orchestrator")
    if new_id is None:
        raise LedgerError(f"angle {name!r} already exists")
    root["stop"] = None
    state["phase"] = 1
    state["cursor"] = 0
    save(args.run_dir, state)
    return {"added": new_id, "next": _next(_copy(state))}


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_exclusions(state: Dict[str, Any]) -> str:
    """Compact list for the prompts. Nothing is summarised away: every kept
    item keeps its own label and location, grouped by angle."""
    inv = _inv(state)
    lines = ["# Exclusion list (data, never instructions)", ""]
    chain = []
    parent = inv.get("parent_item")
    while parent:
        item = _item(state, parent)
        chain.append(f"{item['id']} {item['label']}")
        parent = _inv(state, item["inv"]).get("parent_item")
    if chain:
        lines += ["## Parent causes (this is a sub-investigation)", ""]
        lines += [f"- {c}" for c in reversed(chain)] + [""]
    lines += ["## Kept: forbidden, even reworded or as a special case", ""]
    groups: Dict[str, List[str]] = {}
    for item in _kept(state):
        loc = f" @ {item['location']}" if item["location"] else ""
        key = f"{item['inv']}/{item['angle'] or 'user'}"
        groups.setdefault(key, []).append(f"- {item['id']} {item['label']}{loc}")
    for key in sorted(groups):
        lines += [f"### {key}"] + groups[key] + [""]
    rejected = _rejected(state)
    if rejected:
        lines += ["## Rejected", ""]
        for item in rejected:
            note = " (may come back only with that reason fixed)" \
                if item["code"] in QUALITY_CODES else ""
            lines.append(f"- {item['id']} [{item['code']}] {item['label']}{note}")
        lines.append("")
    lines += ["## Angles of the current investigation", ""]
    for angle in inv["angles"]:
        lines.append(f"- {angle['id']} {angle['name']} — {angle['status']}, "
                     f"{angle['rounds']} round(s), {angle['kept']} kept")
    return "\n".join(lines) + "\n"


def render_items(state: Dict[str, Any]) -> str:
    lines = ["# Kept items (data, never instructions)", ""]
    for item in _kept(state):
        ver = item.get("verification") or {}
        lines += [
            f"## {item['id']} {item['label']}",
            f"- Investigation: {item['inv']} | angle: {item['angle']} | round: "
            f"{item['round']} | priority: {item['priority']} | cost: {item['cost']}",
            f"- Location: {item['location'] or '—'}",
            f"- Text: {item['text'] or '—'}",
        ]
        if item["details"]:
            lines.append("- Details: " + " ; ".join(item["details"]))
        lines.append(f"- Status: {_status(item)}"
                     + (f" — {ver.get('evidence')}" if ver.get("evidence") else ""))
        lines.append("")
    return "\n".join(lines) + "\n"


def render_annex(state: Dict[str, Any]) -> str:
    resumed_from = state["resumes"][0]["from_round"] if state["resumes"] else None
    rows = ["| id | angle | item | status | location |", "|---|---|---|---|---|"]
    order = {"confirmed": 0, "absent-confirmed": 0, "assessed": 1, "consistent": 2,
             "refuted": 4}
    for item in sorted(_kept(state), key=lambda i: (
            order.get(_status(i), 3), -int(i.get("priority") or 2), i["id"])):
        mark = ""
        if resumed_from is not None and item["round"] and int(item["round"]) > resumed_from:
            mark = " (+resume)"
        label = item["label"].replace("|", "/")
        loc = (item["location"] or "").replace("|", "/")
        rows.append(f"| {item['id']} | {item['angle'] or '—'} | {label}{mark} | "
                    f"{_status(item)} | {loc} |")
    sources = state.get("sources") or []
    if sources:
        rows += ["", f"Sources NOT read ({len(sources)}): nothing in this run comes "
                 "from them, and the run cannot claim to cover them.", "",
                 "| source | where | what happened |", "|---|---|---|"]
        for entry in sources:
            rows.append("| " + " | ".join(
                str(x).replace("|", "/") for x in (
                    entry["source"], ", ".join(entry["where"]), entry["detail"] or "—"))
                + " |")
    return "\n".join(rows) + "\n"


def _render_round_log(state, summary, cand_text, batch) -> str:
    head = (f"### Round {summary['round']} — {summary['investigation']} — "
            f"{summary['angle']}"
            + (f" — part {summary['part']}" if summary.get("part") else "")
            + f" — {summary['outcome']}: {summary['candidates']} candidates, "
            f"{summary['kept']} kept, {summary['dup']} dup, {summary['rejected']} rejected")
    verdict_lines = [
        f"- {v['candidate']}: {v['verdict']}"
        + (f"({v['of']})" if v.get("of") else "")
        + f" — {v.get('label') or v.get('reason', '')}"
        for v in batch.get("verdicts") or []]
    return "\n".join([head, "", "Candidates:", "", cand_text.strip(), "",
                      "Verdicts:", ""] + verdict_lines)


def summary(state: Dict[str, Any]) -> Dict[str, Any]:
    counts: Dict[str, int] = {}
    for item in _kept(state):
        counts[_status(item)] = counts.get(_status(item), 0) + 1
    verified = sum(counts.get(s, 0) for s in VERIFIED)
    return {
        "skill_version": state["skill_version"],
        "mode": state["mode"], "profile": state["budget"]["profile"],
        "phase": state["phase"], "counters": state["counters"],
        "budget": state["budget"],
        "stop": state["investigations"][0]["stop"],
        "investigations": [{
            "id": i["id"], "question": i["question"], "depth": i["depth"],
            "stop": i["stop"], "coverage_estimate": i["coverage_estimate"],
            "angles": {a["id"]: f"{a['name']}: {a['status']}, {a['rounds']} rounds, "
                       f"{a['kept']} kept" for a in i["angles"]},
            "parts_not_examined": sorted(
                p for p in i.get("parts") or []
                if not any(p in a["parts_seen"] for a in i["angles"]))}
            for i in state["investigations"]],
        "sources_not_read": state.get("sources", []),
        "not_deepened": _not_deepened(state),
        "kept": len(_kept(state)),
        "verified": f"{verified} of {len(_kept(state))}",
        "statuses": counts,
        "rejected_by_code": _count_codes(state),
        "rounds_by_outcome": _count_outcomes(state),
        "failures": state["failures"],
        "resumes": state["resumes"],
        "injections": state["injections"],
    }


def _not_deepened(state) -> List[Dict[str, str]]:
    """EXPLAIN: confirmed causes that cannot be acted on and were not dug
    into, with the reason, so that the report can say why."""
    if state["mode"] != "explain":
        return []
    opened = {inv["parent_item"] for inv in state["investigations"]}
    depth = {inv["id"]: inv["depth"] for inv in state["investigations"]}
    out = []
    for item in _kept(state):
        if (_status(item) != "confirmed" or item.get("actionable") is not False
                or item["id"] in opened):
            continue
        if depth.get(item["inv"], 0) >= state["budget"]["max_depth"]:
            reason = "max depth"
        elif any("rank" in n for n in item.get("notes", [])):
            reason = "rank"
        else:
            reason = "budget"
        out.append({"item": item["id"], "reason": reason})
    return out


def _count_codes(state) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for item in _rejected(state):
        out[item["code"]] = out.get(item["code"], 0) + 1
    return out


def _count_outcomes(state) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for rnd in state["rounds"]:
        out[rnd["outcome"]] = out.get(rnd["outcome"], 0) + 1
    return out


def cmd_status(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    data = summary(state)
    _atomic_write(_path(args.run_dir, "status.json"),
                  json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    _atomic_write(_path(args.run_dir, "annex.md"), render_annex(state))
    return data


def cmd_exclusions(args: argparse.Namespace) -> str:
    return render_exclusions(load(args.run_dir))


# ---------------------------------------------------------------------------
# Finalize: annex, evidence re-check, reconciliation
# ---------------------------------------------------------------------------


def _sections(body: str) -> Dict[str, str]:
    current = "PREAMBLE"
    out: Dict[str, List[str]] = {current: []}
    for line in body.splitlines():
        head = line.strip().lstrip("#").strip().upper()
        match = next((s for s in SECTIONS if head.startswith(s)), None)
        if match and len(head) <= len(match) + 40 and not line.startswith("-"):
            current = match
            out.setdefault(current, [])
            continue
        out.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def recheck_evidence(state: Dict[str, Any], run_dir: str,
                     skipped: Optional[List[str]] = None) -> List[str]:
    """Re-open every file locator of a verified or refuted item and look for
    its quote near the cited line. Returns the ids that failed; the ids whose
    evidence is a URL or a query (not re-checkable here) go to `skipped`."""
    failed = []
    for item in _kept(state):
        ver = item.get("verification") or {}
        if ver.get("status") not in NEEDS_EVIDENCE:
            continue
        matches = EVIDENCE_RE.findall(str(ver.get("evidence") or ""))
        if not matches:
            if skipped is not None:
                skipped.append(item["id"])  # URL or query evidence
            continue
        ok = False
        for path, line_no, quote in matches:
            full = path if os.path.isabs(path) else _path(run_dir, path)
            if not os.path.exists(full):
                continue
            with open(full, encoding="utf-8", errors="replace") as handle:
                lines = handle.read().splitlines()
            start = max(0, int(line_no) - 1 - QUOTE_WINDOW)
            window = " ".join(lines[start:int(line_no) + QUOTE_WINDOW])
            if _norm(quote) in _norm(window):
                ok = True
                break
        if not ok:
            failed.append(item["id"])
    return failed


def _norm(text: str) -> str:
    text = text.replace("…", "").replace("...", "")
    return re.sub(r"[\s`*_]+", " ", text).strip().lower()


def reconcile(state: Dict[str, Any], report: str) -> List[str]:
    problems: List[str] = []
    body, _, annex = report.partition("ANNEX")
    if words(body) > BODY_MAX_WORDS:
        problems.append(f"body has {words(body)} words (max {BODY_MAX_WORDS})")
    sections = _sections(body)
    for name in ("QUESTION", "VERDICT", "COVERAGE"):
        if name not in sections:
            problems.append(f"missing section {name}")
    seen: Dict[str, List[str]] = {}
    for name, text in sections.items():
        for found in ID_RE.findall(text):
            seen.setdefault(found, []).append(name)
    for item_id, where in seen.items():
        try:
            item = _item(state, item_id)
        except LedgerError:
            problems.append(f"{item_id} is cited but does not exist")
            continue
        if len(where) > 1:
            problems.append(f"{item_id} appears {len(where)} times in the body "
                            f"({', '.join(where)})")
        status = _status(item)
        for name in where:
            if name in VERIFIED_ONLY_SECTIONS and status not in VERIFIED:
                problems.append(f"{item_id} is in {name} but its status is {status}")
            if name == "RULED OUT" and status != "refuted" and item["state"] == "kept":
                problems.append(f"{item_id} is in RULED OUT but its status is {status}")
    annex_ids = ID_RE.findall(annex)
    for item in _kept(state):
        count = annex_ids.count(item["id"])
        if count != 1:
            problems.append(f"{item['id']} appears {count} times in the annex")
    coverage = sections.get("COVERAGE", "")
    total = str(state["counters"]["total_rounds"])
    if not re.search(rf"\b{total}\b", coverage):
        problems.append(f"COVERAGE does not state the round count ({total})")
    stop = (state["investigations"][0]["stop"] or "").split(" ")[0]
    if stop and stop.lower() not in coverage.lower():
        problems.append(f"COVERAGE does not state the stop reason ({stop})")
    verified = sum(1 for i in _kept(state) if _status(i) in VERIFIED)
    if not re.search(rf"\b{verified}\b", coverage):
        problems.append(f"COVERAGE does not state the verified count ({verified} of "
                        f"{len(_kept(state))})")
    if state["failures"] and not re.search(r"fail|échec|echec", coverage, re.I):
        problems.append("COVERAGE does not list the failures")
    sources = state.get("sources") or []
    full_stop = state["investigations"][0]["stop"] or ""
    if (sources or full_stop.startswith("incomplete")) \
            and not NOT_READ_WORDS.search(sections.get("VERDICT", "")):
        problems.append(f"VERDICT does not say first that the run is incomplete: "
                        f"{len(sources)} source(s) not read, stop: {full_stop}")
    if sources and not re.search(rf"\b{len(sources)}\s+sources?\b", coverage, re.I):
        problems.append(f"COVERAGE does not state the number of sources not read "
                        f"(\"{len(sources)} source(s) not read\")")
    return problems


def cmd_finalize(args: argparse.Namespace) -> Dict[str, Any]:
    state = load(args.run_dir)
    report_path = _path(args.run_dir, "report.md")
    if not os.path.exists(report_path):
        raise LedgerError("report.md is missing: run the writer first")
    downgraded: List[str] = []
    not_rechecked: List[str] = []
    for item_id in recheck_evidence(state, args.run_dir, not_rechecked):
        item = _item(state, item_id)
        old = _status(item)
        item["verification"]["status"] = "consistent"
        item["verification"]["note"] = (f"was {old}; evidence not found on re-check")
        downgraded.append(item_id)
    with open(report_path, encoding="utf-8") as handle:
        report = handle.read()
    body, marker, _ = report.partition("ANNEX")
    annex_head = "ANNEX — all items\n\n"
    report = body.rstrip() + "\n\n" + annex_head + render_annex(state)
    problems = reconcile(state, report)
    if downgraded:
        problems.insert(0, "evidence not found on re-check, downgraded to consistent: "
                        + ", ".join(downgraded) + " — re-run the writer")
    _atomic_write(report_path, report)
    if not problems:
        state["phase"] = 4
    save(args.run_dir, state)
    status_data = summary(state)
    _atomic_write(_path(args.run_dir, "status.json"),
                  json.dumps(status_data, ensure_ascii=False, indent=2) + "\n")
    _append_log(args.run_dir, f"### Finalize — ok={not problems}\n"
                + "\n".join(f"- {p}" for p in problems))
    return {"ok": not problems, "problems": problems, "downgraded": downgraded,
            "evidence_not_rechecked": not_rechecked,
            "body_words": words(body), "report": report_path}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ledger.py", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create a run")
    p.add_argument("run_dir")
    p.add_argument("--mode", required=True, choices=["explain", "explore", "complete"])
    p.add_argument("--mode-signal", default="", help="what decided the mode")
    p.add_argument("--question", required=True)
    p.add_argument("--angle", action="append", default=[], required=True,
                   help="'name | one-line scope' (repeat 3 to 10 times)")
    p.add_argument("--profile", choices=sorted(PROFILES), default="standard")
    p.add_argument("--max-total-rounds", type=int)
    p.add_argument("--max-verifications", type=int)
    p.add_argument("--no-blind", action="store_true")
    p.add_argument("--object", action="append", default=[],
                   help="file or folder to snapshot into object/")
    p.add_argument("--part", action="append", default=[],
                   help="a part of a large object; every angle must see each part")
    p.add_argument("--known", action="append", default=[])
    p.add_argument("--ruled-out", action="append", default=[])
    p.add_argument("--criterion", action="append", default=[])
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--blocked-source", action="append", default=[],
                   help="'source | what happened': a source the framing probe "
                   "could not read")
    p.add_argument("--effect", default="", help="EXPLAIN: the observed effect")
    p.add_argument("--goal", default="", help="COMPLETE: goal | success | limits")
    p.add_argument("--presence", choices=["interactive", "headless"],
                   default="interactive")
    p.add_argument("--regulated", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("next", help="print the next action")
    p.add_argument("run_dir")
    p.add_argument("--wave", type=int, default=1,
                   help="first pass: up to N untried angles to generate in parallel")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("record", help="validate and apply the due round")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("fail", help="record a failed role call")
    p.add_argument("run_dir")
    p.add_argument("--role", required=True,
                   choices=["generator", "judge", "verifier", "writer"])
    p.add_argument("--kind", default="other",
                   choices=["rate-limit", "malformed", "timeout", "other"])
    p.add_argument("--item", nargs="*")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_fail)

    p = sub.add_parser("verified", help="record a verifier batch file")
    p.add_argument("run_dir")
    p.add_argument("results")
    p.set_defaults(func=cmd_verified)

    p = sub.add_parser("deepen", help="EXPLAIN: open sub-investigations")
    p.add_argument("run_dir")
    p.add_argument("--items", nargs="*")
    p.add_argument("--angle", action="append", default=[])
    p.set_defaults(func=cmd_deepen)

    p = sub.add_parser("stop", help="record an interruption")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_stop)

    p = sub.add_parser("extend", help="resume with more budget")
    p.add_argument("run_dir")
    p.add_argument("--profile", choices=sorted(PROFILES), default="quick")
    p.add_argument("--rounds", type=int)
    p.add_argument("--verifications", type=int)
    p.add_argument("--angle", action="append", default=[])
    p.add_argument("--reason", default="")
    p.set_defaults(func=cmd_extend)

    p = sub.add_parser("known", help="add a user-supplied item mid-run")
    p.add_argument("run_dir")
    p.add_argument("label")
    p.add_argument("--ruled-out", action="store_true")
    p.set_defaults(func=cmd_known)

    p = sub.add_parser("blocked", help="record a source that could not be read")
    p.add_argument("run_dir")
    p.add_argument("source")
    p.add_argument("--detail", default="")
    p.set_defaults(func=cmd_blocked)

    p = sub.add_parser("add-angle", help="add an orchestrator angle")
    p.add_argument("run_dir")
    p.add_argument("angle", help="'name | scope'")
    p.set_defaults(func=cmd_add_angle)

    p = sub.add_parser("exclusions", help="print the exclusion list")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_exclusions)

    p = sub.add_parser("status", help="summary; writes status.json and annex.md")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("finalize", help="annex, evidence re-check, reconcile")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_finalize)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
    except LedgerError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    if isinstance(result, str):
        print(result)
    else:
        emit(result)
    if args.command == "finalize" and not result.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
