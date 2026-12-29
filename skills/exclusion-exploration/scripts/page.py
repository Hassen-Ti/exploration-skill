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

import catalog
import grid

TEXT = {
    "en": {"live": "Round {r} of {p}: {n} ideas so far", "sum": "{r} rounds: {n} ideas, {v} verified",
           "pick": "Select a square to read the idea.",
           "v3": "Verified", "v2": "Probable", "v0": "Not verified", "bl": "Refuted",
           "on": "Being checked", "nw": "Added last",
           "why": "What it is", "change": "What to do", "proof": "Proof",
           "shows": "Why it holds", "how": "How it was checked", "seen": "Read directly",
           "tested": "Tested or computed", "source": "Stated by a source", "reasoned": "Reasoning only",
           "known": "Recognised", "reference": "Yes, a reference", "common": "Yes, in common use",
           "rare": "Little", "unknown": "Not known", "more": "Full detail",
           "now": "Working now", "list": "Exclusion list", "ideas": "{n} ideas", "round": "Round {r}",
           "Orchestrator": "Orchestrator", "gives": "gives the list of what is already found",
           "Agent": "Agent", "looks": "says what is missing: {n} new ideas wanted",
           "Checker": "Checker", "checks": "compares {n} ideas with the list",
           "blind": "answers the question without seeing the list",
           "against": "counts how many of its {n} ideas were already found",
           "cover": "At the last measure, {p}% of what a fresh agent found was already here. In all: at least about {b}.",
           "far": "At the last measure, {p}% of what a fresh agent found was already here: far more remains.",
           "budget": "There is probably more to find.",
           "incomplete": "A source could not be read: something may be missing.",
           "failed": "Incomplete: the run failed before the end.",
           "interrupted": "Incomplete: the run was interrupted.",
           "cat": "Catalogue", "find": "Search the catalogue", "all": "All categories", "by": "By category",
           "best": "Most useful first", "shown": "Entries: {n} of {t}", "none": "Nothing matches this search.",
           "rest": "Show {n} more", "near": "Not to be confused with ", "out": "Set aside: {n}",
           "unread": "Sources that could not be read: {n}", "Illustrator": "Illustrators",
           "draws": "draw {n} entries",
           "art": "The drawings are illustrations: they were not checked against a source."},
    "fr": {"live": "Tour {r} sur {p} : {n} idées pour l’instant",
           "sum": "{r} tours : {n} idées, dont {v} vérifiées",
           "pick": "Touche une case pour lire l’idée.",
           "v3": "Vérifiée", "v2": "Probable", "v0": "Pas vérifiée", "bl": "Réfutée",
           "on": "En cours de contrôle", "nw": "Dernier ajout",
           "why": "Ce que c’est", "change": "Quoi faire", "proof": "Preuve",
           "shows": "Pourquoi ça tient", "how": "Comment c’est vérifié", "seen": "Lu directement",
           "tested": "Testé ou calculé", "source": "Dit par une source", "reasoned": "Raisonnement seul",
           "known": "Reconnue", "reference": "Oui, fait référence", "common": "Oui, usage courant",
           "rare": "Peu", "unknown": "On ne sait pas", "more": "Détail complet",
           "now": "Au travail maintenant", "list": "Liste d’exclusion", "ideas": "{n} idées", "round": "Tour {r}",
           "Orchestrator": "Orchestrateur", "gives": "donne la liste de ce qui est déjà trouvé",
           "Agent": "Agent", "looks": "dit ce qui manque : {n} idées nouvelles à trouver",
           "Checker": "Contrôle", "checks": "compare {n} idées à la liste",
           "blind": "répond à la question sans voir la liste",
           "against": "compte combien de ses {n} idées étaient déjà trouvées",
           "cover": "À la dernière mesure, {p} % de ce qu’un agent neuf a trouvé était déjà là. En tout : au moins {b} environ.",
           "far": "À la dernière mesure, {p} % de ce qu’un agent neuf a trouvé était déjà là : il en reste beaucoup plus.",
           "budget": "Il en reste probablement à trouver.",
           "incomplete": "Une source n’a pas pu être lue : il peut manquer des idées.",
           "failed": "Incomplet : l’exploration a échoué avant la fin.",
           "interrupted": "Incomplet : l’exploration a été interrompue.",
           "cat": "Catalogue", "find": "Chercher dans le catalogue", "all": "Toutes les catégories",
           "by": "Par catégorie", "best": "Les plus utiles d’abord", "shown": "Idées : {n} sur {t}",
           "none": "Rien ne correspond à cette recherche.", "rest": "Voir {n} de plus",
           "near": "À ne pas confondre avec ", "out": "Écartées : {n}",
           "unread": "Sources qui n’ont pas pu être lues : {n}", "Illustrator": "Illustrateurs",
           "draws": "dessinent {n} idées",
           "art": "Les dessins sont des illustrations : ils n’ont pas été vérifiés avec une source."},
}


