# Round 09 — verdicts

## Kept

### K09.1 Orchestrator-written angle text re-anchors fresh generators on covered ground [A2]
- From: C09.1
- Goal: G2, G1 (also G4)
- Mechanism: the generator receives "the targeted angle" (:54), but no rule says what that text contains, who writes it or from what. Only the orchestrator writes it, and the orchestrator has read every candidate and verdict, because it relays and logs them (:118-126). On a second pass over an angle (:117, "the least-filled open angle"), it tends to describe the angle by the sub-topics already found. The "fresh" generator is then pointed at the regions the kept items already occupy. It spends its slots near covered ground, the judge answers DUP or "special case", the round comes back empty and the angle closes. Sub-regions the orchestrator never thought of are never named. So the anchoring that :46 and :205 remove from the generator comes back through the one input the orchestrator writes freely. The log records only the angle label (:126), not the text sent, so two runs with the same labels and different angle texts look identical in COVERAGE. Distinct from K04.1 (judge, verifier and writer prompts improvised; the generator instruction itself is verbatim) and from K01.5 (whether the angle list is complete).
- Prediction: text: :54 and :117 put no format or source rule on the angle text, and :126 logs only the angle. This run: framing defines A7 in one line (log.md:18), and the log records only "angle A7" (log.md:1177-1179), so the text actually sent cannot be recovered. Simulation: replay one second-pass round twice, once with the framing's angle definition verbatim and once with a text enriched by the sub-topics of kept items. The enriched version gets a higher DUP share from the judge, and the round is empty more often.
- Locator: SKILL.v1.md:46, :54, :117, :126, :205 (the rule is missing from section 3, Generator)
- Fix idea: freeze each angle's label and definition at framing and pass them verbatim every round, never enriched from earlier results. Log the exact prompt sent to each role.

### K09.2 Role outputs reach the next role and the log by orchestrator retyping: lossy, unlogged pre-filtering [A7]
- From: C09.2
- Goal: G2, G4, G5 (also G7)
- Mechanism: the pseudocode passes values from role to role (`candidates ← fresh_generator(…)`, then `verdicts ← judge(…, candidates, …)`, :118-119), and the orchestrator writes "the raw candidates, the judge's verdicts" to the log (:126, :286). In Claude Code there is no pipe between subagents. An Agent call returns text into the orchestrator's context. Under this data flow, the only way to hand that text to the judge or to log.md is for the orchestrator to generate it again, inside the next prompt or a Write call. Copying long text by generation is lossy and editorial: mechanisms get shortened, wording gets "cleaned up", a candidate is dropped, or two obvious twins are merged before the judge sees them. The judge then rules on a text that is not the generator's, and the "raw" log holds a third version. The orchestrator has acted as an unlogged pre-judge, outside the fixed codes on which :71 rests run-to-run sameness. Verifier outputs forwarded to the writer have the same problem: quotes and locators are retyped, then re-checked against the source at :278. Distinct from K03.2 (context load and compaction), which would remain even with perfect copies: here the defect is the copy itself. K03.2's fix (roles exchange files) would also fix this, but the mechanism and the goals hit differ.
- Prediction: text: no line says how a role's output reaches the next role or the log, or that it must pass verbatim. This run avoided the problem by deviation: roles write `rounds/rNN-*.md` themselves (log.md:20, deviation (b)). Simulation: run 3 rounds with relay through the orchestrator's context. Diff each generator's returned text against the candidate block in the judge's prompt and against the log entry. In at least one round the item count or the wording differs, and the judge's DUP decisions follow the relayed wording.
- Locator: SKILL.v1.md:118-119, :126, :141, :154, :286 (no handoff rule; it belongs in section 3)
- Fix idea: each role writes its output to a numbered file in the run folder and returns only the path and counts. The next role reads that file, and the log is built by concatenating files, never by regenerating them.

