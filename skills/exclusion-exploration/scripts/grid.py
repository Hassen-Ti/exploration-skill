"""Grid runs: sampling without replacement with a quality score per idea.

One draw = one fresh agent, one angle nobody took yet, at most `cells` ideas.
What was drawn never comes back: kept and rejected ideas both stay on the
exclusion list. A checker answers five yes/no criteria for each idea and this
module, not the model, turns the answers into a decision and a score:

    quality = value (1 to 3) x reliability (1, 0.5, 0.25 or 0)

An idea that fails one criterion scores 0 and is rejected. The yield of the
last draws decides when to propose stopping. ledger.py owns the state, the
file locks and the commands; this module holds the rules, page.py the pages.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

MIN_SIZE, MAX_SIZE = 3, 10
FRAME = 10           # the grid shown is always FRAME x FRAME; the level sets how much is filled
LEVELS = {"quick": (4, 3), "standard": (10, 10)}  # angles x ideas filled; else "custom"

# Criterion -> code given to an idea that fails it. Order matters: the first
# failed criterion names the rejection.
CRITERIA = (("precise", "VAGUE"), ("new", "DUP"), ("specific", "GENERIC"),
            ("grounded", "UNGROUNDED"), ("useful", "USELESS"))
REJECT_CODES = {code for _, code in CRITERIA if code != "DUP"}

# No "assessed" here: an idea backed by reasoning alone is probable at best.
CHECK_STATUSES = {"confirmed", "absent-confirmed", "consistent", "unverified", "refuted"}
RELIABILITY = {"confirmed": 1.0, "absent-confirmed": 1.0, "assessed": 1.0,
               "consistent": 0.5, "refuted": 0.0, "assessed-no": 0.0}
UNVERIFIED_WEIGHT = 0.25
MAX_VALUE = 3
# An idea is a card read in about 15 seconds: characters asked for each field.
# A field up to SLACK longer passes, so a batch is not redone for three letters.
CARD = {"label": 60, "why": 160, "change": 90}
SLACK = 1.25
MIN_SOLID = 3        # an angle with fewer valid ideas is too weak for a row (see min_solid)
WINDOW = 5           # draws the yield is measured on
LOW_YIELD = 0.10     # share of the best possible score below which to stop
EXTRA_DRAWS = 0.5    # weak angles allowed per grid, as a share of its rows

ANGLE_RE = re.compile(r"^[\s>*_-]*Angle[*_]*:[*_]*\s*(.+?)\s*$", re.MULTILINE | re.IGNORECASE)
FILES_RE = re.compile(r"^[\s>*_-]*Files read[*_]*:[*_]*\s*(.*?)\s*$", re.MULTILINE | re.IGNORECASE)
TITLE_RE = re.compile(r"^##\s+(C\d+\.\d+)[ \t]*(.*?)\s*$", re.MULTILINE)
ZERO_RE = re.compile(r"ZERO\s+ITEMS", re.IGNORECASE)


# --- score -----------------------------------------------------------------


def status_of(item: Dict[str, Any]) -> str:
    return (item.get("verification") or {}).get("status", "not verified")


def quality(item: Dict[str, Any]) -> float:
    if item["state"] != "kept":
        return 0.0
    return int(item.get("priority") or 0) * RELIABILITY.get(status_of(item), UNVERIFIED_WEIGHT)


def valid(item: Dict[str, Any]) -> bool:
    """Kept and not refuted since."""
    return item["state"] == "kept" and RELIABILITY.get(status_of(item), 1) > 0


def min_solid(state: Dict[str, Any]) -> int:
    """Valid ideas an angle needs to fill a row: 3, or half of a short row."""
    return min(MIN_SOLID, (state["grid"]["cells"] + 1) // 2)


def decide(check: Dict[str, Any]) -> str:
    """KEEP, or the code of the first criterion answered no."""
    for name, code in CRITERIA:
        if check["criteria"][name] is not True:
            return code
    return "KEEP"


def shape_problem(check: Dict[str, Any], label_max: int) -> Optional[str]:
    """Why a check cannot be used, or None."""
    answers = check.get("criteria")
    if not isinstance(answers, dict) or any(
            not isinstance(answers.get(name), bool) for name, _ in CRITERIA):
        return "criteria must answer true or false to " + ", ".join(n for n, _ in CRITERIA)
    if decide(check) != "KEEP":
        return None if str(check.get("reason") or "").strip() else "a rejected idea needs a reason"
    label = str(check.get("label") or "")
    if not label or len(label.split()) > label_max:
        return f"label must have 1 to {label_max} words"
    for key, why in (("swap_test", "why the idea is false for another subject"),
                     ("change", "what one would do differently")):
        if not str(check.get(key) or "").strip():
            return f"{key} is empty: say {why}, or answer the criterion no"
    if not str(check.get("why") or "").strip():
        return "why is empty: say how the problem or the proposal works"
    for key, size in CARD.items():
        if len(str(check[key])) > size * SLACK:
            return (f"{key} has {len(str(check[key]))} characters: rewrite it in {size}, "
                    "the details go in item")
    if check.get("value") not in (1, 2, 3):
        return "value must be 1, 2 or 3 (0 is a rejection)"
    if check.get("status") not in CHECK_STATUSES:
        return f"status must be one of {sorted(CHECK_STATUSES)}"
    if check["status"] not in ("unverified", "consistent") and \
            not str(check.get("evidence") or "").strip():
        return f"status {check['status']} needs evidence with a locator"
    return None


# --- the candidates file ---------------------------------------------------


def parse_draw(text: str, files: List[str]) -> Dict[str, Any]:
    """Angle, titles and files read, from the generator's output."""
    match = ANGLE_RE.search(text)
    name, _, scope = (match.group(1) if match else "").partition("|")
    listed = FILES_RE.search(text)
    names = [n.strip(" `*") for n in re.split(r"[;,]", listed.group(1))] if listed else []
    return {"angle": name.strip(" `*"), "scope": scope.strip(),
            "titles": TITLE_RE.findall(text), "zero": bool(ZERO_RE.search(text)),
            "files": [f for f in files if f in names]}


