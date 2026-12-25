"""report.html: the deliverable of a grid run, made to be understood at a glance.

The grid is the page: one cell is one idea, and selecting it opens its card
(title, why, what to do, proof). The verdict and the first action fit above.
"""

from __future__ import annotations

import html
import json
import re
from typing import Any, Dict

import grid

SECTION_RE = re.compile(r"^#* ?\**(QUESTION|VERDICT|KEY FINDINGS|RULED OUT|TO SETTLE|"
                        r"ASSUMED GOAL AND LIMITS|IDEA \(FINAL VERSION\)|WHAT WAS ADDED|"
                        r"DECISIONS FOR YOU|REJECTED|REMAINING BLIND SPOTS|COVERAGE|ACTION|ANNEX)"
                        r"\b[^\n]*$", re.MULTILINE)
CITED_RE = re.compile(r"\b[KU]\d[\d.]*\d\b|\b[KU]\d\b")

TEXT = {
    "en": {"first": "Do this first", "pick": "Select a cell: each one is an idea.",
           "other": "Other ideas", "why": "Why", "change": "What to do", "proof": "Proof",
           "more": "Full detail", "next": "Next idea", "close": "Close",
           "final": "The idea, completed", "v": "Verified", "p": "Probable",
           "u": "Not verified", "x": "Refuted", "value": "value {n} of 3",
           "count": "{n} ideas, {v} verified, {r} rejected.",
           "budget": "There is probably more to find.",
           "incomplete": "Incomplete: something could not be read.",
           "failed": "Incomplete: the run failed before the end.",
           "interrupted": "Incomplete: the run was interrupted."},
    "fr": {"first": "À faire en premier", "pick": "Clique sur une case : chacune est une idée.",
           "other": "Autres idées", "why": "Pourquoi", "change": "Quoi faire", "proof": "Preuve",
           "more": "Détail complet", "next": "Idée suivante", "close": "Fermer",
           "final": "L’idée complétée", "v": "Vérifiée", "p": "Probable",
           "u": "Pas vérifiée", "x": "Réfutée", "value": "valeur {n} sur 3",
           "count": "{n} idées, {v} vérifiées, {r} rejetées.",
           "budget": "Il en reste probablement à trouver.",
           "incomplete": "Incomplet : une source n’a pas pu être lue.",
           "failed": "Incomplet : l’exploration a échoué avant la fin.",
           "interrupted": "Incomplet : l’exploration a été interrompue."},
}


def content(state: Dict[str, Any], body: str, language: str = "en") -> Dict[str, Any]:
    """What the page shows. Verdict and action come from the writer, the
    ideas from the ledger: quality first, then the order the report cites."""
    chunks = SECTION_RE.split(body)
    part = {name: chunk.strip() for name, chunk in zip(chunks[1::2], chunks[2::2])}
    token = re.match(r"\[(\w+)\]", part.get("VERDICT", ""))
    plain = {k: re.sub(r"\s*\[(?:[KUX]\d[\d.]*(?:,\s*)?)+\]|^\[\w+\]\s*", "", part.get(k, ""))
             for k in ("VERDICT", "ACTION")}  # ids and codes are for the audit, not the reader
    cited = CITED_RE.findall(" ".join(part.get(k, "") for k in ("ACTION", "VERDICT",
                                                                "KEY FINDINGS", "WHAT WAS ADDED")))
    text = TEXT.get(language[:2].lower(), TEXT["en"])
    rows, ideas = [], []
    for angle in state["investigations"][0]["angles"]:
        cells = [{"id": i["id"], "title": i["label"], "value": i["priority"],
                  "kind": kind(i), "quality": grid.quality(i), "why": i.get("why", ""), "change": i.get("change", ""),
                  "type": i.get("kind", ""), "detail": i.get("text", ""),
                  "proof": (i.get("verification") or {}).get("evidence") or i["location"]}
                 for i in state["items"] if i["state"] == "kept" and i["angle"] == angle["id"]]
        cells.sort(key=lambda c: -c["quality"])
        ideas += [c for c in cells if c["kind"] != "x"]
        if angle["status"] == "filled":
            rows.append({"name": angle["name"], "cells": cells})
        elif cells:
            if not rows or not rows[-1].get("loose"):
                rows.append({"name": text["other"], "cells": [], "loose": True})
            rows[-1]["cells"] += cells
    rows.sort(key=lambda r: bool(r.get("loose")))
    ideas.sort(key=lambda c: (-c["quality"],
                              cited.index(c["id"]) if c["id"] in cited else len(cited)))
    count = text["count"].format(n=len(ideas), v=sum(c["kind"] == "v" for c in ideas),
                                 r=sum(i["state"] == "rejected" for i in state["items"]))
    notice = text.get(token.group(1), "") if token else ""
    return {"question": state["investigations"][0]["question"], "verdict": plain["VERDICT"],
            "action": plain["ACTION"], "final": part.get("IDEA (FINAL VERSION)", ""),
            "foot": f"{count} {notice}".strip(), "columns": state["grid"]["cells"],
            "rows": rows, "ideas": [c["id"] for c in ideas], "text": text}