### K09.3 Evidence held only in the conversation (pastes, screenshots, attachments) never reaches the roles and has no locator form [A5]
- From: C09.3
- Goal: G5, G1
- Mechanism: framing lists the reachable evidence as "files, code, data, web" (:36), and the locator forms are file:line, query and row, and URL with a quote (:91). The most common EXPLAIN input is not among them: an error log, stack trace, price table or screenshot pasted into the chat. In COMPLETE, the plan itself is often a chat message. Subagents do not see the parent conversation, and an Agent prompt is plain text. An inline image cannot be forwarded, and the orchestrator cannot save its bytes to a file. Pasted text can only be retyped (K09.2). As a result:
  - generators work from the orchestrator's description of the evidence;
  - the "observation is wrong" angle (:40) cannot inspect the raw observation;
  - the verifier "confirms" against a paraphrase and cites a locator that no form covers ("the user's message");
  - the re-check (:278) has nothing to re-open, so the item is either downgraded or passed on the orchestrator's word.
  User-supplied items (:38) go through the verifier "when evidence is reachable", but their evidence is often exactly this chat content. Distinct from K07.2 (live object drifts) and K05.10 (executed checks have no locator form).
- Prediction: text: :36 and :91 have no conversation or attachment category, and no framing step saves chat content to the run folder. Simulation: "why is this quote 30% higher?" with two supplier quotes pasted as screenshots. The generator prompt holds the orchestrator's summary. The verifier marks an item confirmed with the locator "user screenshot", which reconcile cannot open. If the summary misread a unit price as a total, that misreading becomes the basis of comparison for the whole run.
- Locator: SKILL.v1.md:36-38, :40, :91, :278 (no framing step; it belongs in section 2 and the locator forms)
- Fix idea: at framing, write pasted text verbatim to `evidence/user-NN.txt` and ask the user for a file path for each image or attachment. Add a locator form for these files, and tell the user which evidence the roles cannot see.

### K09.4 Writer has no input list: the pseudocode hands it only kept, rejected and stop; COVERAGE data and COMPLETE results are never routed [A6]
- From: C09.4
- Goal: G5, G6 (also G4)
- Mechanism: the writer is a separate subagent (:48) that writes the report "from the results, adding nothing" (:100), and :100 lists no inputs, unlike the generator (:54), the judge (:60) and the verifier (:78). The pseudocode gives it exactly `investigate(question, 0)`, whose return value is `kept, rejected, stop` (:151, :154). The template needs data that only the orchestrator holds: the framing (mode, question as read, angles, budget); the round count, angles explored and not covered, parts examined; the failures and each sub-investigation's rounds and stop reason (:237-241); the user's language (:214) and the log path (:286). In COMPLETE the pseudocode (:165-192) returns nothing and never calls the writer, yet its template needs the final idea, the versions, the decisions and the rounds (:256-273). A subagent cannot recover any of this from the conversation. So the writer leaves COVERAGE thin, fills it by inference (breaking "adding nothing"), or the orchestrator patches it afterwards, outside reconcile (K06.1). Distinct from K04.1 (prompt wording improvised): a spec followed literally still omits these inputs. Distinct from K05.8 (values no role produces) and K06.4 (what "the user's language" means).
- Prediction: text: :100 lists no inputs; :151/:154 hand over three values; :165-192 never calls a writer. Simulation: give a writer subagent exactly kept, rejected and stop from this run. Its COVERAGE lacks the angle list, the HTTP 429 failure of round 07 (log.md:1177) and the framing deviations (log.md:20), and the report comes out in the items' language (English), not the user's (French).
- Locator: SKILL.v1.md:100, :151, :154, :165-192, :214, :237-241, :256-273, :286
- Fix idea: give the writer an explicit input list: the framing block, the counters and state, the failures list, coverage per angle and per part, the language, the log path and, in COMPLETE, the idea's versions and the decisions. Make the COMPLETE pseudocode end with the writer call.

