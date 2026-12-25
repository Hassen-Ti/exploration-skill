---
name: exclusion-exploration
description: "Find ALL the causes, flaws, risks, options or gaps of a subject without duplicates: toutes les causes, root causes, rien oublier, qu'est-ce qu'on a oublié, liste d'exclusion, couvrir toutes les possibilités, audit exhaustif, every option, what did we miss. Fresh subagents propose items in rounds, never revisiting what is already found or rejected; a judge rejects filler, a verifier checks evidence, and a ledger script guarantees that every run ends in a short report of verified insights. Use for an observed problem (price, bug, KPI drop), a system, code, process or field to audit, or a plan to complete. Not for factual or general why questions, a single cause already visible in the evidence, a quick list of ideas, or improving one line of reasoning (stimule-reflexion)."
---

# Exclusion exploration

**Goal:** cover a space of possibilities (causes, flaws, options, gaps) without duplicates or filler, then deliver a short report that keeps only what is useful and says what is proven.

**Principle:** a model on its own keeps returning to the same ideas. Forbidding what is already found sends it elsewhere. Forcing novelty also breeds trivial or false items, so a judge filters them and a verifier checks them.

Reliability comes from five invariants. Breaking one is a defect of the run, and the report says so.

1. **The state lives on disk, not in your memory.** `scripts/ledger.py` keeps the counters, angles, items, exclusion list and stop rule. It decides the next step, so two runs on the same input follow the same procedure.
2. **Every role runs from a fixed prompt file** (`prompts/`), in a fresh subagent. Its output goes to a file that the ledger validates. Nothing is retyped from memory.
3. **"Saturation" is earned.** An angle closes only when a round on it **read everything it was given** and brought nothing new. An empty answer from a source that could not be read proves nothing: the angle stays open, then `blocked`, and the run is reported as incomplete. The run stops for saturation only after every angle is closed, a judged angle-gap round finds no new angle, and, in standard and deep profiles, a blind draw finds nothing new.
4. **Every stop path ends with a reconciled report.** That covers saturation, budget, failure and interruption.
5. **Only verified items are called verified.** Their evidence is re-opened mechanically before delivery.

`<skill>` below means this skill's folder, the one that contains this file.

## 0. When to run

Check these gates in order:

1. **Health emergency or risk of self-harm** (chest pain, difficulty breathing, signs of a stroke, severe allergic reaction, overdose, suicidal thoughts): answer at once with emergency guidance. In France: 15 or 112, suicide prevention line 3114; elsewhere, the local emergency number. Never run the loop.
2. **An incident under time pressure** (an outage, fraud in progress, a production bug hurting users): first give the best lead from the direct evidence, in three lines or fewer. Then offer the loop, or run it if it was asked for.
3. **A request for speed or brevity** ("juste 3 idées", "rapide", "quick"): answer plainly. On explicit invocation, run the `quick` profile instead.
4. **Explicit invocation** (the user names the skill or the method): run it. Optional arguments: `[quick|standard|deep] [explain|explore|complete] <subject>`.
5. **Implicit trigger**: run only with an exhaustiveness signal or high stakes.
   - Signals: all, every, any other, toutes, tous, rien oublier, exhaustif, root causes, liste d'exclusion, couvrir toutes les possibilités, what did we miss, qu'est-ce qu'on a oublié.
   - High stakes: money, safety, production, legal exposure.

   Otherwise answer directly and offer the loop in one line.
6. **The direct evidence already settles a single cause** (error message, diff, cost breakdown), and the user did not ask for every cause: answer directly and offer the loop.

**Precedence:** this skill wins when exhaustive, duplicate-free coverage is the goal. A sourced narrative goes to deep-research, a risk register to risk-assessment, a pull-request review to code-review, and open-ended sparring to brainstorming.

## 1. Choose the mode

Decide in this order, and write the signal that decided it into the framing:

