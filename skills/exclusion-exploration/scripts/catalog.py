"""The catalogue of a finished grid run: one card per entry, under the heatmap.

The cards are made from what the run already holds, so they cost nothing.
Drawings are optional: illustrator agents write them after the last round, and
this module checks each one before it reaches the page. A drawing is untrusted
text: only plain SVG shapes pass, and the page shows it as an image, where no
script runs and no file or address is loaded.
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple

import grid

SVG = "http://www.w3.org/2000/svg"
VIEW_BOX = "0 0 320 200"
MAX_SVG = 6000   # characters
BATCH = 15       # drawings one agent makes
MAX_TRIES = 2    # a drawing refused twice is given up: the card stays without it
SHAPES = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text"}
TAGS = SHAPES | {"svg", "g", "tspan", "defs", "marker", "clipPath", "linearGradient",
                 "radialGradient", "stop"}
ATTRS = set("""id viewBox x y x1 y1 x2 y2 dx dy cx cy r rx ry fx fy width height d points
transform fill fill-opacity fill-rule stroke stroke-width stroke-opacity stroke-dasharray
stroke-linecap stroke-linejoin opacity font-size font-weight font-style font-family text-anchor
dominant-baseline letter-spacing textLength offset stop-color stop-opacity gradientUnits
gradientTransform markerWidth markerHeight refX refY orient markerUnits marker-start marker-mid
marker-end clip-path clipPathUnits clip-rule preserveAspectRatio""".split())
LOCAL_URL = re.compile(r"url\(#[\w.-]+\)")
ENTRY_RE = re.compile(r"^##\s+([KU]\d+(?:\.\d+)?)\b(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL)
SVG_RE = re.compile(r"<svg\b.*?</svg>", re.DOTALL)
REF_RE = re.compile(r"\b([CKU]\d+(?:\.\d+)?)\b")


# --- drawings --------------------------------------------------------------


def clean_svg(text: str) -> str:
    """The drawing, rebuilt from allowed shapes only. ValueError says why not."""
    if len(text) > MAX_SVG:
        raise ValueError(f"{len(text)} characters, {MAX_SVG} at most")
    if "<!" in text or "<?" in text:
        raise ValueError("no comment, doctype, entity or CDATA")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as err:
        raise ValueError(f"not well-formed: {err}") from None
    shapes = 0
    for node in root.iter():
        name = node.tag[len(SVG) + 2:] if node.tag.startswith(f"{{{SVG}}}") else node.tag
        if name not in TAGS:
            raise ValueError(f"<{name}> is not allowed")
        shapes += name in SHAPES
        for key, value in node.attrib.items():
            if key not in ATTRS:
                raise ValueError(f"attribute {key} is not allowed")
            if "NaN" in value or "undefined" in value:
                raise ValueError(f"{key} holds {value[:30]!r}")
            if "url(" in LOCAL_URL.sub("", value) or ":" in value:
                raise ValueError(f"{key} may only point inside the drawing")
        node.tag = f"{{{SVG}}}{name}"
    if root.tag != f"{{{SVG}}}svg" or root.get("viewBox") != VIEW_BOX:
        raise ValueError(f'the root must be <svg viewBox="{VIEW_BOX}">')
    if not shapes:
        raise ValueError("nothing is drawn")
    root.attrib = {"viewBox": VIEW_BOX, "font-family": "system-ui, sans-serif"}
    ET.register_namespace("", SVG)
    return ET.tostring(root, encoding="unicode")


def _drawings(state: Dict[str, Any]) -> Dict[str, Any]:
    return state["grid"].setdefault("drawings", {})


def due(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Entries still to draw, best first, within the number asked for."""
    seen = _drawings(state)
    left = state["grid"].get("draw", 0) - sum(d["ok"] for d in seen.values())
    todo = [i for i in state["items"] if i["angle"] and grid.valid(i)
            and not seen.get(i["id"], {}).get("ok")
            and seen.get(i["id"], {}).get("tries", 0) < MAX_TRIES]
    return sorted(todo, key=grid.quality, reverse=True)[:max(0, left)]