def kind(item: Dict[str, Any]) -> str:
    """The colour of a cell: how far the idea is proven."""
    weight = grid.RELIABILITY.get(grid.status_of(item), grid.UNVERIFIED_WEIGHT)
    return "v3" if weight == 1 else "v2" if weight == 0.5 else "bl" if weight == 0 else "v0"


def _cell(item: Dict[str, Any]) -> Dict[str, Any]:
    proof = item.get("verification") or {}
    return {"how": proof.get("how", ""), "shows": proof.get("shows", ""),
            "known": proof.get("recognised") or [],
            "id": item["id"], "title": item["label"], "kind": kind(item),
            "why": item.get("why", ""), "change": item.get("change", ""),
            "proof": proof.get("evidence") or item["location"],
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
    turn.update({w["draw"]: w["after"] for w in size.get("witnesses") or []})
    measure = grid.coverage(state)
    new = grid.new_per_round(state)
    cards = catalog.cards(state) if done else {}
    data = {"question": state.get("title") or state["investigations"][0]["question"],
            "rows": [{"name": f["name"], "cells": [
                dict(_cell(i), turn=turn.get(i["round"], 0), **cards.get(i["id"], {})) for i in f["items"]]}
                     for f in grid.families(state)],
            "new": new, "planned": size["planned"],
            "turn": size["rounds"][-1]["n"], "now": size.get("now"), "done": done,
            "cover": measure and {"p": measure["percent"], "b": measure["bag_at_least"]},
            "notice": notice(state) if done else "", "best": best["id"] if best else "",
            "notes": catalog.notes(state) if done else None,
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
#map{display:grid;grid-template-columns:repeat(auto-fill,calc(10*var(--s) + 9*var(--g)));gap:14px 22px;align-items:start}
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
#cat{margin-top:clamp(40px,6vw,72px);border-top:1px solid var(--rule);padding-top:28px}
#cat h2{font-weight:300;font-size:clamp(22px,2.6vw,28px);color:#fff;margin:0 0 16px}
#bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
#bar input,#bar select{font:inherit;font-size:15px;color:#fff;background:#12304d;border:1px solid var(--line);border-radius:8px;padding:9px 12px;max-width:100%}
#bar input{flex:1 1 220px}#bar input::placeholder{color:var(--soft)}#bar :focus-visible{outline:2px solid #fff;outline-offset:1px}
#shown{color:var(--soft);font-size:14px;margin:12px 0 0}
.fam{margin-top:32px}.fam h3{display:flex;gap:10px;align-items:baseline;font-size:18px;line-height:1.3;color:var(--sky);margin:0 0 12px}
.fam h3 i{font-style:normal;font-weight:400;font-size:14px;color:var(--soft)}
.deck{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:16px}
.deck.mix{align-items:start}
.card{background:#0f2d4b;border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.card img{display:block;width:100%;aspect-ratio:8/5;background:#0c2743}
.card div{padding:14px 16px 16px;display:flex;flex-direction:column;gap:8px;flex:1}
.card h4{margin:0;font-size:17px;line-height:1.3;font-weight:600}
.card p{font-size:15px;line-height:1.45}.card .top,.card .near,.card .src{color:var(--soft);font-size:13px}
.card .top{display:flex;align-items:center;gap:7px}.card .top .c{width:12px;height:12px;flex:none}.card .top i{margin-left:auto;font-style:normal;font-variant-numeric:tabular-nums}
.card .holds{font-size:14px}.card .holds b{color:var(--sky);font-weight:600}
.card .do{border-left:2px solid var(--sky);padding-left:10px}.card .src{margin-top:auto}
.card a,#idea a{color:var(--sky)}
.more{margin-top:14px;background:none;border:1px solid var(--line);border-radius:8px;padding:9px 16px;font-size:15px}.more:hover{border-color:#fff}
#idea img{display:block;width:100%;border-radius:12px;background:#0c2743;margin-bottom:14px}
#notes{margin-top:36px}#notes details{border-top:1px solid var(--rule);padding:12px 0}#notes ul{margin:8px 0 0;padding-left:18px;color:var(--soft);font-size:14px}
@media(max-width:760px){.cols{grid-template-columns:minmax(0,1fr)}}
@media(max-width:480px){#map{gap:12px 16px}.block h3{font-size:12px}}
</style></head><body><main>
<h1 id="q"></h1>
<div class="cols"><section><p id="sum"></p><div id="map"></div><p id="info"></p><ul class="leg" id="leg"></ul></section><section id="side" aria-live="polite"></section></div><section id="cat" hidden></section></main>
<script type="application/json" id="data">@@DATA@@</script>
<script>{
const d=JSON.parse(document.getElementById('data').textContent),T=d.text,R=d.done,N=d.now,$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const fill=(s,o)=>s.replace(/\\{(\\w)\\}/g,(_,k)=>o[k]);
const work=(N&&N.checking)||[],rows=d.rows.map(r=>({name:r.name,cells:r.cells,work:[]}));
work.forEach(([f,t])=>{let r=rows.find(r=>r.name.toLowerCase()===f.toLowerCase());if(!r)rows.push(r={name:f,cells:[],work:[]});r.work.push(t)});
// Drawings are shown as images: nothing inside them can run or load anything.
const pic=c=>{const i=el('img');i.alt='';i.loading='lazy';i.src='data:image/svg+xml,'+encodeURIComponent(c.svg);return i};
const proof=x=>{const s=el('span'),m=/^(https?:\\/\\/[^\\s"]+)\\s*(.*)$/s.exec(x);if(!m){s.textContent=x;return s}
const u=m[1].split('/'),git=/^(raw\\.githubusercontent|github)\\.com$/.test(u[2])&&u[4],a=el('a','',git?`github.com/${u[3]}/${u[4]}`:u[2]);a.href=m[1];a.target='_blank';a.rel='noopener noreferrer';s.append(a,m[2]?' '+m[2]:'');return s};
const known=c=>c.known.length?T[c.known[0]]+(c.known[1]?` (${c.known[1]})`:''):'';
const all=rows.flatMap(r=>r.cells),good=all.filter(c=>c.kind!=='bl'),size=all.length+work.length,turns=d.new.length;
const two=innerWidth<=480&&size>180?Math.floor((($('map').clientWidth-16)/2-27)/10):26; // a phone shows two blocks side by side
const s=Math.max(10,Math.min(two,Math.round(26*Math.sqrt(100/Math.max(size,1))))),css=document.documentElement.style;
css.setProperty('--s',s+'px');css.setProperty('--g',(s>19?4:s>12?3:2)+'px');
$('q').textContent=d.question;
const open=(c,b)=>{document.querySelectorAll('#map [aria-pressed=true]').forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed','true');
if(!R){$('info').textContent=`${c.title}. ${T[c.kind]}.`;return}
const box=el('div'),l=el('ul','list');box.id='idea';
const add=(h,x,k)=>{if(!x)return;const i=el('li'),s=k?proof(x):el('span','',x);if(k)s.className=k;i.append(el('b','',h),s);l.append(i)};
add(T.why,c.why||c.detail);add(T.change,c.change);add(T.shows,c.shows);if(c.how){add(T.how,T[c.how]);add(T.known,known(c))}add(T.proof,c.proof,'proof');
if(c.svg)box.append(pic(c));box.append(el('h2','',c.title),el('p','st',T[c.kind]),l);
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
$('info').textContent=[all.length&&T.pick,d.cover&&fill(d.cover.b?T.cover:T.far,d.cover),T[d.notice]].filter(Boolean).join(' ');
$('leg').replaceChildren(...['v0','v2','v3','bl','nw','on'].filter(x=>x[0]==='v'||seen.has(x)).map(x=>{const l=el('li');l.append(el('span','c '+x),T[x]);return l}));
if(!R){const s=$('side'),w=el('ul','list'),x=el('ul','list'),check=N&&N.role==='Checker';
if(N&&(N.role==='Agent'||check)){s.append(el('h2','',T.now));
[['Orchestrator',T.gives,0],['Agent',N.witness?T.blind:fill(T.looks,{n:N.cells??work.length}),!check],['Checker',fill(N.witness?T.against:T.checks,{n:check?work.length:N.cells}),check]].slice(N.witness?1:0).forEach(([a,t,on])=>{const l=el('li',on?'now':'');l.append(el('b','',a==='Agent'?`${T.Agent} ${d.agent}`:T[a]),t);w.append(l)});s.append(w)}
if(N&&N.role==='Illustrator'){const l=el('li','now');l.append(el('b','',T.Illustrator),fill(T.draws,{n:N.cells}));w.append(l);s.append(el('h2','',T.now),w)}
d.new.forEach((n,i)=>{const l=el('li','two');l.append(el('span','',fill(T.round,{r:i+1})),el('span','','+'+n));x.append(l)});
const big=el('p','',fill(T.ideas,{n:all.length}));big.id='big';s.append(el('h2','',T.list),big,x)}
// The catalogue: one card per entry, a few per category until the reader asks for more.
if(R&&good.length){const C=$('cat'),bar=el('div'),find=el('input'),fam=el('select'),order=el('select'),count=el('p'),body=el('div'),few=innerWidth<=760?3:6,plain=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
const opt=(s,v,t)=>{const o=el('option','',t);o.value=v;s.append(o)};
bar.id='bar';count.id='shown';count.setAttribute('role','status');find.type='search';find.placeholder=T.find;find.setAttribute('aria-label',T.find);fam.setAttribute('aria-label',T.all);order.setAttribute('aria-label',T.by);
const decks=rows.map(r=>({name:r.name,cells:r.cells.filter(c=>c.kind!=='bl')})).filter(r=>r.cells.length);
decks.forEach(r=>r.cells.forEach(c=>{c.fam=r.name;c.text=plain([c.title,r.name,c.why,c.change,c.detail].join(' '))}));
opt(fam,'',T.all);decks.forEach(r=>opt(fam,r.name,`${r.name} (${r.cells.length})`));opt(order,'',T.by);opt(order,'q',T.best);
const wide=good.length>=3*decks.length; // else one deck for all: no row with a single card
const card=(c,f)=>{const a=el('article','card'),b=el('div'),t=el('p','top');if(c.svg)a.append(pic(c));
t.append(el('span','c '+c.kind),el('span','',T[c.kind]+(f?' · '+c.fam:'')),el('i','',String(c.n).padStart(3,'0')));b.append(t,el('h4','',c.title));
if(c.why||c.detail)b.append(el('p','',c.why||c.detail));if(c.change)b.append(el('p','do',c.change));
if(c.near.length){const n=el('p','near',T.near);n.append(el('b','',c.near[0]),d.lang==='fr'?' : ':': ',c.near[1]);b.append(n)}
if(c.shows){const w=el('p','holds');w.append(el('b','',T[c.how]+(d.lang==='fr'?' : ':': ')),c.shows);b.append(w)}
if(c.known.length||c.proof){const s=el('p','src');if(c.known.length)s.append(T.known+(d.lang==='fr'?' : ':': ')+known(c)+'. ');if(c.proof)s.append(proof(c.proof));b.append(s)}a.append(b);return a};
const deck=(name,cells,first)=>{const f=el('section','fam'),g=el('div','deck');
if(name){const h=el('h3','',name);h.append(el('i','',cells.length));f.append(h)}
const put=n=>{const from=g.children.length;g.append(...cells.slice(from,from+n).map(c=>card(c,!name)));g.classList.toggle('mix',new Set(cells.slice(0,from+n).map(c=>!c.svg)).size>1);const left=cells.length-g.children.length;more.hidden=!left;more.textContent=fill(T.rest,{n:Math.min(left,60)})};
const more=el('button','more');more.type='button';more.onclick=()=>put(60);f.append(g,more);put(first);body.append(f)};
const show=()=>{const words=plain(find.value).split(/\\s+/).filter(Boolean),hit=decks.map(r=>({name:r.name,cells:r.cells.filter(c=>(!fam.value||r.name===fam.value)&&words.every(w=>c.text.includes(w))).sort((a,b)=>!!b.svg-!!a.svg||a.n-b.n)})).filter(r=>r.cells.length),n=hit.reduce((s,r)=>s+r.cells.length,0);
body.replaceChildren();count.textContent=n?fill(T.shown,{n,t:good.length})+(good.some(c=>c.svg)?'. '+T.art:''):T.none;
const flat=hit.flatMap(r=>r.cells);if(order.value)n&&deck('',flat.sort((a,b)=>b.q-a.q||a.n-b.n),24);else if(!wide)n&&deck('',flat,24);else hit.forEach(r=>deck(r.name,r.cells,words.length||fam.value?60:few))};
find.oninput=fam.onchange=order.onchange=show;bar.append(find,fam,order);C.append(el('h2','',T.cat),bar,count,body);
const notes=el('div');notes.id='notes';[['out',d.notes.out],['unread',d.notes.unread]].forEach(([k,l])=>{if(!l.length)return;const m=el('details'),u=el('ul');l.forEach(x=>u.append(el('li','',x.filter(Boolean).join(': '))));m.append(el('summary','',fill(T[k],{n:l.length})),u);notes.append(m)});
C.append(notes);C.hidden=false;show()}
}</script></body></html>
"""