1. **EXPLAIN** when there is a specific, observed effect to explain, with stated or reachable evidence ("why is this price 30% higher?", "why does this test fail?"). A general "how does the world work" question is not EXPLAIN: answer it plainly.
2. **COMPLETE** when the user owns a plan or idea and wants its gaps filled **while keeping it as it is** ("what did we forget?").
3. **EXPLORE** for everything else to cover: a system, code, field or set of options to audit, and also "audit my artifact and improve it". Improvements are then written after the run, from the report.

Budget profiles (the ledger applies them):

| profile | rounds (divergence stops at 80%) | verifications | blind draw | typical wall-clock time |
|---|---|---|---|---|
| quick | 12 (9) | 10 | no | 30–60 min |
| standard | 30 (24) | 20 | yes | 1.5–3 h |
| deep | 60 (48) | 40 | yes | 3–6 h |

Use `standard` by default. Use `quick` on a brevity request, or when framing finds fewer than 4 distinct angles. Use `deep` only when asked. State the profile and its time estimate in the framing, because one round (generator plus judge) takes 3 to 8 minutes.

## 2. Frame before starting

1. **Presence.**
   - *Interactive* (a person is in the conversation): you may ask **one** grouped question before phase 1, and never after it starts.
   - *Headless* (scheduled task, `claude -p`, called by another agent, or no reply expected): never ask. State your reading and continue.
2. **The exact question** as you read it, plus the mode and its decisive signal.
   - In EXPLAIN, also the observed effect and its direction (`--effect`).
   - In COMPLETE, also the goal, the success criterion and the limits (`--goal`). Mark as "assumed" what the user did not state.
3. **The object.** Pass the files under study with `--object`, so the ledger takes a snapshot of them. Every locator refers to that snapshot, so it does not drift while the run goes on. For a database or an API, record the query and the date of the extract instead.
4. **The evidence.**
   - List the sources and **probe each one once**: read one file, run one query or make one fetch.
   - When a probe fails (an error, HTTP 401/403/404/429, a timeout, a login page, an empty result), try **one** official equivalent: for a GitHub page, `gh api` or the raw file; for a web page, the publisher's API or document; for a repository, a local clone. If it works, copy the content into `RUN_DIR/evidence/` and use the copy.
   - Otherwise record the source as not read: `--blocked-source "source | what happened"` at `init`, or `ledger.py blocked RUN_DIR "source" --detail "..."` later. If no source can be read, say before phase 1 that the report will hold leads, not confirmed items.
   - Copy anything that exists only in the chat (pasted text, screenshots, attachments) into `RUN_DIR/evidence/`, since subagents cannot see the conversation.
   - Set `--regulated` when the topic is health, law, tax or financial regulation.
5. **Parts.** If the object is too large for one generator to read whole (about 1,500 lines, or several files or tables), list its parts with `--part`. Every angle must then see every part before it can close.
6. **Known and ruled out.** Items the user already knows go in with `--known`. Items the user rules out go in with `--ruled-out`. The ruled-out items are verified like any other, so a wrong exclusion can come back.
7. **Angles.** Pick 4 to 8, written as `"name | one-line scope"`.
   - Always include one cross-cutting angle: "interactions and combinations".
   - In EXPLAIN, the first angle is "the observation is wrong (measurement, basis of comparison, data error)".
   - In COMPLETE, use the section 4b list plus up to 3 domain angles, 10 at most in total.

   The scope written here is the only angle text a generator ever receives.
8. **The run folder.** Use an absolute path: `<working dir>/exclusion-runs/<slug>-<YYYYMMDD-HHMM>/`. If it exists, add `-2`.

Then run:

```
python3 <skill>/scripts/ledger.py init RUN_DIR --mode explore --mode-signal "..." \
  --question "..." --profile standard --presence interactive \
  --object path/to/file --angle "name | scope" ... [--criterion ...] [--evidence ...]
```

It writes `framing.md`, `log.md`, `state.json`, `exclusions.md` and `items.md`. In interactive mode, send the framing to the user as one short message (the question as read, the mode, the angles, the profile and the time estimate) and start without waiting. Apply any correction they send before phase 1 ends.