def kind(item: Dict[str, Any]) -> str:
    weight = grid.RELIABILITY.get(grid.status_of(item), grid.UNVERIFIED_WEIGHT)
    return "v" if weight == 1 else "p" if weight == 0.5 else "x" if weight == 0 else "u"


def render(state: Dict[str, Any], body: str, language: str = "en") -> str:
    """Self-contained page. Ideas are untrusted: JSON with `<` escaped, shown
    through textContent only."""
    data = content(state, body, language)
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") \
        .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    lang = "fr" if data["text"] is TEXT["fr"] else "en"
    return (PAGE.replace("@@LANG@@", lang).replace("@@TITLE@@", html.escape(data["question"][:80]))
            .replace("@@DATA@@", blob))


PAGE = """<!DOCTYPE html>
<html lang="@@LANG@@"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>@@TITLE@@</title>
<style>
:root{color-scheme:dark;--sea:#0a2540;--soft:#b9d2e6;--ice:#cdeaff;--sky:#63aee6;--pink:#ff5c8a}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--sea);color:#fff;font:16px/1.45 "Avenir Next",Inter,"Segoe UI",system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:1240px;margin:auto;padding:clamp(22px,3.4vw,44px) max(4vw,16px)}
h1,h2,p{margin:0}
.ask{color:var(--soft)}
h1{font-size:clamp(28px,3.6vw,42px);line-height:1.1;font-weight:750;letter-spacing:-.02em;margin:6px 0 10px;text-wrap:balance}
.do{font-size:18px}.do b{color:var(--pink)}
.cols{display:grid;grid-template-columns:minmax(0,1.75fr) minmax(0,1fr);gap:clamp(20px,2.6vw,36px);margin-top:30px;align-items:start}
.row{display:grid;grid-template-columns:var(--name) repeat(var(--n),minmax(0,1fr));gap:6px;margin-bottom:6px}
.row span:first-child{align-self:center;font-size:14px;line-height:1.2;font-weight:600;padding-inline-end:6px}
.t{min-height:var(--h);border-radius:8px;border:0;color:var(--sea);padding:8px 10px;font:600 14px/1.25 inherit;font-family:inherit;font-size:14px;font-weight:600;line-height:1.25;text-align:start;overflow:hidden}
.num .t{padding:0;text-align:center;font-size:17px;font-weight:700}
button{cursor:pointer;font-family:inherit}
button.t{transition:transform .12s}button.t:hover{transform:scale(1.03)}
button:focus-visible,summary:focus-visible{outline:3px solid #fff;outline-offset:2px}
.v{background:var(--ice)}.p{background:var(--sky)}.u{background:#2a5580;color:#fff}.x{background:#46688a66;color:#fff;text-decoration:line-through}.none{background:#ffffff0d}
.t[aria-pressed=true]{background:var(--pink);color:#2b0010}
.card{position:sticky;top:20px;background:#fff;color:var(--sea);border-radius:16px;padding:26px;min-height:360px;display:flex;flex-direction:column}
.card h2{font-size:27px;line-height:1.14;letter-spacing:-.01em;margin:14px 0 18px;text-wrap:balance}
.card small{display:block;font-size:14px;font-weight:700;color:#a80f45;margin-top:14px}
.card p{font-size:17px}
.card .proof{font-size:14px;color:#3d5a75}
.tag{align-self:start;border-radius:6px;padding:3px 10px;font-size:14px;font-weight:600}
.card details{margin-top:14px;font-size:14px;color:#3d5a75}.card summary{cursor:pointer;font-weight:600;padding:6px 0}
.card details p{font-size:14px}
.nav{margin-top:auto;padding-top:20px;display:flex;gap:10px}
.nav button{border:0;border-radius:8px;background:var(--sea);color:#fff;font-size:16px;font-weight:600;padding:11px 18px;min-height:44px}
.nav .close{display:none;background:#e3edf5;color:var(--sea)}
.foot{color:var(--soft);font-size:14px;margin-top:16px;display:flex;flex-wrap:wrap;gap:4px 18px}
.foot i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-inline-end:6px;vertical-align:-1px}
#final{margin-top:44px;max-width:75ch}#final p{white-space:pre-line;margin-top:10px}
@media(max-width:820px){.cols{grid-template-columns:minmax(0,1fr)}.row{gap:4px;margin-bottom:12px;grid-template-columns:repeat(var(--n),minmax(0,1fr))}.row span:first-child{grid-column:1/-1}.row span:first-child:empty{display:none}
.t{font-size:12.5px;padding:7px}.num .t{min-height:34px;font-size:13px;border-radius:5px}
.card{display:none;position:fixed;inset:auto 0 0;top:auto;border-radius:18px 18px 0 0;max-height:82vh;overflow:auto;padding:22px 20px;min-height:0;box-shadow:0 -12px 50px #000a}.card.open{display:flex}.card h2{font-size:23px}.nav .close{display:block}}
@media(prefers-reduced-motion:reduce){button.t{transition:none}}
</style></head><body><main>
<p class="ask" id="q"></p><h1 id="verdict"></h1><p class="do" id="do"></p>
<div class="cols"><div><div id="map"></div><p class="foot" id="foot"></p></div><article class="card" id="card" aria-live="polite"></article></div>
<section id="final"></section></main>
<script type="application/json" id="data">@@DATA@@</script>
<script>{
const d=JSON.parse(document.getElementById('data').textContent),T=d.text,$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const S=document.documentElement.style,words=d.columns<=4,open=[];
S.setProperty('--n',d.columns);S.setProperty('--h',words?(d.rows.length>6?'70px':'88px'):d.columns>7?'46px':'60px');S.setProperty('--name',words?'118px':'132px');
if(!words)$('map').className='num';
$('q').textContent=d.question;$('verdict').textContent=d.verdict;
if(d.action)$('do').append(el('b','',T.first+' : '),d.action);else $('do').remove();
const show=n=>{const[c,b,a]=open[n];document.querySelectorAll('[aria-pressed=true]').forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed','true');
const k=$('card'),part=(h,x,cl)=>x?[el('small','',h),el('p',cl||'',x)]:[];
k.replaceChildren(el('span','tag '+c.kind,`${T[c.kind]}, ${T.value.replace('{n}',c.value)}`),el('h2','',c.title),...part(T.why,c.why||c.detail),...part(T.change,c.change),...part(T.proof,c.proof,'proof'));
if(c.detail&&c.why){const m=el('details');m.append(el('summary','',T.more),el('p','',c.detail));k.append(m)}
const nav=el('div','nav'),next=el('button','',T.next),shut=el('button','close',T.close);
next.onclick=()=>{show((n+1)%open.length);k.classList.add('open')};shut.onclick=()=>{k.classList.remove('open');b.focus()};
nav.append(next,shut);k.append(nav)};
const line=(name,cells)=>{const r=el('div','row');r.append(el('span','',name));
for(let i=0;i<d.columns;i++){const c=cells[i];if(!c){r.append(el('span','t none'));continue}
const b=el('button','t '+c.kind,words?c.title:c.value),n=open.length;b.type='button';b.title=c.title;b.setAttribute('aria-label',`${c.title}. ${T[c.kind]}`);b.setAttribute('aria-pressed','false');
open.push([c,b,name]);b.onclick=()=>{show(n);$('card').classList.add('open')};r.append(b)}
$('map').append(r)};
d.rows.forEach(r=>{for(let i=0;i<r.cells.length;i+=d.columns)line(i?'':r.name,r.cells.slice(i,i+d.columns))});
$('foot').append(el('span','',T.pick));
for(const k of['v','p','u','x'])if(open.some(([c])=>c.kind===k)){const s=el('span'),i=el('i',k);s.append(i,T[k]);$('foot').append(s)}
$('foot').append(el('span','',d.foot));
if(open.length){const best=open.findIndex(([c])=>c.id===d.ideas[0]);show(Math.max(best,0))}else $('card').remove();
if(d.final)$('final').append(el('h2','',T.final),el('p','',d.final));
}</script></body></html>
"""