def draw_problem(state: Dict[str, Any], rnd: str, draw: Dict[str, Any]) -> Optional[str]:
    """Why the generator must be run again, or None."""
    titles, cells = draw["titles"], state["grid"]["cells"]
    ids = [c for c, _ in titles]
    if not titles:
        return None if draw["zero"] else ("no `## CNN.n` header and no ZERO ITEMS line: "
                                          "the file is malformed")
    if len(titles) > cells:
        return f"{len(titles)} ideas: the agent must stop at {cells}"
    if len(set(ids)) != len(ids) or any(
            not c.startswith((f"C{rnd}.", f"C{int(rnd)}.")) for c in ids):
        return f"idea ids must be distinct and start with C{rnd}."
    if not draw["angle"]:
        return "no `Angle: name | scope` line"
    taken = next((a for a in state["investigations"][0]["angles"]
                  if a["name"].strip().lower() == draw["angle"].lower()), None)
    if taken:
        return f"angle {draw['angle']!r} is already taken ({taken['id']}): pick another one"
    return None


# --- progress and stop rule ------------------------------------------------


def rows_filled(state: Dict[str, Any], n: Optional[int] = None) -> int:
    n = n or len(state["grid"]["grids"])
    return sum(1 for a in state["investigations"][0]["angles"]
               if a.get("grid") == n and a["status"] == "filled")


def draw_scores(state: Dict[str, Any]) -> List[Tuple[float, int]]:
    """(quality, valid ideas) of each draw that could read, oldest first."""
    out = []
    for rnd in state["grid"]["draws"]:
        items = [i for i in state["items"] if i["round"] == rnd]
        out.append((sum(quality(i) for i in items), sum(valid(i) for i in items)))
    return out


def best_score(state: Dict[str, Any]) -> int:
    return state["grid"]["cells"] * MAX_VALUE


def recent_yield(state: Dict[str, Any]) -> Optional[float]:
    scores = draw_scores(state)[-WINDOW:]
    return sum(q for q, _ in scores) / WINDOW if len(scores) == WINDOW else None


def low_yield(state: Dict[str, Any]) -> bool:
    """The last WINDOW draws bring too little, and the user has not already
    chosen to go on since."""
    if len(state["grid"]["draws"]) - state["grid"]["asked_at"] < WINDOW:
        return False
    mean = recent_yield(state)
    return mean is not None and mean < LOW_YIELD * best_score(state)


def remaining(state: Dict[str, Any]) -> str:
    """Removal estimate: two equal blocks of draws without replacement that
    bring n1 then n2 new ideas leave about n2^2 / (n1 - n2) to find. Hard
    ideas are drawn less often, so it is a floor, never a total."""
    counts = [n for _, n in draw_scores(state)]
    if len(counts) < 2 * WINDOW:
        return f"not measured (needs {2 * WINDOW} draws)"
    first, last = sum(counts[-2 * WINDOW:-WINDOW]), sum(counts[-WINDOW:])
    if last >= first:
        return "not measured (new ideas are not slowing down)" if last else "at least 0 more"
    return f"at least {round(last * last / (first - last))} more"


