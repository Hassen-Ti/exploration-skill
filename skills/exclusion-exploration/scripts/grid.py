"""Grid runs: sampling without replacement with a quality score per idea.

One draw = one fresh agent, one angle nobody took yet, at most `cells` ideas.
What was drawn never comes back: kept and rejected ideas both stay on the
exclusion list. A checker answers five yes/no criteria for each idea and this
module, not the model, turns the answers into a decision and a score:

    quality = value (1 to 3) x reliability (1, 0.5, 0.25 or 0)

An idea that fails one criterion scores 0 and is rejected. The yield of the
last draws decides when to propose stopping. ledger.py owns the state, the
file locks and the commands; this module holds the rules and the rendering.
"""

from __future__ import annotations

import html
import json
import re
from typing import Any, Dict, List, Optional, Tuple

MIN_SIZE, MAX_SIZE = 3, 10
LEVELS = {"quick": (4, 3), "standard": (10, 3)}  # angles x ideas; any other size is "custom"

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


def view(state: Dict[str, Any]) -> Dict[str, Any]:
    """Everything the page shows."""
    grid = state["grid"]
    angles = state["investigations"][0]["angles"]
    grids = []
    for entry in grid["grids"]:
        rows, loose = [], []
        for angle in (a for a in angles if a.get("grid") == entry["n"]):
            cells = [{"id": i["id"], "title": i["label"], "status": status_of(i),
                      "value": i["priority"], "quality": quality(i),
                      "change": i.get("change", ""), "location": i["location"]}
                     for i in state["items"] if i["state"] == "kept" and i["angle"] == angle["id"]]
            if angle["status"] == "filled":
                rows.append({"angle": angle["name"], "cells": cells})
            else:
                loose += cells
        grids.append({"n": entry["n"], "rows": rows, "loose": loose})
    return {"question": state["investigations"][0]["question"], "rows": grid["rows"],
            "cells": grid["cells"], "grids": grids, "now": grid.get("now"),
            "stop": state["investigations"][0]["stop"], "summary": summary(state),
            "rejected": sum(i["state"] == "rejected" for i in state["items"])}


def render_text(state: Dict[str, Any]) -> str:
    data = view(state)
    out = []
    for grid in data["grids"]:
        out.append(f"Grid {grid['n']}")
        rows = [(r["angle"], r["cells"]) for r in grid["rows"]]
        if grid["loose"]:
            rows.append(("(loose ideas)", grid["loose"]))
        for name, cells in rows:
            marks = "".join(MARK.get(c["status"], ".") for c in cells).ljust(data["cells"], "-")
            score = sum(c["quality"] for c in cells)
            out.append(f"  {name[:28]:28} {marks}  {score:g}")
    out.append("# verified   + probable   . not verified   x refuted   - empty   | quality")
    return "\n".join(out)


SECTION_RE = re.compile(r"^#* ?\**(QUESTION|VERDICT|KEY FINDINGS|RULED OUT|TO SETTLE|"
                        r"ASSUMED GOAL AND LIMITS|IDEA \(FINAL VERSION\)|WHAT WAS ADDED|"
                        r"DECISIONS FOR YOU|REJECTED|REMAINING BLIND SPOTS|COVERAGE|ACTION)\b[^\n]*$",
                        re.MULTILINE)


NOTICE = {"budget": "Stopped before running dry: there is probably more to find.",
          "incomplete": "Incomplete: something could not be read.",
          "failed": "Incomplete: the run failed before the end.",
          "interrupted": "Incomplete: the run was interrupted."}


