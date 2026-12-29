"""Grid runs: sampling without replacement, in rounds.

Two numbers drive a run: how many rounds, and how many new cells each round
must bring. A round asks a fresh agent "what is missing from this list?",
compares the answer with the exclusion list, adds what is accepted, and asks
again for what is still missing. Categories and cells pile up, so the heatmap
grows from round to round.

Nothing drawn comes back. Agents do the judging: one says what is missing,
another compares each entry with the whole exclusion list, then answers the
yes/no criteria chosen for the subject. This module only counts and applies
the answers; it never decides that two entries are the same.

    quality = value (1 to 3) x reliability (1, 0.5, 0.25 or 0)

A run may also aim at a coverage instead of a number of rounds. How many
entries the bag holds is unknown, so it is measured the way ecologists count
fish (capture-recapture): a witness, an agent that has not seen the list,
answers the question from scratch. The share of its entries already on the
list is the coverage, and entries found / coverage is the size of the bag.
That size decides when the next witness is worth its cost, and the witness
decides whether to ask again or to stop. The rounds given are the ceiling.

ledger.py owns the state, the file locks and the commands; this module holds
the rules, page.py the pages.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Optional

LEVELS = {"quick": (2, 6), "standard": (10, 30)}  # rounds x new cells per round; else "custom"
MAX_ROUNDS, MAX_CELLS = 100, 50
MAX_DRAWS = 3        # agents one round may use to bring its cells
TARGETS = (50, 99)   # % of coverage a run may aim at; 100 can never be shown
FIRST_WITNESS = 2    # rounds before the first measure: a shorter list says little
WITNESS_EVERY = 3    # rounds without a measure, at most
WITNESS_CELLS = 20   # entries a witness brings, at least: a share of 6 means nothing
# A few broad categories, or the heatmap is a column of blocks with one square.
FIRST_FAMILIES, MAX_FAMILIES = 8, 15

# The criteria of a run: `new` always, then those chosen for its subject. The
# first one answered no names the rejection.
NEW = ("new", "Absent from the exclusion list, even under another name or as a special case?")
IDEAS = (("precise", "One problem or proposal, in a clear situation?"),
         ("specific", "Swap the subject for another: does it become false?"),
         ("grounded", "A source one can open, or reasoning one can check?"),
         ("useful", "Would one do something differently because of it?"))
CODES = {"new": "DUP", "precise": "VAGUE", "specific": "GENERIC", "grounded": "UNGROUNDED",
         "useful": "USELESS"}

# No "assessed" here: an entry backed by reasoning alone is probable at best.
CHECK_STATUSES = {"confirmed", "absent-confirmed", "consistent", "unverified", "refuted"}
RELIABILITY = {"confirmed": 1.0, "absent-confirmed": 1.0, "assessed": 1.0,
               "consistent": 0.5, "refuted": 0.0, "assessed-no": 0.0}
UNVERIFIED_WEIGHT = 0.25
# How an idea was established, and whether others recognise it. Two different
# questions from "is it true": a popular idea can be false.
HOW = ("seen", "tested", "source", "reasoned")
KNOWN = ("reference", "common", "rare", "unknown")
SHOWS_SIZE, KNOWN_SIZE = 160, 90
# An entry is a card read in about 15 seconds: characters asked for each field.
# A field up to SLACK longer passes, so a batch is not redone for three letters.
CARD = {"family": 24, "label": 60, "why": 160, "change": 90}
SLACK = 1.25

LEFT_RE = re.compile(r"^[\s>*_-]*Missing[*_]*:[*_]*\s*(.+?)\s*$", re.MULTILINE | re.IGNORECASE)
LIST_RE = re.compile(r"^[\s>*_-]*List read[*_]*:[*_]*\s*(\d+)\s*/\s*(\d+)", re.MULTILINE | re.IGNORECASE)
SEEN_RE = re.compile(r"^[\s>*_-]*Seen[*_]*:", re.MULTILINE | re.IGNORECASE)
FILES_RE = re.compile(r"^[\s>*_-]*Files read[*_]*:[*_]*\s*(.*?)\s*$", re.MULTILINE | re.IGNORECASE)
TITLE_RE = re.compile(r"^##\s+(C\d+\.\d+)[ \t]*(.*?)\s*$", re.MULTILINE)
FIELD_RE = re.compile(r"^[ \t]*[-*][ \t]*\**(Category|Idea|Change|Where|Grounds|Detail)\**:\**[ \t]*",
                      re.MULTILINE | re.IGNORECASE)
FIELDS = {"category": "family", "idea": "why", "change": "change", "where": "location",
          "grounds": "grounds", "detail": "item"}
ZERO_RE = re.compile(r"ZERO\s+ITEMS", re.IGNORECASE)


# --- score -----------------------------------------------------------------


def status_of(item: Dict[str, Any]) -> str:
    return (item.get("verification") or {}).get("status", "not verified")


def quality(item: Dict[str, Any]) -> float:
    if item["state"] != "kept":
        return 0.0
    return int(item.get("priority") or 0) * RELIABILITY.get(status_of(item), UNVERIFIED_WEIGHT)


def proof(state: Dict[str, Any]) -> Dict[str, int]:
    """How many of the entries found by this run stand at each level of proof."""
    weights = [RELIABILITY.get(status_of(i), UNVERIFIED_WEIGHT)
               for i in state["items"] if valid(i) and i["round"]]
    return {"verified": weights.count(1), "probable": weights.count(0.5),
            "not verified": weights.count(UNVERIFIED_WEIGHT)}


def valid(item: Dict[str, Any]) -> bool:
    """Kept and not refuted since."""
    return item["state"] == "kept" and RELIABILITY.get(status_of(item), 1) > 0


def criteria(given: List[str]) -> List[List[str]]:
    """The criteria of a run from 'name | question' options, or the default ones."""
    chosen = [[part.strip() for part in spec.partition("|")[::2]] for spec in given]
    if any(not name or not question for name, question in chosen):
        raise ValueError("--criterion is 'name | yes/no question'")
    out = [list(NEW)] + [c for c in chosen or map(list, IDEAS) if c[0].lower() != "new"]
    if len({name.lower() for name, _ in out}) != len(out):
        raise ValueError("criterion names must be distinct")
    return out


def decide(state: Dict[str, Any], check: Dict[str, Any]) -> str:
    """KEEP, or the code of the first criterion answered no."""
    for name, _ in state["grid"]["criteria"]:
        if check["criteria"][name] is not True:
            return CODES.get(name, name.upper())
    return "KEEP"


def size_problem(entry: Dict[str, Any]) -> Optional[str]:
    """Which field of a card is missing or too long, or None."""
    for key, size in CARD.items():
        text = str(entry.get(key) or "")
        if not text.strip() and key != "change":  # a plain list of things changes nothing
            return f"{key} is empty"
        if len(text) > size * SLACK:
            return f"{key} has {len(text)} characters: rewrite it in {size}"
    return None


def recognition(check: Dict[str, Any]) -> List[str]:
    """[level, by whom] from 'reference: ISO 5807'."""
    level, _, who = str(check.get("recognised") or "").partition(":")
    return [level.strip().lower(), who.strip()]


def proof_problem(check: Dict[str, Any]) -> Optional[str]:
    """Why the proof of a kept entry does not stand, or None. A page that
    holds the name of a thing proves that the name exists, nothing more."""
    how, shows = check.get("how"), str(check.get("shows") or "").strip()
    level, who = recognition(check)
    sure = check["status"] in ("confirmed", "absent-confirmed")
    if how not in HOW:
        return f"how must be one of {', '.join(HOW)}"
    if not shows:
        return "shows is empty: say what the proof establishes about the idea, not where it is"
    if len(shows) > SHOWS_SIZE * SLACK:
        return f"shows has {len(shows)} characters: rewrite it in {SHOWS_SIZE}"
    if level not in KNOWN or (level in ("reference", "common") and not who):
        return "recognised must be 'reference: by whom', 'common: where', 'rare' or 'unknown'"
    if len(who) > KNOWN_SIZE * SLACK:
        return f"recognised has {len(who)} characters: rewrite it in {KNOWN_SIZE}"
    if sure and how == "reasoned":
        return "reasoning alone is consistent, not confirmed: test it, or find where it is stated"
    if sure and how == "source" and level not in ("reference", "common"):
        return "a source nobody recognises is consistent, not confirmed"
    return None


def name_key(name: str) -> str:
    """A name without case, accents, spaces or punctuation."""
    plain = unicodedata.normalize("NFKD", name.casefold())
    return "".join(c for c in plain if c.isalnum())


def same_name(state: Dict[str, Any], checks: List[Dict[str, Any]]) -> Optional[str]:
    """Two kept entries with the very same name, or None. Whether two names
    are one thing is the checker's call; the same name twice never is."""
    seen = {name_key(i["label"]): i["id"] for i in state["items"]
            if i["state"] == "kept" or i.get("code") == "USER"}
    for check in checks:
        key = name_key(check["label"])
        if key and key in seen:
            return (f"{check['candidate']}: {seen[key]} already has the name \"{check['label']}\". Answer "
                    f"new: false with `of`, or give a `label` that shows the difference")
        seen[key] = check["candidate"]
    return None