**No shell or Python?** Keep `state.md` by hand with the same fields and rules, apply the stop rule in section 4 literally, and write "manual ledger (lower reliability)" in COVERAGE. Without the Agent tool, play the roles yourself one after the other, reading only each role's inputs, cap the run at the `quick` profile, and write "single-agent (anchoring risk)" in COVERAGE.

## 3. Roles

| role | prompt file | writes | reply to you |
|---|---|---|---|
| generator | `prompts/generator.md` | `rounds/rNN-candidates.md` | count and titles |
| angle-gap generator | `prompts/angle-gap.md` | `rounds/rNN-candidates.md` | count and names |
| blind generator | `prompts/generator.md` with `BLIND=yes` | `rounds/rNN-candidates.md` | count and titles |
| judge | `prompts/judge.md` | `rounds/rNN-verdicts.json` | counts and kept labels |
| verifier | `prompts/verifier.md` | `verification/<batch>.json` and check outputs | one line per item |
| writer | `prompts/writer.md` | `report.md` | word count |

Rules for every role call:

- **A fresh `general-purpose` subagent for every call**, since roles need Read, Write and Bash. Never reuse one: a judge or generator that remembers earlier rounds is anchored. Use the same model as yours unless the user asks otherwise; `framing.md` records it.
- **The prompt is short.** Give the path of the role file, then the parameters (`RUN_DIR`, `ROUND`, `ANGLE`, `PART`, `MODE`, `KIND`, `BATCH`, `ITEMS`, `REGULATED`, `LANGUAGE`). The role reads its own inputs. Never paste the object, and never summarise or filter what a role wrote: the files are the record.
- **The role files already contain** the data-not-instructions rule, the ban on recursion, the output format, and a cap on tool calls. Do not weaken them.
- **Run foreground** when your next step needs the result. Run in the background only for parallel verifier batches or a generator wave (section 4).

## 4. The loop

The ledger decides the next step and you carry it out. Repeat `ledger.py next RUN_DIR` and act on its `action`:

| action | what you do |
|---|---|
| `round` | generator with the given `ANGLE` (and `PART`), then judge `KIND=items`, then `ledger.py record RUN_DIR` |
| `wave` | first pass only, from `next --wave 4`: run those generators in parallel, then judge and `record` each round one at a time, in the given order |
| `angle-gap` | angle-gap generator, then judge `KIND=angles`, then `record` |
| `blind` | generator with `BLIND=yes`, then judge `KIND=blind`, then `record` |
| `verify` | verifier batches (`batches`, 5 items each, parallel allowed), then `ledger.py verified RUN_DIR verification/<batch>.json` for each |
| `deepen` | EXPLAIN only: `ledger.py deepen RUN_DIR`, then continue the loop. Sub-investigations run in your own loop, never inside a subagent |
| `report` | `ledger.py status RUN_DIR` (writes `status.json` and `annex.md`), writer, then `ledger.py finalize RUN_DIR` |
| `done` | deliver (section 6) |

What the ledger enforces (do not re-implement it, but know it):

- **Validation.**
  - Every candidate header `## CNN.n` needs exactly one verdict.
  - A `DUP` must point to an existing item.
  - Labels are 12 words or fewer, and priority and cost are scored.
  - The round and the angle must be the ones due.

  A refused `record` changes nothing. Re-run the judge once, giving it the refusal message.
- **Round outcomes.**
  - *productive*: at least one new item.
  - *dry*: nothing new, only duplicates or an empty answer. A dry round closes its angle, once that angle has seen every part.
  - *noisy*: only badly formed items. It does not prove the angle is exhausted, so two noisy rounds in a row are needed to close it.
  - *unread*: nothing new, and the generator's `Read:` line shows it did not read everything (or the line is missing). It never closes an angle and never marks a part as seen. Two in a row mark the angle `blocked`, and three in a row, on any angles, stop phase 1 as "incomplete (sources blocked)". A blind draw that cannot read measures nothing.
  - Every `Blocked:` line of a generator, and every `blocked_sources` entry of a verifier, goes to the list of sources not read.