def deliverable(state: Dict[str, Any], body: str) -> Dict[str, Any]:
    """What report.html shows above the grid: the writer's verdict and action,
    and the ideas in order of quality, straight from the ledger."""
    parts = SECTION_RE.split(body)
    text = {name: chunk.strip() for name, chunk in zip(parts[1::2], parts[2::2])}
    names = {a["id"]: a["name"] for a in state["investigations"][0]["angles"]}
    ideas = [{"id": i["id"], "title": i["label"], "status": status_of(i), "value": i["priority"],
              "quality": quality(i), "change": i.get("change", ""), "location": i["location"],
              "proof": (i.get("verification") or {}).get("evidence") or "",
              "angle": names.get(i["angle"], "")}
             for i in state["items"] if valid(i)]
    ideas.sort(key=lambda i: -i["quality"])
    token = re.match(r"\[(\w+)\]", text.get("VERDICT", ""))
    plain = {k: re.sub(r"\s*\[(?:[KUX]\d[\d.]*(?:,\s*)?)+\]|^\[\w+\]\s*", "", v)
             for k, v in text.items() if k in ("VERDICT", "ACTION")}  # ids stay on the ideas
    return {"verdict": plain.get("VERDICT", ""), "action": plain.get("ACTION", ""),
            "notice": NOTICE.get(token.group(1), "") if token else "",
            "coverage": text.get("COVERAGE", ""), "final_idea": text.get("IDEA (FINAL VERSION)", ""),
            "ideas": ideas}