def shape_problem(state: Dict[str, Any], check: Dict[str, Any]) -> Optional[str]:
    """Why a check cannot be used, or None."""
    names = [name for name, _ in state["grid"]["criteria"]]
    answers = check.get("criteria")
    if not isinstance(answers, dict) or any(
            not isinstance(answers.get(name), bool) for name in names):
        return "criteria must answer true or false to " + ", ".join(names)
    if decide(state, check) != "KEEP":
        return None if str(check.get("reason") or "").strip() else "a rejected entry needs a reason"
    problem = size_problem(check)
    if problem:
        return problem
    if state["items"] and not str(check.get("closest") or "").strip():
        return "closest is empty: name the nearest entry of the list and the difference"
    if check.get("value") not in (1, 2, 3):
        return "value must be 1, 2 or 3 (0 is a rejection)"
    if check.get("status") not in CHECK_STATUSES:
        return f"status must be one of {sorted(CHECK_STATUSES)}"
    if check["status"] not in ("unverified", "consistent") and \
            not str(check.get("evidence") or "").strip():
        return f"status {check['status']} needs evidence with a locator"
    return None if check["status"] == "unverified" else proof_problem(check)


# --- the candidates file ---------------------------------------------------


def _fields(block: str) -> Dict[str, str]:
    marks = list(FIELD_RE.finditer(block))
    ends = [m.start() for m in marks[1:]] + [len(block)]
    return {FIELDS[m.group(1).lower()]: block[m.end():end].strip() for m, end in zip(marks, ends)}