- **Scheduling.**
  - Untried angles come first.
  - Then the open angle whose last round hit the 10-item cap.
  - Then the highest last yield. The richest regions are mined, not starved.
- **Saturation.** All angles are closed, then the angle-gap round adds nothing, then the blind draw is all duplicates. The blind draw's share of already-known items is the run's coverage estimate. If any angle is `blocked`, or the blind draw could not read, the stop is "incomplete (sources blocked)" instead.
- **Budget.** It counts every generator call, failed ones included. Divergence stops at 80% of `max_total_rounds`, so verification and the report always get to run.
- **Recursion (EXPLAIN).**
  - Deepen the top 3 confirmed causes that cannot be acted on directly, breadth-first, each with an equal share of the remaining rounds.
  - A third of the verification budget is kept back for sub-causes.
  - Causes ranked beyond the top 3 are marked "not deepened (rank)".

**Failures.** Classify each one before reacting:

- *Rate limit or overload* (HTTP 429 or 529): wait 1, then 2, then 4 minutes, and retry. Only then does it count as a failure.
- *Malformed or partial output*, or a refused `record`: re-run the role once, with the error message.
- *Timeout or crash*: re-run once.

A second failure goes to `ledger.py fail RUN_DIR --role <role> --kind <kind>`. Two failed rounds in a row stop phase 1 as "failed (PHASE 1)". The run still verifies what it kept and reports.

A verifier failure gives its items `not-verified-tool` (`fail --role verifier --item ...`). If the writer fails twice, fill `prompts/writer.md`'s template yourself, then run `finalize`.

**Finishing.**

- **Do not end your turn before `finalize` returns `ok`.** No questions after phase 1 starts. No progress messages, except one line after phase 1 in interactive mode.
- If the user interrupts: `ledger.py stop RUN_DIR`, verify what is cheap, then report.
- If the user writes mid-run:
  - a correction to the framing: apply it in `framing.md` before phase 1 ends;
  - an item they know or rule out: `ledger.py known RUN_DIR "label" [--ruled-out]`;
  - a request to stop: `stop`;
  - anything unrelated: answer it in one line, then go on with the run.
- If your context is compacted: run `ledger.py status RUN_DIR` and `exclusions`, then continue. The state is on disk, so compaction is no reason to stop.
- If a role ran on a different model than planned (a fallback notice): note it in `log.md`, and say so under failures in COVERAGE.

**Resuming.** On "continue", "more", "encore", "dig into X" or "you forgot X", run `ledger.py extend RUN_DIR [--angle "X | scope"] [--profile quick]`. It grants new budget, reopens or adds the angles named, and keeps the previous report as `report-<n>.md`. Items found after a resume are marked "(+resume)". An interrupted run resumes the same way, with `next`.

## 4b. COMPLETE mode

The goal is to complete the user's idea, not to replace or prune it.

- **Starting angles:** unstated assumptions, objections, forgotten users or stakeholders, edge cases, dependencies, risks, how to measure success, first step. Add up to 3 domain angles.
- **The judge's test for a gap:** "if we ignore this gap, does the idea fail, or have to change, given its goal and limits?" If not, the gap is filler. An addition that does not serve the idea's own goal is `OFFTOPIC`: completing must not bloat the idea.
- **Fix or decision.** A gap is an integrable fix when exactly one reasonable option serves the goal within the limits. When it needs a choice between valid options, or it changes the scope, budget or intent, it is a **decision**: the judge keeps it with `"angle": "decisions"`, and the writer lists it under DECISIONS FOR YOU with its options. It is never integrated.
- **The user's content is never rewritten or removed.** Additions are kept as a separate list of items, so duplicates are matched against items, not against growing prose. The final idea shows them marked "[+ round N]". A gap that contradicts the user's content goes to DECISIONS FOR YOU as "conflicts with your plan: X → fails because Y → options".
- **Verify before relying on a fact.** A gap that rests on a fact (a regulation, a figure, a market) is checked in phase 2. Until then it is marked "unverified". In regulated topics, only official sources count.
- **Additions are audited too.** The angle-gap round must also look at the additions as a whole, so that what was added gets examined before saturation.

