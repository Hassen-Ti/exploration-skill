"""The heatmap of a grid run: one row per category, one small square per entry,
one hue whose intensity says how far the entry is proven. It has no fixed
frame: every round adds squares, and new categories add rows.

`live` is grid.html, rewritten at every step: the heatmap, who is working and
what each round brought. `final` is report.html: the same heatmap, and the
entry of the selected cell beside it. Both are one self-contained page.
"""

from __future__ import annotations

import html
import json
import re
from typing import Any, Dict, Optional

import grid

SECTION_RE = re.compile(r"^#* ?\**(QUESTION|VERDICT|KEY FINDINGS|RULED OUT|TO SETTLE|"
                        r"ASSUMED GOAL AND LIMITS|IDEA \(FINAL VERSION\)|WHAT WAS ADDED|"
                        r"DECISIONS FOR YOU|REJECTED|REMAINING BLIND SPOTS|COVERAGE|ACTION|ANNEX)"
                        r"\b[^\n]*$", re.MULTILINE)
CITED_RE = re.compile(r"\b[KU]\d[\d.]*\d\b|\b[KU]\d\b")

TEXT = {
    "en": {"live": "Round {r} of {p}: {n} ideas so far", "sum": "{r} rounds: {n} ideas, {v} verified",
           "pick": "Select a square to read the idea.",
           "v3": "Verified", "v2": "Probable", "v0": "Not verified", "bl": "Refuted",
           "on": "Being checked", "nw": "Added last",
           "why": "What it is", "change": "What to do", "proof": "Proof", "more": "Full detail",
           "first": "Do this first:", "final": "The idea, completed",
           "now": "Working now", "list": "Exclusion list", "ideas": "{n} ideas", "round": "Round {r}",
           "Orchestrator": "Orchestrator", "gives": "gives the list of what is already found",
           "Agent": "Agent", "looks": "says what is missing: {n} new ideas wanted",
           "Checker": "Checker", "checks": "compares {n} ideas with the list",
           "budget": "There is probably more to find.",
           "incomplete": "A source could not be read: something may be missing.",
           "failed": "Incomplete: the run failed before the end.",
           "interrupted": "Incomplete: the run was interrupted."},
    "fr": {"live": "Tour {r} sur {p} : {n} idées pour l’instant",
           "sum": "{r} tours : {n} idées, dont {v} vérifiées",
           "pick": "Touche une case pour lire l’idée.",
           "v3": "Vérifiée", "v2": "Probable", "v0": "Pas vérifiée", "bl": "Réfutée",
           "on": "En cours de contrôle", "nw": "Dernier ajout",
           "why": "Ce que c’est", "change": "Quoi faire", "proof": "Preuve", "more": "Détail complet",
           "first": "À faire en premier :", "final": "L’idée complétée",
           "now": "Au travail maintenant", "list": "Liste d’exclusion", "ideas": "{n} idées",
           "round": "Tour {r}",
           "Orchestrator": "Orchestrateur", "gives": "donne la liste de ce qui est déjà trouvé",
           "Agent": "Agent", "looks": "dit ce qui manque : {n} idées nouvelles à trouver",
           "Checker": "Contrôle", "checks": "compare {n} idées à la liste",
           "budget": "Il en reste probablement à trouver.",
           "incomplete": "Une source n’a pas pu être lue : il peut manquer des idées.",
           "failed": "Incomplet : l’exploration a échoué avant la fin.",
           "interrupted": "Incomplet : l’exploration a été interrompue."},
}


def kind(item: Dict[str, Any]) -> str:
    """The colour of a cell: how far the idea is proven."""
    weight = grid.RELIABILITY.get(grid.status_of(item), grid.UNVERIFIED_WEIGHT)
    return "v3" if weight == 1 else "v2" if weight == 0.5 else "bl" if weight == 0 else "v0"


def _cell(item: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": item["id"], "title": item["label"], "kind": kind(item),
            "why": item.get("why", ""), "change": item.get("change", ""),
            "proof": (item.get("verification") or {}).get("evidence") or item["location"],
            "detail": item.get("text", "")}


def heatmap(state: Dict[str, Any]) -> Dict[str, Any]:
    """Categories and their cells, in the order they were found."""
    language = str(state.get("language") or "en")[:2].lower()
    size = state["grid"]
    turn = {rnd: r["n"] for r in size["rounds"] for rnd in r["draws"]}
    rows = [{"name": f["name"], "cells": [dict(_cell(i), turn=turn.get(i["round"], 0))
                                          for i in f["items"]]} for f in grid.families(state)]
    return {"question": state.get("title") or state["investigations"][0]["question"],
            "rows": rows, "new": grid.new_per_round(state), "planned": size["planned"],
            "turn": size["rounds"][-1]["n"], "now": size.get("now"),
            "agent": state["counters"]["total_rounds"] + 1,
            "lang": language if language in TEXT else "en", "text": TEXT.get(language, TEXT["en"])}