def parse_draw(text: str, files: List[str]) -> Dict[str, Any]:
    """The entries, what the agent read and what it says is still missing."""
    heads = list(TITLE_RE.finditer(text))
    ends = [h.start() for h in heads[1:]] + [len(text)]
    entries = [dict(_fields(text[h.end():end]), id=h.group(1), label=h.group(2))
               for h, end in zip(heads, ends)]
    named = FILES_RE.search(text)
    names = [n.strip(" `*") for n in re.split(r"[;,]", named.group(1))] if named else []
    left, read = LEFT_RE.search(text), LIST_RE.search(text)
    return {"entries": entries, "seen": bool(SEEN_RE.search(text[:heads[0].start()] if heads else text)),
            "zero": bool(ZERO_RE.search(text)),
            "missing": left.group(1)[:80] if left else "",
            "list_read": tuple(int(n) for n in read.groups()) if read else None,
            "files": [f for f in files if f in names]}


def family_problem(state: Dict[str, Any], wanted: List[str]) -> Optional[str]:
    """Too many categories, or None. Those of the list can always be reused."""
    listed = [f["name"] for f in families(state)]
    known = {name.strip().casefold() for name in listed}
    new = list(dict.fromkeys(w.strip() for w in wanted if w.strip().casefold() not in known))
    room = max(0, (MAX_FAMILIES if listed else FIRST_FAMILIES) - len(listed))
    if len({n.casefold() for n in new}) <= room:
        return None
    return (f"{len(new)} new categories ({', '.join(new)}) and room for {room}: group the entries "
            "in broader categories" + (f", or reuse: {', '.join(listed)}" if listed else ""))


