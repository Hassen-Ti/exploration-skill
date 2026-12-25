"""The heatmap of a grid run: one row per angle, one small cell per idea.

`live` is grid.html, rewritten at every step: the heatmap, who is working and
the exclusion list. `final` is report.html: the same heatmap, and the idea of
the selected cell beside it. Both are one self-contained page.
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
    "en": {"sum": "Grid {g}: {n} ideas, {v} verified", "angle": "Angle", "grid": "Grid",
           "other": "Other ideas", "pick": "Select a cell to read the idea.",
           "v3": "Verified", "v2": "Probable", "v0": "Not verified", "bl": "Refuted",
           "no": "Nothing more on this angle", "on": "Being checked",
           "why": "Why", "change": "What to do", "proof": "Proof", "more": "Full detail",
           "first": "Do this first:", "final": "The idea, completed",
           "now": "Working now", "list": "Exclusion list", "ideas": "{n} ideas",
           "Orchestrator": "Orchestrator", "gives": "gives the list of ideas already found",
           "Agent": "Agent", "looks": "looks for ideas on a new angle",
           "Checker": "Checker", "checks": "checks the ideas: {a}",
           "wait": "The grid waits for your go-ahead.",
           "budget": "There is probably more to find.",
           "incomplete": "Incomplete: something could not be read.",
           "failed": "Incomplete: the run failed before the end.",
           "interrupted": "Incomplete: the run was interrupted."},
    "fr": {"sum": "Grille {g} : {n} idées, dont {v} vérifiées", "angle": "Angle", "grid": "Grille",
           "other": "Autres idées", "pick": "Touche une case pour lire l’idée.",
           "v3": "Vérifiée", "v2": "Probable", "v0": "Pas vérifiée", "bl": "Réfutée",
           "no": "Rien de plus sur cet angle", "on": "En cours de contrôle",
           "why": "Pourquoi", "change": "Quoi faire", "proof": "Preuve", "more": "Détail complet",
           "first": "À faire en premier :", "final": "L’idée complétée",
           "now": "Au travail maintenant", "list": "Liste d’exclusion", "ideas": "{n} idées",
           "Orchestrator": "Orchestrateur", "gives": "donne la liste des idées déjà trouvées",
           "Agent": "Agent", "looks": "cherche des idées sur un nouvel angle",
           "Checker": "Contrôle", "checks": "contrôle les idées : {a}",
           "wait": "La grille attend ton accord.",
           "budget": "Il en reste probablement à trouver.",
           "incomplete": "Incomplet : une source n’a pas pu être lue.",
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
    """Rows and cells of every grid, in the order they were found."""
    language = str(state.get("language") or "en")[:2].lower()
    grids = []
    for entry in state["grid"]["grids"]:
        rows, loose = [], []
        for angle in state["investigations"][0]["angles"]:
            if angle.get("grid") != entry["n"]:
                continue
            cells = [_cell(i) for i in state["items"]
                     if i["state"] == "kept" and i["angle"] == angle["id"]]
            if angle["status"] == "filled":
                rows.append({"name": angle["name"], "cells": cells})
            else:
                loose += cells
        grids.append({"rows": rows, "loose": loose})
    return {"question": state["investigations"][0]["question"], "rows": state["grid"]["rows"],
            "columns": state["grid"]["cells"], "grids": grids, "now": state["grid"].get("now"),
            "agent": len(state["grid"]["draws"]) + 1,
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
.cols{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:clamp(24px,4vw,48px);align-items:start;margin-top:28px}
.few .cols{grid-template-columns:minmax(0,370px) minmax(0,1fr)}
#sum{font-weight:600;margin-bottom:12px}
.row{display:grid;grid-template-columns:104px repeat(var(--n),minmax(0,44px)) 46px;gap:4px;align-items:center;margin-bottom:4px}
.few .row{grid-template-columns:minmax(0,1fr) repeat(var(--n),44px) 40px}
.row b{font-weight:600;font-size:15px;line-height:1.15}.row .q{font-weight:400;color:#8ba9c4}
.row i{font-style:normal;text-align:end;font-size:14px;color:var(--soft);font-variant-numeric:tabular-nums}
.head span{text-align:center;font-size:13px;color:var(--soft)}
.c{aspect-ratio:1;border-radius:3px;display:grid;place-items:center;font:700 14px/1 system-ui,sans-serif;border:0;padding:0}
button{cursor:pointer;color:#fff;font:inherit}
.x{border:1px solid var(--line);color:var(--soft)}
.v0{background:#1c4166}.v2{background:#63aee6}.v3{background:#cdeaff}
.bl{color:#fff;border:1px solid #fff;background:repeating-linear-gradient(45deg,#0a2540 0 4px,#46688a 4px 7px)}
.on{background:var(--pink)}
button.c:hover,button.c[aria-pressed=true],button:focus-visible{outline:2px solid #fff;outline-offset:1px}
#info{color:var(--soft);margin-top:12px;font-size:15px}
.leg{display:flex;flex-wrap:wrap;gap:6px 16px;padding:0;margin:14px 0 0;list-style:none;font-size:14px;color:var(--soft)}
.leg li{display:flex;align-items:center;gap:7px}.leg .c{width:16px;font-size:11px}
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
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}
.tabs:empty{display:none}
.tabs button{background:none;border:1px solid var(--line);border-radius:3px;padding:5px 12px;font-size:14px}
.tabs button[aria-pressed=true]{background:#1b4a75}
#final p{white-space:pre-line;max-width:70ch}#final{margin-top:36px}
@media(max-width:760px){.cols,.few .cols{grid-template-columns:minmax(0,1fr)}}
@media(max-width:480px){.row{grid-template-columns:78px repeat(var(--n),minmax(0,1fr)) 38px;gap:3px;margin-bottom:3px}.few .row{gap:4px}.row b{font-size:14px}.c{font-size:12px}}
</style></head><body><main>
<h1 id="q"></h1><p class="lead" id="verdict" hidden></p>
<div class="cols"><section><div class="tabs" id="tabs"></div><p id="sum"></p><div id="map"></div><p id="info"></p><ul class="leg" id="leg"></ul></section><section id="side" aria-live="polite"></section></div>
<section id="final"></section></main>
<script type="application/json" id="data">@@DATA@@</script>
<script>{
const d=JSON.parse(document.getElementById('data').textContent),T=d.text,R=d.report,N=d.now,$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const fill=(s,o)=>s.replace(/\\{(\\w)\\}/g,(_,k)=>o[k]);
const good=c=>c.kind!=='bl',ideas=g=>[...g.rows.flatMap(r=>r.cells),...g.loose].filter(good);
document.documentElement.style.setProperty('--n',d.columns);if(d.columns<=5)document.body.className='few';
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
const draw=(v,first)=>{const g=d.grids[v],last=v===d.grids.length-1,n=ideas(g);
$('sum').textContent=fill(T.sum,{g:v+1,n:n.length,v:n.filter(c=>c.kind==='v3').length});
const m=$('map');m.replaceChildren();const seen=new Set();
const row=(name,cells,o={})=>{const r=el('div','row');r.append(el('b',o.q?'q':'',name));
for(let j=0;j<d.columns;j++){const c=cells[j];
if(c){const b=el('button','c '+c.kind,c.kind==='bl'?'×':'');b.type='button';b.title=c.title;b.setAttribute('aria-label',`${c.title}. ${T[c.kind]}`);b.setAttribute('aria-pressed','false');
b.onclick=()=>{open(c,b);if(R&&innerWidth<=760)$('side').scrollIntoView({block:'nearest'})};seen.add(c.kind);r.append(b);if(first&&c.id===first)open(c,b)}
else if(o.work&&o.work[j]!==undefined){const s=el('span','c on');s.title=o.work[j];seen.add('on');r.append(s)}
else{r.append(el('span','c x',cells.length?'–':''));if(cells.length)seen.add('no')}}
r.append(el('i','',o.work||!o.q?`${(o.work||cells).length}/${d.columns}`:''));m.append(r)};
const h=el('div','row head');for(let j=0;j<=d.columns+1;j++)h.append(el('span','',j&&j<=d.columns?j:''));m.append(h);
g.rows.forEach(r=>row(r.name,r.cells));let k=g.rows.length;
if(last&&N&&N.titles&&k<d.rows){row(N.angle,[],{work:N.titles});k++}
if(!R||!k)for(;k<d.rows;k++)row(`${T.angle} ${k+1}`,[],{q:1});
for(let i=0;i<g.loose.length;i+=d.columns)row(i?'':T.other,g.loose.slice(i,i+d.columns));
$('info').textContent=T.pick+(R&&R.notice&&T[R.notice]?' '+T[R.notice]:'');
$('leg').replaceChildren(...['v3','v2','v0','bl','on','no'].filter(x=>seen.has(x)).map(x=>{const l=el('li');l.append(el('span','c '+(x==='no'?'x':x),x==='bl'?'×':x==='no'?'–':''),T[x]);return l}));
[...$('tabs').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===v))};
if(d.grids.length>1)d.grids.forEach((_,i)=>{const b=el('button','',`${T.grid} ${i+1}`);b.type='button';b.onclick=()=>draw(i);$('tabs').append(b)});
if(R){const v=Math.max(0,d.grids.findIndex(g=>ideas(g).some(c=>c.id===R.best)));draw(v,R.best);if(R.final)$('final').append(el('h2','',T.final),el('p','',R.final))}
else{draw(d.grids.length-1);const s=$('side'),w=el('ul','list'),x=el('ul','list'),check=N&&N.role==='Checker';let total=0;
s.append(el('h2','',T.now));
if(N)[['Orchestrator',T.gives,0],['Agent',T.looks,!check],['Checker',fill(T.checks,{a:N.angle||'…'}),check]].forEach(([a,t,on])=>{const l=el('li',on?'now':'');l.append(el('b','',a==='Agent'?`${T.Agent} ${d.agent}`:T[a]),t);w.append(l)});else w.append(el('li','',T.wait));
d.grids.forEach(g=>[...g.rows,...(g.loose.length?[{name:T.other,cells:g.loose}]:[])].forEach(r=>{total+=r.cells.length;const l=el('li','two');l.append(el('span','',r.name),el('span','',r.cells.length));x.append(l)}));
const big=el('p','',fill(T.ideas,{n:total}));big.id='big';s.append(w,el('h2','',T.list),big,x)}
}</script></body></html>
"""
