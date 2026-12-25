"""The calendar heatmap of a grid run: one square per entry, one block of ten
columns per category, blocks side by side, one hue whose intensity says how
far the entry is proven. It starts as a dim 10 x 10 calendar and fills up; the
more entries, the smaller the squares, so the whole stays in one look.

grid.html is one self-contained page: live during the run (who is working and
the exclusion list beside the heatmap), final after it (the selected entry).
"""

from __future__ import annotations

import html
import json
from typing import Any, Dict

import grid

TEXT = {
    "en": {"live": "Round {r} of {p}: {n} ideas so far", "sum": "{r} rounds: {n} ideas, {v} verified",
           "pick": "Select a square to read the idea.",
           "v3": "Verified", "v2": "Probable", "v0": "Not verified", "bl": "Refuted",
           "on": "Being checked", "nw": "Added last",
           "why": "What it is", "change": "What to do", "proof": "Proof", "more": "Full detail",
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
           "now": "Au travail maintenant", "list": "Liste d’exclusion", "ideas": "{n} idées", "round": "Tour {r}",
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


def notice(state: Dict[str, Any]) -> str:
    """What the reader must know about how the run ended."""
    stop = state["investigations"][0]["stop"] or ""
    if stop.startswith(("failed", "interrupted")):
        return stop.partition(" ")[0]
    if stop.startswith("incomplete") or any(not s.get("resolved") for s in state["sources"]):
        return "incomplete"
    return "budget" if stop.startswith("budget") else ""


def render(state: Dict[str, Any]) -> str:
    """The page as it stands. Entries are untrusted: they travel as JSON with
    `<` escaped and are shown through textContent only."""
    language = str(state.get("language") or "en")[:2].lower()
    size, done = state["grid"], state["phase"] == 4
    best = max((i for i in state["items"] if i["angle"] and grid.valid(i)), key=grid.quality,
               default=None)
    turn = {rnd: r["n"] for r in size["rounds"] for rnd in r["draws"]}
    new = grid.new_per_round(state)
    data = {"question": state.get("title") or state["investigations"][0]["question"],
            "rows": [{"name": f["name"], "cells": [
                dict(_cell(i), turn=turn.get(i["round"], 0)) for i in f["items"]]}
                     for f in grid.families(state)],
            "new": new, "planned": size["planned"],
            "turn": size["rounds"][-1]["n"], "now": size.get("now"), "done": done,
            "notice": notice(state) if done else "", "best": best["id"] if best else "",
            "agent": state["counters"]["total_rounds"] + 1,
            "lang": language if language in TEXT else "en", "text": TEXT.get(language, TEXT["en"])}
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") \
        .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    refresh = "" if done else '<meta http-equiv="refresh" content="5">'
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
.cols{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:clamp(24px,5vw,56px);align-items:start;margin-top:28px}
#sum{font-weight:600;margin-bottom:12px}
#map{display:grid;grid-template-columns:repeat(var(--k),minmax(0,1fr));gap:14px var(--gap);align-items:start}
.block h3{display:flex;justify-content:space-between;gap:8px;margin:0 0 5px;font-weight:400;font-size:13px;line-height:1.3}
.block h3 b{font-weight:400;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.block h3 i{font-style:normal;flex:none;color:var(--soft);font-variant-numeric:tabular-nums}
.cells{display:grid;grid-template-columns:repeat(10,var(--s));gap:var(--g)}
.c{width:var(--s);height:var(--s);border-radius:22%;display:block;border:0;padding:0}
button{cursor:pointer;color:#fff;font:inherit}
.x{background:#12304d}.bl{background:#12304d;box-shadow:inset 0 0 0 2px #46688a}
.v0{background:#24527d}.v2{background:#5a9fd6}.v3{background:#cdeaff}
.on{background:var(--pink)}.nw{box-shadow:0 0 0 1.5px #fff}
button.c:hover,button.c[aria-pressed=true],button:focus-visible{outline:2px solid #fff;outline-offset:1px}
#info{color:var(--soft);margin-top:12px;font-size:15px}
.leg{display:flex;flex-wrap:wrap;gap:6px 16px;padding:0;margin:14px 0 0;list-style:none;font-size:14px;color:var(--soft)}
.leg li{display:flex;align-items:center;gap:7px}.leg .c{width:14px;height:14px}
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
@media(max-width:760px){.cols{grid-template-columns:minmax(0,1fr)}}
@media(max-width:480px){#map{row-gap:12px}.block h3{font-size:12px}}
</style></head><body><main>
<h1 id="q"></h1>
<div class="cols"><section><p id="sum"></p><div id="map"></div><p id="info"></p><ul class="leg" id="leg"></ul></section><section id="side" aria-live="polite"></section></div></main>
<script type="application/json" id="data">@@DATA@@</script>
<script>{
const d=JSON.parse(document.getElementById('data').textContent),T=d.text,R=d.done,N=d.now,$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const fill=(s,o)=>s.replace(/\\{(\\w)\\}/g,(_,k)=>o[k]);
const work=(N&&N.checking)||[],rows=d.rows.map(r=>({name:r.name,cells:r.cells,work:[]}));
work.forEach(([f,t])=>{let r=rows.find(r=>r.name.toLowerCase()===f.toLowerCase());if(!r)rows.push(r={name:f,cells:[],work:[]});r.work.push(t)});
const all=rows.flatMap(r=>r.cells),good=all.filter(c=>c.kind!=='bl'),size=all.length+work.length,turns=d.new.length;
// More entries: more columns of blocks, so smaller squares, always the full width.
const fit=()=>{const W=$('map').clientWidth,gap=innerWidth<=480?16:22,css=document.documentElement.style;
const want=Math.max(10,Math.min(26,26*Math.sqrt(100/Math.max(size,1))))*11.4,k=Math.max(1,Math.floor((W+gap)/(want+gap)+.7));
const B=(W-(k-1)*gap)/k,g=B>250?4:B>170?3:2;
css.setProperty('--k',k);css.setProperty('--gap',gap+'px');css.setProperty('--g',g+'px');css.setProperty('--s',(B-9*g)/10+'px')};
fit();addEventListener('resize',fit);
$('q').textContent=d.question;
const open=(c,b)=>{document.querySelectorAll('#map [aria-pressed=true]').forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed','true');
if(!R){$('info').textContent=`${c.title}. ${T[c.kind]}.`;return}
const box=el('div'),l=el('ul','list');box.id='idea';
const add=(h,x,k)=>{if(!x)return;const i=el('li'),s=el('span',k||'',x);i.append(el('b','',h),s);l.append(i)};
add(T.why,c.why||c.detail);add(T.change,c.change);add(T.proof,c.proof,'proof');
box.append(el('h2','',c.title),el('p','st',T[c.kind]),l);
if(c.detail&&c.why){const m=el('details');m.append(el('summary','',T.more),el('p','',c.detail));box.append(m)}
$('side').replaceChildren(box)};
$('sum').textContent=R?fill(T.sum,{r:turns,n:good.length,v:good.filter(c=>c.kind==='v3').length}).replace(/^1 (round|tour)s/,'1 $1'):fill(T.live,{r:d.turn,p:d.planned,n:good.length});
const seen=new Set();let slots=0;
const block=(name,cells,min)=>{const r=el('div','block'),box=el('div','cells'),h=el('h3');
if(name){const nm=el('b','',name);nm.title=name;h.append(nm,el('i','',cells.length));r.append(h)}
for(let j=0;j<Math.max(min,Math.ceil(cells.length/10)*10);j++,slots++){const c=cells[j];
if(!c)box.append(el('span','c x'));
else if(typeof c==='string'){const p=el('span','c on');p.title=c;seen.add('on');box.append(p)}
else{const fresh=!R&&!work.length&&turns>1&&c.turn===turns,b=el('button','c '+c.kind+(fresh?' nw':''));b.type='button';b.title=c.title;b.setAttribute('aria-label',`${c.title}. ${T[c.kind]}`);b.setAttribute('aria-pressed','false');
b.onclick=()=>{open(c,b);if(R&&innerWidth<=760)$('side').scrollIntoView({block:'nearest'})};seen.add(c.kind);if(fresh)seen.add('nw');box.append(b);if(R&&c.id===d.best)open(c,b)}}
r.append(box);$('map').append(r)};
rows.forEach(r=>block(r.name,[...r.cells,...r.work],10));
if(!R&&slots<100)block('',[],100-slots);
$('info').textContent=[all.length&&T.pick,T[d.notice]].filter(Boolean).join(' ');
$('leg').replaceChildren(...['v0','v2','v3','bl','nw','on'].filter(x=>x[0]==='v'||seen.has(x)).map(x=>{const l=el('li');l.append(el('span','c '+x),T[x]);return l}));
if(!R){const s=$('side'),w=el('ul','list'),x=el('ul','list'),check=N&&N.role==='Checker';
if(N&&(N.role==='Agent'||check)){s.append(el('h2','',T.now));
[['Orchestrator',T.gives,0],['Agent',fill(T.looks,{n:N.cells??work.length}),!check],['Checker',fill(T.checks,{n:check?work.length:N.cells}),check]].forEach(([a,t,on])=>{const l=el('li',on?'now':'');l.append(el('b','',a==='Agent'?`${T.Agent} ${d.agent}`:T[a]),t);w.append(l)});s.append(w)}
d.new.forEach((n,i)=>{const l=el('li','two');l.append(el('span','',fill(T.round,{r:i+1})),el('span','','+'+n));x.append(l)});
const big=el('p','',fill(T.ideas,{n:all.length}));big.id='big';s.append(el('h2','',T.list),big,x)}
}</script></body></html>
"""