def draw_problem(state: Dict[str, Any], rnd: str, draw: Dict[str, Any]) -> Optional[str]:
    """Why the agent must correct its file, or None. Every faulty entry is
    named at once, so that one correction is enough."""
    blind = bool(state["grid"].get("witness_due"))
    entries, cells = draw["entries"], witness_cells(state) if blind else cells_missing(state)
    ids = [e["id"] for e in entries]
    read = draw["list_read"]
    if blind and (read is not None or draw["seen"]):
        return "this witness saw what was found, its answer measures nothing: start a fresh one"
    if not blind and (read is None or read[0] < read[1]):
        return ("`List read: <lines>/<lines>` must show that exclusions.md was read whole, got "
                + (f"{read[0]}/{read[1]}" if read else "no such line"))
    if not entries:
        return None if draw["zero"] else ("no `## CNN.n` header and no ZERO ITEMS line: "
                                          "the file is malformed")
    if len(entries) > cells:
        return f"{len(entries)} entries: the agent must stop at {cells}"
    if len(set(ids)) != len(ids) or any(
            not c.startswith((f"C{rnd}.", f"C{int(rnd)}.")) for c in ids):
        return f"entry ids must be distinct and start with C{rnd}."
    faults = [f"{e['id']}: {size_problem(e)}" for e in entries if size_problem(e)]
    if blind:  # it cannot know the categories: the checker files what is new
        return "; ".join(faults) or None
    return "; ".join(faults) or family_problem(state, [e["family"] for e in entries])


# --- rounds ----------------------------------------------------------------


def open_round(state: Dict[str, Any]) -> None:
    rounds = state["grid"]["rounds"]
    rounds.append({"n": len(rounds) + 1, "draws": [], "closed": False, "missing": ""})


def brought(state: Dict[str, Any], entry: Dict[str, Any]) -> int:
    """New cells a round added."""
    return sum(1 for i in state["items"] if i["round"] in entry["draws"] and valid(i))


def cells_missing(state: Dict[str, Any]) -> int:
    """Cells the current round still has to bring."""
    grid = state["grid"]
    return max(0, grid["cells"] - brought(state, grid["rounds"][-1]))


def after_draw(state: Dict[str, Any], rnd: str, added: int, missing: str) -> Dict[str, Any]:
    """Count a draw in its round. The round closes when it is full, when an
    agent finds nothing new, or after MAX_DRAWS agents: a short round is a
    fact to show, never a gap to pad. The next round opens at once."""
    grid = state["grid"]
    current = grid["rounds"][-1]
    current["draws"].append(rnd)
    current["missing"] = missing
    current["closed"] = (not cells_missing(state) or not added
                         or len(current["draws"]) >= MAX_DRAWS)
    if current["closed"]:
        grid["witness_due"] = worth_a_witness(state, added)
        if not grid["witness_due"] and current["n"] < grid["planned"]:
            open_round(state)
    return current


# --- the size of the bag ---------------------------------------------------