### K09.5 Judge lifetime unpinned: a persistent judge (continued by message) dedups from memory, drifts and compacts [A4]
- From: C09.5
- Goal: G4, G2
- Mechanism: :48 and :205 require a fresh generator every round, so that the exclusion list, not an agent's memory, carries what is covered. For the judge, :48 says only "separate subagents" and :60 "in one call" per round. In Claude Code an orchestrator can keep a spawned subagent alive and send it each new batch (SendMessage to an in-process agent), which saves spawn cost. A persistent judge:
  - judges identity against its memory of every candidate it has seen, including rejected wording and its own merges, while the generator is excluded by the compact list only (K02.6's mismatch, now between list and judge memory);
  - grows its context every round until it compacts, after which its recall and strictness change;
  - is anchored on its earlier verdicts, the bias :46 cites for separating roles.
  A fresh judge each round has none of these problems. Nothing records the choice, so kept counts and the timing of closure and saturation differ between runs on the same input. Distinct from K04.2 (agent type and model unpinned) and K07.6 (call scheduling).
- Prediction: text: "fresh" appears for the generator only (:48, :205); no line says the judge is spawned anew per round. Simulation: orchestrator A spawns a new judge every round; orchestrator B keeps one judge from round 1 and sends it each batch. By round 8, B rejects as DUP candidates whose only twin is wording seen in an earlier batch but absent from the kept list, and B's round-8 kept count is lower than A's on the same batches.
- Locator: SKILL.v1.md:46, :48, :60, :205
- Fix idea: state that every role call is a new subagent that gets only its listed inputs (no continuation by message), and record the role-call IDs in the log.

### K09.6 Blanket "no other skill" ban is too broad (blocks skills needed to read evidence) and is enforced only by prose [A7]
- From: C09.6
- Goal: G1, G5 (also G3, G4, G7)
- Mechanism: every role prompt ends with "Do not invoke exclusion-exploration or any other skill" (:50). Stopping recursion needs only the first half. The second half bars every role from skills that some evidence requires: MCP servers whose instructions make a skill a mandatory prerequisite before their tools (in this session, the Figma server for use_figma), and document skills for the formats the description advertises (ERP exports, invoices, spreadsheets for "KPI drop"). A role then either breaks the role rule or reads the evidence badly or not at all: a generator on a design system returns zero, so the round is empty and the angle closes; a verifier marks a spreadsheet item "untestable". Meanwhile the ban that matters is only words: the Skill tool stays in role tool lists, and every role prompt carries the user's question, which contains this skill's own trigger cues. Nothing structural prevents the recursion :50 fears. Distinct from K07.8 (ambient instructions override role rules): here the role rule itself is over-broad, and its narrow intent is unenforced.
- Prediction: text: :50 bans all skills; plugin.v1.json defines no hook or agent that could enforce the narrow ban. Observable: role subagents in this run have the Skill tool, and the session lists skills whose descriptions demand loading (Figma's "MANDATORY prerequisite"). Simulation: EXPLORE "every inconsistency in our Figma design system": the generator, barred from the required skill, returns zero items or calls the tool without the skill; replayed with the skill allowed, it returns items.
- Locator: SKILL.v1.md:50; plugin.v1.json (no hook or agent definition)
- Fix idea: ban only exclusion-exploration and other orchestrating skills, and allow the skills a role needs to read evidence. Enforce non-recursion structurally, for example with a hook that refuses this skill inside a subagent.

### K09.7 Evidence reachability is asserted at framing, never probed from a role's tool set [A5]
- From: C09.7
- Goal: G5, G3 (also G4, G7)
- Mechanism: the orchestrator decides once, from its own view, whether evidence is "reachable" (:36). That decision gates the only early warning the user gets ("the report will contain leads, not confirmed causes"). Nothing tests it, and roles do not share the orchestrator's view: proxied or sandboxed sessions allow only listed hosts, so the official hosts the regulated-topic rule requires (:93-97) can be refused while others work; web tools can be deferred (listed by name until loaded), so one role concludes "no web" and returns "untestable" while another loads the tool and fetches. The run spends Phase 1 on the promise of verification and finds the gap only in Phase 2, item by item; statuses split by chance between "untestable" and "not verified (tool failure)", and in regulated topics every item lands in TO SETTLE. Distinct from K03.10 (what happens once checks fail: its early stop would still come after Phase 1), K03.5 (permission prompts), K04.2 (agent type) and K07.9 (surface definitions): the gap is the missing pre-flight probe.
- Prediction: observable in this session: many MCP servers fail with a proxy refusal ("no rule or network setting allows this host"), and WebFetch/WebSearch are deferred tools. This run's framing asserts web evidence "via les hôtes autorisés (github.com)" (log.md:7) with no recorded probe. Simulation: a regulated EXPLAIN (drug interaction) in a session whose allowlist lacks the official medicines database host: framing declares the web reachable, Phase 1 runs its rounds, then all checks fail or come back "untestable", and the report says "Nothing confirmed". One probe call would have triggered the "leads only" warning, or a request to add the host, before round 1.
- Locator: SKILL.v1.md:36, :78, :93-98 (no probe step; it belongs in section 2)
- Fix idea: at framing, spawn one probe subagent of the verifier's type that opens one sample of each evidence source (file, query, official URL). Record pass or fail in COVERAGE, warn the user or ask to add hosts before Phase 1, and tell each role which tools to use.

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