def report(state: Dict[str, Any], body: str) -> Dict[str, Any]:
    """What the writer adds above the heatmap, and the idea to open first:
    the best one, and among equals the one the report cites first."""
    chunks = SECTION_RE.split(body)
    part = {name: chunk.strip() for name, chunk in zip(chunks[1::2], chunks[2::2])}
    token = re.match(r"\[(\w+)\]", part.get("VERDICT", ""))
    plain = {k: re.sub(r"\s*\[(?:[KUX]\d[\d.]*(?:,\s*)?)+\]|^\[\w+\]\s*", "", part.get(k, ""))
             for k in ("VERDICT", "ACTION")}  # ids and codes are for the audit, not the reader
    cited = CITED_RE.findall(" ".join(part.get(k, "") for k in (
        "ACTION", "VERDICT", "KEY FINDINGS", "WHAT WAS ADDED")))
    ideas = sorted((i for i in state["items"] if grid.valid(i)), key=lambda i: (
        -grid.quality(i), cited.index(i["id"]) if i["id"] in cited else len(cited)))
    return {"verdict": plain["VERDICT"], "action": plain["ACTION"],
            "notice": token.group(1) if token else "", "best": ideas[0]["id"] if ideas else "",
            "final": part.get("IDEA (FINAL VERSION)", "")}


def render(state: Dict[str, Any], body: Optional[str] = None) -> str:
    """The live page, or the final one when the body of the report is given.
    Ideas are untrusted: they travel as JSON with `<` escaped and are shown
    through textContent only."""
    data = heatmap(state)
    if body is not None:
        data.update(report=report(state, body), now=None)
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") \
        .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    refresh = '<meta http-equiv="refresh" content="5">' if data["now"] else ""
    return (PAGE.replace("@@REFRESH@@", refresh).replace("@@LANG@@", data["lang"])
            .replace("@@TITLE@@", html.escape(data["question"][:80])).replace("@@DATA@@", blob))