def readable_files(state: Dict[str, Any]) -> List[str]:
    return [e["file"] for e in state.get("snapshot") or [] if e.get("lines")]


def unread_files(state: Dict[str, Any]) -> List[str]:
    seen = set(state["grid"]["files_read"])
    return [f for f in readable_files(state) if f not in seen]


def stop_reason(state: Dict[str, Any]) -> str:
    """The stop to record when the run ends now. A low yield is a saturation
    only if everything was read; a full grid alone proves nothing."""
    mean = recent_yield(state)
    n = len(state["grid"]["grids"])
    if mean is None or mean >= LOW_YIELD * best_score(state):
        return f"budget ({n} grid(s), more to find)"
    if unread_files(state):
        return "incomplete (files not read)"
    return "saturation (low yield)"


def draw_limit(state: Dict[str, Any]) -> int:
    """Draws allowed from now on in a grid: its rows, room for weak angles,
    and never fewer than the yield needs to be measured."""
    rows = state["grid"]["rows"]
    return state["counters"]["total_rounds"] + max(WINDOW, rows + int(rows * EXTRA_DRAWS))


def open_grid(state: Dict[str, Any]) -> int:
    grids = state["grid"]["grids"]
    grids.append({"n": len(grids) + 1, "limit": draw_limit(state)})
    return len(grids)


def schedule(state: Dict[str, Any], rnd: str) -> Dict[str, Any]:
    """The next draw, or `grid-done` with its reason. The caller decides
    whether a finished grid needs the user's go-ahead."""
    grid = state["grid"]
    n = len(grid["grids"])
    reason = None
    if rows_filled(state) >= grid["rows"]:
        reason = "grid full"
    elif low_yield(state) and not grid["wanted"]:
        reason = "low yield"
    elif state["counters"]["total_rounds"] >= grid["grids"][-1]["limit"]:
        reason = "draw limit (too many weak angles)"
    if reason:
        return {"action": "grid-done", "grid": n, "reason": reason}
    action = {"action": "draw", "round": rnd, "grid": n, "row": rows_filled(state) + 1,
              "max_items": grid["cells"]}
    if grid["wanted"]:
        action["angle"] = grid["wanted"][0]
    if unread_files(state):
        action["files_never_read"] = len(unread_files(state))
    return action


# --- views -----------------------------------------------------------------

MARK = {"confirmed": "#", "absent-confirmed": "#", "assessed": "#", "consistent": "+",
        "refuted": "x", "assessed-no": "x"}


def summary(state: Dict[str, Any]) -> Dict[str, Any]:
    grid, files = state["grid"], readable_files(state)
    mean = recent_yield(state)
    return {"size": f"{grid['rows']} x {grid['cells']}", "grids": len(grid["grids"]),
            "rows_filled": rows_filled(state),
            "draws": len(grid["draws"]),
            "ideas": sum(valid(i) for i in state["items"]),
            "quality": round(sum(quality(i) for i in state["items"]), 2),
            "yield_last_draws": None if mean is None else
            f"{mean:.1f} of {best_score(state)} (stop is proposed below "
            f"{LOW_YIELD * best_score(state):g})",
            "remaining": remaining(state),
            "files_read": f"{len(files) - len(unread_files(state))}/{len(files)}",
            "files_not_read": unread_files(state)}


def render_text(state: Dict[str, Any]) -> str:
    """The heatmap for a plain terminal."""
    out, cells = [], state["grid"]["cells"]
    for entry in state["grid"]["grids"]:
        out.append(f"Grid {entry['n']}")
        rows: List[Tuple[str, List[Dict[str, Any]]]] = []
        loose: List[Dict[str, Any]] = []
        for angle in (a for a in state["investigations"][0]["angles"] if a.get("grid") == entry["n"]):
            found = [i for i in state["items"] if i["state"] == "kept" and i["angle"] == angle["id"]]
            if angle["status"] == "filled":
                rows.append((angle["name"], found))
            else:
                loose += found
        for name, found in rows + ([("(loose ideas)", loose)] if loose else []):
            marks = "".join(MARK.get(status_of(i), ".") for i in found).ljust(cells, "-").ljust(FRAME)
            out.append(f"  {name[:28]:28} {marks}  {sum(quality(i) for i in found):g}")
    out.append("# verified   + probable   . not verified   x refuted   - nothing more found   | quality")
    return "\n".join(out)