def on_list(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The entries a witness may find again: those of the run and of the
    list the user gave. What the framing tells every agent is left out."""
    return [i for i in state["items"] if i["angle"] and valid(i)]


def witness_cells(state: Dict[str, Any]) -> int:
    return max(WITNESS_CELLS, state["grid"]["cells"])


def coverage(state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The last measure, or None. Witnesses that followed one another without
    a round in between measured the same list: they are counted together."""
    taken = state["grid"].get("witnesses") or []
    if not taken:
        return None
    same = [w for w in taken if w["after"] == taken[-1]["after"] and w["again"] + w["new"]]
    again, seen = sum(w["again"] for w in same), sum(w["again"] + w["new"] for w in same)
    if not seen:
        return None
    found = len(on_list(state))
    # Chapman's estimate. A floor: agents think of the same well-known things
    # first, so the list looks more complete than it is. Nothing found again:
    # the bag is large, and nothing says how large.
    bag = round((same[0]["listed"] + 1) * (seen + 1) / (again + 1) - 1) if again else None
    return {"after_round": taken[-1]["after"], "witnesses": len(same), "again": again,
            "brought": seen, "percent": int(100 * again / seen),
            "bag_at_least": bag and max(bag, found)}


def worth_a_witness(state: Dict[str, Any], added: int) -> bool:
    """Whether to measure after the round that just closed. The size of the
    bag decides: not before the list should have reached the target."""
    grid = state["grid"]
    if not grid.get("target"):
        return False
    done, taken = grid["rounds"][-1]["n"], grid.get("witnesses") or []
    if done >= grid["planned"] or not added:
        return True
    if not taken:
        return done >= FIRST_WITNESS
    bag = (coverage(state) or {}).get("bag_at_least")
    return bool(done - taken[-1]["after"] >= WITNESS_EVERY
                or bag and 100 * len(on_list(state)) >= grid["target"] * bag)


def after_witness(state: Dict[str, Any], rnd: str, again: int, new: int) -> None:
    """Count a witness, then ask for another one, open a round, or neither.
    One witness at the target may be luck: a second one confirms it."""
    grid = state["grid"]
    done = grid["rounds"][-1]["n"]
    grid.setdefault("witnesses", []).append(
        {"draw": rnd, "after": done, "again": again, "new": new,
         "listed": len(on_list(state)) - new})
    measure = coverage(state)
    at_target = bool(measure) and measure["percent"] >= grid["target"] and not unread_files(state)
    grid["witness_due"] = at_target and measure["witnesses"] < 2
    if not at_target and done < grid["planned"]:
        open_round(state)


def reached(state: Dict[str, Any]) -> bool:
    """The target, shown by two witnesses since the last round. An object with
    files nobody read is not covered, whatever the witnesses say."""
    measure, grid = coverage(state), state["grid"]
    return bool(grid.get("target") and measure and measure["witnesses"] > 1
                and measure["percent"] >= grid["target"]
                and measure["after_round"] == sum(r["closed"] for r in grid["rounds"])
                and not unread_files(state))


def coverage_words(state: Dict[str, Any]) -> str:
    """The measure in one or two sentences, or nothing."""
    measure = coverage(state)
    if not measure:
        return ""
    bag = measure["bag_at_least"]
    return (f"Coverage: {measure['percent']}%, {measure['again']} of the {measure['brought']} entries "
            "brought by an agent that had not seen the list were already on it. "
            + (f"The bag holds at least about {bag}." if bag else "The bag is much larger than the list."))


def new_from_witnesses(state: Dict[str, Any]) -> int:
    draws = {w["draw"] for w in state["grid"].get("witnesses") or []}
    return sum(1 for i in state["items"] if i["round"] in draws and valid(i))


def new_per_round(state: Dict[str, Any]) -> List[int]:
    return [brought(state, r) for r in state["grid"]["rounds"] if r["draws"]]


def yields(state: Dict[str, Any]) -> str:
    return ", ".join(str(n) for n in new_per_round(state)) or "none"


def readable_files(state: Dict[str, Any]) -> List[str]:
    return [e["file"] for e in state.get("snapshot") or [] if e.get("lines")]


def unread_files(state: Dict[str, Any]) -> List[str]:
    seen = set(state["grid"]["files_read"])
    return [f for f in readable_files(state) if f not in seen]


def stop_reason(state: Dict[str, Any]) -> str:
    """The stop to record when the run ends now. Rounds that were still
    bringing cells prove that there is more to find."""
    counts, planned = new_per_round(state), state["grid"]["planned"]
    if reached(state):
        return f"target ({coverage(state)['percent']}% covered, {state['grid']['target']}% asked)"
    if not counts or counts[-1]:
        return f"budget ({len(counts)} of {planned} rounds)"
    if unread_files(state):
        return "incomplete (files not read)"
    return "saturation (the last round found nothing new)"


def schedule(state: Dict[str, Any], rnd: str) -> Dict[str, Any]:
    """The next draw, or `rounds-done`."""
    grid = state["grid"]
    current = grid["rounds"][-1]
    if grid.get("witness_due"):
        return {"action": "witness", "round": rnd, "after_round": current["n"],
                "cells": witness_cells(state)}
    if current["closed"]:
        return {"action": "rounds-done"}
    action = {"action": "draw", "round": rnd, "grid_round": f"{current['n']} of {grid['planned']}",
              "cells": cells_missing(state)}
    if grid["wanted"]:
        action["want"] = grid["wanted"][0]
    if unread_files(state):
        action["files_never_read"] = len(unread_files(state))
    return action


# --- views -----------------------------------------------------------------

MARK = {"confirmed": "#", "absent-confirmed": "#", "assessed": "#", "consistent": "+",
        "refuted": "x", "assessed-no": "x"}


def families(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Categories in the order they appeared, each with its kept entries."""
    out = []
    for angle in state["investigations"][0]["angles"]:
        items = [i for i in state["items"] if i["state"] == "kept" and i["angle"] == angle["id"]]
        if items:
            out.append({"name": angle["name"], "items": items})
    return out


def names(state: Dict[str, Any]) -> str:
    """Everything found, one line each, in the order it was found."""
    family = {i["id"]: f["name"] for f in families(state) for i in f["items"] if valid(i)}
    rows = [(i["label"], family[i["id"]]) for i in state["items"] if i["id"] in family]
    return "".join(f"{n:03d}. {label} — [{name}]\n" for n, (label, name) in enumerate(rows, 1))


LINE_RE = re.compile(r"^\s*(?:\d+[.)]|[-*])?\s*(.+?)\s*(?:(?:—|–|-)\s*\[(.+)\]|\|\s*(.+?))?\s*$")


def read_names(text: str) -> List[List[str]]:
    """[name, category] for each line of a list the user already has."""
    found = [LINE_RE.match(line).groups() for line in text.splitlines() if line.strip()]
    return [[name, first or second or ""] for name, first, second in found]


def summary(state: Dict[str, Any]) -> Dict[str, Any]:
    grid, files = state["grid"], readable_files(state)
    drawn = [r for r in grid["rounds"] if r["draws"]]
    measure = coverage(state)
    return {**({"target": f"{grid['target']}%"} if grid.get("target") else {}),
            **({"coverage": measure, "new_from_witnesses": new_from_witnesses(state)} if measure else {}),
            "rounds": f"{sum(r['closed'] for r in drawn)} of {grid['planned']}",
            "cells_per_round": grid["cells"],
            "cells": sum(valid(i) for f in families(state) for i in f["items"]),
            "new_per_round": yields(state),
            "last_agent_says_missing": drawn[-1]["missing"] if drawn else "",
            "categories": {f["name"]: len(f["items"]) for f in families(state)},
            "proof": proof(state),
            "quality": round(sum(quality(i) for i in state["items"]), 2),
            "files_read": f"{len(files) - len(unread_files(state))}/{len(files)}",
            "files_not_read": unread_files(state)}


def last_words(state: Dict[str, Any]) -> str:
    """The figures of the final message, so that nobody has to count."""
    levels = ", ".join(f"{n} {name}" for name, n in proof(state).items() if n)
    extra, target = new_from_witnesses(state), state["grid"].get("target")
    end = "This is not everything: the run stopped where it was asked to."
    if target:
        end = (f"The target of {target}% was {'reached' if reached(state) else 'NOT reached'}. "
               "The real coverage is probably lower: agents share the same blind spots.")
    return " ".join(filter(None, (
        f"{sum(new_per_round(state)) + extra} new entries, by round: {yields(state)}"
        + (f", and {extra} from the measures." if extra else "."),
        f"Proof: {levels or 'none'}.", coverage_words(state), end)))


def render_text(state: Dict[str, Any]) -> str:
    """The heatmap for a plain terminal."""
    out = [f"Rounds {summary(state)['rounds']}, new cells per round: {yields(state)}"]
    out += filter(None, [coverage_words(state)])
    for family in families(state):
        marks = "".join(MARK.get(status_of(i), ".") for i in family["items"])
        out.append(f"  {family['name'][:28]:28} {marks}  {len(family['items'])}")
    out.append("# verified   + probable   . not verified   x refuted")
    return "\n".join(out)