PAGE = """<!DOCTYPE html>
<html lang="@@LANG@@"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
@@REFRESH@@
<title>@@TITLE@@</title>
<style>
:root{color-scheme:dark;--sea:#0a2540;--line:#456a8c;--rule:#234a6c;--soft:#c9dceb;--sky:#8fd3ff;--pink:#ff5c8a}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--sea);color:#fff;font:16px/1.45 "Hanken Grotesk",Inter,system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:1080px;margin:auto;padding:clamp(24px,3.5vw,48px) max(4vw,16px)}
h1{font-weight:300;font-size:clamp(24px,3vw,32px);line-height:1.15;margin:0;max-width:34ch;text-wrap:balance}
h2{font-size:18px;line-height:1.3;margin:0 0 10px;color:var(--sky)}
p{margin:0}
.lead{color:var(--soft);max-width:64ch;margin-top:10px}
.cols{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:clamp(24px,5vw,56px);align-items:start;margin-top:28px}
#sum{font-weight:600;margin-bottom:12px}
.row{display:grid;grid-template-columns:150px minmax(0,1fr) auto;gap:0 10px;align-items:start;margin-bottom:9px}
.row b{font-weight:400;font-size:14px;line-height:var(--s);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row i{font-style:normal;font-size:14px;line-height:var(--s);color:var(--soft);font-variant-numeric:tabular-nums}
.cells{display:flex;flex-wrap:wrap;gap:4px}
.c{width:var(--s);height:var(--s);border-radius:4px;display:block;border:0;padding:0}
button{cursor:pointer;color:#fff;font:inherit}
.bl{background:#12304d;box-shadow:inset 0 0 0 2px #46688a}
.v0{background:#24527d}.v2{background:#5a9fd6}.v3{background:#cdeaff}
.on{background:var(--pink)}.nw{box-shadow:0 0 0 1.5px #fff}
button.c:hover,button.c[aria-pressed=true],button:focus-visible{outline:2px solid #fff;outline-offset:1px}
#info{color:var(--soft);margin-top:12px;font-size:15px}
.leg{display:flex;flex-wrap:wrap;gap:6px 16px;padding:0;margin:14px 0 0;list-style:none;font-size:14px;color:var(--soft)}
.leg li{display:flex;align-items:center;gap:7px}.leg .c{width:14px;height:14px;border-radius:3px}
.list{list-style:none;margin:0 0 28px;padding:0;font-size:15px}
.list li{border-top:1px solid var(--rule);padding:7px 0;color:var(--soft)}
.list b{display:block;color:#fff;font-weight:600}
.list .now{border-top:3px solid var(--pink);color:#fff}
.list .two{display:flex;justify-content:space-between;gap:12px;color:#fff}
#big{font-size:30px;font-weight:300;line-height:1.1;margin-bottom:10px}
#idea h2{color:#fff;font-size:20px;margin:0 0 2px}
#idea .st{color:var(--soft);font-size:15px;margin-bottom:14px}
#idea .list li{color:#fff;padding:9px 0}#idea .list b{color:var(--sky);font-weight:400;font-size:14px}
#idea .proof{font-size:14px;color:var(--soft)}
summary{cursor:pointer;color:var(--soft);font-size:14px}
details p{font-size:14px;color:var(--soft);margin-top:6px}
#final p{white-space:pre-line;max-width:70ch}#final{margin-top:36px}
@media(max-width:760px){.cols{grid-template-columns:minmax(0,1fr)}}
@media(max-width:480px){.row{grid-template-columns:96px minmax(0,1fr) auto;gap:0 8px}.row b{font-size:12.5px;line-height:1.25;padding-top:2px;white-space:normal}}
</style></head><body><main>
<h1 id="q"></h1><p class="lead" id="verdict" hidden></p>
<div class="cols"><section><p id="sum"></p><div id="map"></div><p id="info"></p><ul class="leg" id="leg"></ul></section><section id="side" aria-live="polite"></section></div>
<section id="final"></section></main>
<script type="application/json" id="data">@@DATA@@</script>
<script>{
const d=JSON.parse(document.getElementById('data').textContent),T=d.text,R=d.report,N=d.now,$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const fill=(s,o)=>s.replace(/\\{(\\w)\\}/g,(_,k)=>o[k]);
const all=d.rows.flatMap(r=>r.cells),good=all.filter(c=>c.kind!=='bl'),turns=d.new.length;
document.documentElement.style.setProperty('--s',all.length>60?'18px':'26px');
$('q').textContent=d.question;
if(R){$('verdict').hidden=false;$('verdict').textContent=[R.verdict,R.action&&T.first+' '+R.action].filter(Boolean).join(' ')}
const open=(c,b)=>{document.querySelectorAll('#map [aria-pressed=true]').forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed','true');
if(!R){$('info').textContent=`${c.title}. ${T[c.kind]}.`;return}
const box=el('div'),l=el('ul','list');box.id='idea';
const add=(h,x,k)=>{if(!x)return;const i=el('li'),s=el('span',k||'',x);i.append(el('b','',h),s);l.append(i)};
add(T.why,c.why||c.detail);add(T.change,c.change);add(T.proof,c.proof,'proof');
box.append(el('h2','',c.title),el('p','st',T[c.kind]),l);
if(c.detail&&c.why){const m=el('details');m.append(el('summary','',T.more),el('p','',c.detail));box.append(m)}
$('side').replaceChildren(box)};
$('sum').textContent=R?fill(T.sum,{r:turns,n:good.length,v:good.filter(c=>c.kind==='v3').length}):fill(T.live,{r:d.turn,p:d.planned,n:good.length});
const seen=new Set(),work=(N&&N.checking)||[],rows=d.rows.map(r=>({name:r.name,cells:r.cells,work:[]}));
work.forEach(([f,t])=>{let r=rows.find(r=>r.name.toLowerCase()===f.toLowerCase());if(!r)rows.push(r={name:f,cells:[],work:[]});r.work.push(t)});
rows.forEach(({name,cells,work:mine})=>{const r=el('div','row'),nm=el('b','',name),box=el('div','cells');nm.title=name;
cells.forEach(c=>{const fresh=!R&&!work.length&&c.turn===turns&&turns>1,b=el('button','c '+c.kind+(fresh?' nw':''));b.type='button';b.title=c.title;b.setAttribute('aria-label',`${c.title}. ${T[c.kind]}`);b.setAttribute('aria-pressed','false');
b.onclick=()=>{open(c,b);if(R&&innerWidth<=760)$('side').scrollIntoView({block:'nearest'})};seen.add(c.kind);if(fresh)seen.add('nw');box.append(b);if(R&&c.id===R.best)open(c,b)});
mine.forEach(t=>{const s=el('span','c on');s.title=t;seen.add('on');box.append(s)});
r.append(nm,box,el('i','',cells.length+mine.length));$('map').append(r)});
$('info').textContent=all.length?T.pick+(R&&R.notice&&T[R.notice]?' '+T[R.notice]:''):'';
$('leg').replaceChildren(...['v0','v2','v3','bl','nw','on'].filter(x=>seen.has(x)).map(x=>{const l=el('li');l.append(el('span','c '+x),T[x]);return l}));
if(R){if(R.final)$('final').append(el('h2','',T.final),el('p','',R.final))}
else{const s=$('side'),w=el('ul','list'),x=el('ul','list'),check=N&&N.role==='Checker';
if(N&&(N.role==='Agent'||check)){s.append(el('h2','',T.now));
[['Orchestrator',T.gives,0],['Agent',fill(T.looks,{n:N.cells??work.length}),!check],['Checker',fill(T.checks,{n:check?work.length:N.cells}),check]].forEach(([a,t,on])=>{const l=el('li',on?'now':'');l.append(el('b','',a==='Agent'?`${T.Agent} ${d.agent}`:T[a]),t);w.append(l)});s.append(w)}
d.new.forEach((n,i)=>{const l=el('li','two');l.append(el('span','',fill(T.round,{r:i+1})),el('span','','+'+n));x.append(l)});
const big=el('p','',fill(T.ideas,{n:all.length}));big.id='big';s.append(el('h2','',T.list),big,x)}
}</script></body></html>
"""