def batches(state: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """The due entries, by file name: one agent each, in parallel."""
    todo, done = due(state), state["grid"].get("draw_batches", 0)
    return {f"D{done + n + 1:02d}": todo[k:k + BATCH]
            for n, k in enumerate(range(0, len(todo), BATCH))}


def todo_text(state: Dict[str, Any], items: List[Dict[str, Any]]) -> str:
    """What an illustrator needs to know, and nothing else."""
    family = {i["id"]: f["name"] for f in grid.families(state) for i in f["items"]}
    lines = [f"# To draw — {state.get('title') or state['investigations'][0]['question']}", ""]
    for item in items:
        lines += [f"## {item['id']} {item['label']}", f"- Category: {family.get(item['id'], '')}"]
        lines += [f"- {k}: {v}" for k, v in (("What it is", item.get("why")),
                                             ("Detail", item.get("text"))) if v]
        refused = _drawings(state).get(item["id"], {}).get("why")
        lines += [f"- REFUSED BEFORE: {refused}"] if refused else []
        lines.append("")
    return "\n".join(lines)


def take(state: Dict[str, Any], texts: Dict[str, str]) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Check the drawings of the due batches: ({id: svg}, {id: why refused})."""
    seen, good, refused = _drawings(state), {}, {}
    plan = batches(state)
    for name, items in plan.items():
        found = {i: SVG_RE.findall(body) for i, body in ENTRY_RE.findall(texts.get(name, ""))}
        for item in items:
            drawn = found.get(item["id"]) or []
            entry = seen.setdefault(item["id"], {"ok": False, "tries": 0})
            entry["tries"] += 1
            try:
                if len(drawn) != 1:
                    raise ValueError(f"{len(drawn)} drawings under its header, 1 expected")
                good[item["id"]] = clean_svg(drawn[0])
                entry.update(ok=True, why="")
            except ValueError as err:
                refused[item["id"]] = entry["why"] = str(err)
    state["grid"]["draw_batches"] = state["grid"].get("draw_batches", 0) + len(plan)
    return good, refused


def path_of(run_dir: str, item_id: str) -> str:
    return os.path.join(run_dir, "drawings", f"{item_id}.svg")


# --- cards -----------------------------------------------------------------


# "U12: the difference", and the other ways a checker writes it.
NEAR_RE = re.compile(r"\W*([A-Z]+\d+(?:\.\d+)?)(?![\w.])[`*\s]*(?:\([^)]*\))?[\s:;,—–-]+(\S.*)", re.DOTALL)


def _closest(item: Dict[str, Any], names: Dict[str, str]) -> List[str]:
    """[the nearest entry, what differs], with names in place of ids."""
    match = NEAR_RE.match(str(item.get("closest") or ""))
    name = names.get(match.group(1)) if match else None
    if not name:
        return []
    return [name, REF_RE.sub(lambda m: names.get(m.group(1), m.group(1)), match.group(2).strip())]


def cards(state: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """What a card says beyond its cell on the heatmap, by entry id."""
    rows = [i for i in state["items"] if i["angle"] and grid.valid(i)]
    names = {i["origin"]: i["label"] for i in rows if str(i.get("origin", "")).startswith("C")}
    names.update({i["id"]: i["label"] for i in rows})
    seen, out = state["grid"].get("drawings", {}), {}
    for n, item in enumerate(rows, 1):
        out[item["id"]] = card = {"n": n, "q": grid.quality(item), "near": _closest(item, names)}
        if seen.get(item["id"], {}).get("ok"):
            try:
                with open(path_of(state["run_dir"], item["id"]), encoding="utf-8") as handle:
                    card["svg"] = clean_svg(handle.read())
            except (OSError, ValueError):
                pass  # the file is gone or was edited: the card stays without it
    return out


def notes(state: Dict[str, Any]) -> Dict[str, List[List[str]]]:
    """What the reader may ask about: what was set aside, and not read."""
    out = [[i["label"], i.get("reason", "")] for i in state["items"]
           if i["state"] != "kept" and i.get("code") and i["code"] != "USER"]
    out += [[i["label"], i["verification"].get("shows", "")] for i in state["items"]
            if i["state"] == "kept" and not grid.valid(i)]  # refuted: say what showed it
    return {"out": out,
            "unread": [[s["source"], s.get("detail", "")] for s in state["sources"]
                       if not s.get("resolved")]}