def render_html(state: Dict[str, Any], body: Optional[str] = None) -> str:
    """Self-contained page, rewritten at every step and reloading itself
    while the run goes on. With the body of the report, it is the final
    deliverable instead: verdict, ideas by quality, then the grid. Ideas are untrusted text: they travel as JSON with
    `<` escaped and reach the page through textContent only."""
    data = view(state)
    if body is not None:
        data.update(report=deliverable(state, body), now=None)
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") \
        .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    refresh = '<meta http-equiv="refresh" content="5">' if data["now"] else ""
    return (PAGE.replace("@@REFRESH@@", refresh)
            .replace("@@TITLE@@", html.escape(data["question"][:80]))
            .replace("@@DATA@@", blob))


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
@@REFRESH@@
<title>Exploration grid: @@TITLE@@</title>
<style>
:root{color-scheme:dark;--sea:#0a2540;--line:#456a8c;--soft:#c9dceb;--sky:#8fd3ff;--pink:#ff5c8a}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--sea);color:#fff;font:16px/1.45 system-ui,sans-serif}
main{max-width:1080px;margin:auto;padding:clamp(20px,3.5vw,44px) max(4vw,16px)}
h1{font-weight:300;font-size:clamp(26px,4vw,38px);line-height:1.15;margin:0 0 10px;overflow-wrap:anywhere}
h2{font-size:18px;color:var(--sky);margin:0 0 10px}
p{margin:0 0 16px;color:var(--soft)}
.cols{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:clamp(24px,4vw,48px)}
.row{display:grid;gap:4px;align-items:center;margin-bottom:4px;grid-template-columns:minmax(80px,1.9fr) repeat(var(--n),minmax(0,1fr)) 40px}
.row b{font-weight:600;font-size:14px;line-height:1.2;overflow-wrap:anywhere}
.row i{font-style:normal;text-align:end;font-size:14px;color:var(--soft)}
.c{aspect-ratio:1;border:1px solid var(--line);border-radius:3px;background:none;padding:0;font:700 14px system-ui;color:#0a2540;display:grid;place-items:center}
button.c{cursor:pointer}button.c:hover,button.c:focus-visible{outline:2px solid #fff;outline-offset:1px}
.v{background:#cdeaff;border-color:#cdeaff}.p{background:#63aee6;border-color:#63aee6}
.u{background:#1c4166;border-color:#1c4166;color:#fff}
.x{color:#fff;border-color:#fff;background:repeating-linear-gradient(45deg,#0a2540 0 4px,#46688a 4px 7px)}
.w{background:var(--pink);border-color:var(--pink)}
.e{color:var(--soft);place-items:center}
.wide .c{aspect-ratio:auto;min-height:58px;padding:7px 8px;font-weight:600;font-size:13px;line-height:1.25;text-align:start;place-items:center start;overflow-wrap:anywhere}
.wide .row{align-items:stretch}.wide .row b,.wide .row i{align-self:center}
.wide .leg .c{min-height:20px;padding:0;place-items:center}
.wide .c.e{place-items:center}
.wide.done .cols{grid-template-columns:minmax(0,1fr)}
#report p{white-space:pre-line;overflow-wrap:anywhere}
#verdict{font-size:20px;color:#fff;max-width:60ch;margin-bottom:12px}#notice{border-left:3px solid var(--pink);padding-left:12px}#ideas{margin-top:0}#report h2{margin-top:28px}
#ideas{counter-reset:i;margin-bottom:12px}
#ideas li{counter-increment:i;display:grid;grid-template-columns:34px minmax(0,1fr) auto;column-gap:12px;padding:16px 0;border-top:1px solid #234a6c}
#ideas li::before{content:counter(i);grid-row:1/4;color:var(--sky);font-size:20px;font-weight:300}
#ideas h3{margin:0;font-size:17px;line-height:1.3;overflow-wrap:anywhere}
#ideas p{grid-column:2/-1;margin:4px 0 0}#cover{font-size:14px}#ideas .proof{font-size:14px}
.tag{align-self:start;font-size:13px;font-weight:600;padding:2px 9px;border-radius:3px;border:1px solid;color:#0a2540;white-space:nowrap}.tag.u{color:#fff}
#report button.more{background:none;border:1px solid var(--line);border-radius:3px;color:#fff;font:inherit;padding:8px 14px;cursor:pointer;margin-bottom:32px}
#info{min-height:70px;margin-top:14px;overflow-wrap:anywhere}
ul{list-style:none;margin:0 0 26px;padding:0}
.leg{display:flex;flex-wrap:wrap;gap:8px 16px;font-size:14px;color:var(--soft)}
.leg li{display:flex;align-items:center;gap:7px}.leg .c{width:20px;font-size:12px}
.facts li{display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-top:1px solid #234a6c;font-size:15px}
.facts span:last-child{text-align:end}
@media(max-width:760px){.cols{grid-template-columns:minmax(0,1fr)}.row{gap:3px;grid-template-columns:78px repeat(var(--n),minmax(0,1fr)) 32px}.row b{font-size:12px}.c{font-size:11px}
.wide .row{grid-template-columns:repeat(var(--n),minmax(0,1fr));margin-bottom:14px}.wide .row b{grid-column:1/-1;font-size:14px}.wide .row i{display:none}.wide .c{font-size:12px;padding:6px}}
@media print{body{background:#fff;color:#000}p,#verdict,.row i,.leg,h2,#ideas li::before{color:#222}#info,.more{display:none}}
</style></head><body><main>
<h1 id="q"></h1><p id="now"></p>
<section id="report" hidden><p id="verdict"></p><p id="notice"></p><div id="action"></div><div id="final"></div><h2>Ideas, best first</h2><ol id="ideas" style="list-style:none;padding:0"></ol><button class="more" hidden></button></section>
<div class="cols"><section><div id="grids"></div>
<p id="info" aria-live="polite">Select a cell to read the idea.</p>
<ul class="leg"><li><span class="c v"></span>Verified</li><li><span class="c p"></span>Probable</li><li><span class="c u"></span>Not verified</li><li><span class="c x">×</span>Refuted</li><li><span class="c w"></span>Being checked</li><li><span class="c e">–</span>Nothing more found</li></ul>
<p id="key">The number in a cell is the value of the idea: 1 improves a detail, 2 changes a choice, 3 avoids a serious error.</p>
</section><section><h2>Progress</h2><ul class="facts" id="facts"></ul><p id="cover"></p></section></div></main>
<script type="application/json" id="data">@@DATA@@</script>
<script>{
const d=JSON.parse(document.getElementById('data').textContent),$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const K={confirmed:['v','verified'],'absent-confirmed':['v','verified'],assessed:['v','verified'],consistent:['p','probable'],refuted:['x','refuted'],'assessed-no':['x','refuted']};
const kind=s=>K[s]||['u','not verified'],num=x=>Math.round(x*100)/100;
document.documentElement.style.setProperty('--n',d.cells);
$('q').textContent=d.question;
const n=d.now,wide=d.cells<=5,R=d.report;
if(wide){document.body.classList.add('wide');$('key').textContent='Quality, at the end of a row, is the value of each idea (1 to 3) times its reliability.'}
if(R){document.body.classList.add('done');$('report').hidden=false;$('verdict').textContent=R.verdict;$('notice').textContent=R.notice;$('notice').hidden=!R.notice;
const block=(id,h,x)=>{if(x)$(id).append(el('h2','',h),el('p','',x))};
block('final','The idea, completed',R.final_idea);block('action','What to do first',R.action);$('cover').textContent=R.coverage;$('now').hidden=true;
const more=document.querySelector('.more');
R.ideas.forEach((i,j)=>{const[k,w]=kind(i.status),l=el('li');l.hidden=j>=10;l.append(el('h3','',i.title),el('span','tag '+k,`${w}, value ${i.value}`));
if(i.change)l.append(el('p','',i.change));
l.append(el('p','proof',[i.id,i.angle,i.proof||i.location].filter(Boolean).join(' · ')));$('ideas').append(l)});
if(R.ideas.length>10){more.hidden=false;more.textContent=`Show the other ${R.ideas.length-10} ideas`;more.onclick=()=>{document.querySelectorAll('#ideas li').forEach(l=>l.hidden=false);more.hidden=true}}}
$('now').textContent=n?`${n.role} at work${n.angle?' on: '+n.angle:''}`:d.stop?`Finished: ${d.stop}`:'Waiting for your go-ahead.';
const row=(name,cells,work)=>{const r=el('div','row');r.append(el('b','',name));let q=0;
for(let i=0;i<d.cells;i++){const c=cells[i];if(!c){r.append(work&&work[i]!==undefined?cell('w',wide?work[i]:'',`${name}: ${work[i]} (being checked)`):el('span','c e',cells.length?'–':''));continue}
const[k,w]=kind(c.status);q+=c.quality;r.append(cell(k,wide?c.title:k==='x'?'×':c.value,`${name}: ${c.title}. ${w[0].toUpperCase()+w.slice(1)}, value ${c.value}, quality ${num(c.quality)}.`+(c.change?` What it changes: ${c.change}`:'')+(c.location?` (${c.location})`:'')))}
r.append(el('i','',cells.length?num(q):''));return r};
const cell=(k,x,t)=>{const b=el('button','c '+k,x);b.type='button';b.title=t;b.setAttribute('aria-label',t);b.onclick=()=>$('info').textContent=t;return b};
d.grids.forEach((g,j)=>{const last=j===d.grids.length-1,s=$('grids');s.append(el('h2','',`Grid ${g.n}`));
g.rows.forEach(r=>s.append(row(r.angle,r.cells)));
let left=d.rows-g.rows.length;
if(last&&n&&n.titles&&left>0){s.append(row(n.angle,[],n.titles));left--}
for(;left>0;left--)s.append(row(`Angle ${d.rows-left+1}`,[]));
for(let i=0;i<g.loose.length;i+=d.cells)s.append(row('Loose ideas',g.loose.slice(i,i+d.cells)))});
const m=d.summary;
[['Ideas kept',m.ideas],['Total quality',m.quality],['Ideas rejected',d.rejected],['Agents used',m.draws],['Yield of the last 5',m.yield_last_draws||'not measured yet'],['Left to find',m.remaining],['Files read',m.files_read]].forEach(([a,b])=>{if(a==='Files read'&&b.endsWith('/0'))return;const l=el('li');l.append(el('span','',a),el('span','',b));$('facts').append(l)});
}</script></body></html>
"""