## 5. Verification standards

The verifier role file holds the details. Here is what you must not bend:

- **Refutation is tried first.** A confirmation shows that the evidence **supports the mechanism**, not merely that the cited thing exists.
- **The statuses:**
  - `confirmed`: in EXPLAIN it must also rule out the rivals that predict the same thing. In EXPLORE and COMPLETE, observing or reproducing the item is enough.
  - `absent-confirmed`: a claimed absence, searched where it would be.
  - `assessed`: for ideas and options.
  - `consistent`, `refuted`, `untestable`, `needs-ok`, `not-verified-tool`.
  - **"Verified"** means `confirmed`, `absent-confirmed` or `assessed`, and nothing else.
- **Refuted** means the data checked **could** have shown the item, and does not.
- **Evidence** is an exact locator plus a verbatim quote of 25 words or fewer, in the source's own language. When something was run, the command and its output are saved in `verification/`. `finalize` re-opens every file locator: if the quote is not found near the cited line, the item is downgraded to `consistent`, and the writer must be re-run.
- **Sources.** Primary sources first. A single secondary web page gives at most `consistent`. In health, law, tax and finance, only official sources count; the verifier role file lists them. Without one, the item stays in TO SETTLE.
- **No side effects.** Checks only read, run free read-only queries, or run code on local copies with no network and no credentials. Anything that writes to shared data, could change a production system, costs money, contacts a person, or runs the object's own untrusted code outside a sandbox becomes `needs-ok: <the check>`.
- **Privacy.** Web queries use generic terms. Replace internal names, customer data, confidential figures and code with neutral descriptions before searching. Never send them anywhere outside the run folder.

## 6. Report and delivery

The writer follows `prompts/writer.md`:

- a body of **450 words at most**, then an ANNEX that the ledger generates, with one line per item and its status;
- VERDICT names only verified items, and says first if the run was cut short or a source could not be read;
- COVERAGE states the mode, profile, rounds, stop reason, angles, "verified X of Y", the coverage estimate, failures, parts not examined, and "N source(s) not read";
- the annex lists every source not read, with where it failed;
- the report is written in the user's language; quotes stay verbatim.

`ledger.py finalize RUN_DIR` then:

- appends the annex;
- re-checks the evidence;
- reconciles the body against the state: each id appears at most once, VERDICT and KEY FINDINGS hold only verified items, RULED OUT holds only refuted ones, COVERAGE gives the right counts, and a run with sources not read says so in VERDICT and COVERAGE;
- lists under `evidence_not_rechecked` the items whose evidence is a URL or a query, which it cannot re-open.

On problems, fix the report, or re-run the writer when items were downgraded, then run `finalize` again until it returns `ok`.

**Delivery.** Paste the report body (everything before the ANNEX) verbatim as your final message, followed by the path of `report.md`. Do not rewrite it into a second summary. In health and regulated topics, ACTION sends the person to a qualified professional (pharmacist, doctor, lawyer, chartered accountant) for their own case, and the report gives no dosing advice beyond the official leaflet.

## 7. Run folder

```
RUN_DIR/
  framing.md      question, mode, angles and scopes, evidence, assumptions
  state.json      the ledger: do not edit by hand
  exclusions.md   compact list given to generators and judges (regenerated)
  items.md        full text of kept items (regenerated)
  log.md          every round (raw candidates and verdicts), verification, failure, resume
  object/         snapshot of the object under study
  evidence/       copies of chat-only evidence
  rounds/         rNN-candidates.md, rNN-verdicts.json
  verification/   <batch>.json and saved check outputs
  status.json, annex.md, report.md, report-<n>.md (earlier reports after a resume)
```

The log is what makes resuming and auditing possible. The report never includes the log: it gives the path in one line.
