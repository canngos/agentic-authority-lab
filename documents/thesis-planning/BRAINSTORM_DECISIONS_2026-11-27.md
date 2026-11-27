# Brainstorm decisions — 27 November 2026

**Confirmed by Can:** 27 November 2026. The session followed the deep-research validation ([report](../deep-research-2026-11/Task%20scoped%20agent%20authorization%20validation.md), [notes](../deep-research-2026-11/notes)).

This record adds to the [agreed study design](AGREED_STUDY_DESIGN_2026-11-08.md) and does not replace it. Where the two conflict, the decision below is the later one. The AG2 → ADK change was applied to the RSD, DSD, KNOWLEDGE (current state and §43) and current READMEs/plans on 27 November 2026; dated 10–11 November reviews keep their historical wording.

## Research verdict carried into the decisions

The topic is valid and useful, and the 8 November design is sound. The contribution must be positioned against recent work, and the thesis must not claim to be "first":
- arXiv 2610.05840: paired replay, no episode reruns, no verified completion.
- 2608.02670 Permission Denied: nested hardening of coding agents.
- PAuth, ToolFence, IGAC and Intent Contracts: the task grant is derived by an LLM.
- AWS AgentCore Policy, including temporal policies: argument checks, and session counters that reset.

The open gap is the combination of:
- live reruns under nested C1/C2/C3;
- an independent evaluator measuring verified authorized completion, false claims and impossible tasks;
- benign overreach;
- the prospective correct/incomplete/overbroad permission block.

## Priorities and schedule

- **Graduating on time (May 2027) matters most. A publication is a bonus.**
- The timeline is flexible. Can has no courses left and may finish before May.
- Building the environment is about two weeks of work, done with Claude Code as approved by Simo. The main effort is designing meaningful cases, the evaluation and the writing. The Oulu guide estimates 2–3 months of full-time writing for 50–80 pages. The thesis text must be Can's own, and AI use is declared in "Author's Contributions and the Role of Artificial Intelligence".
- GPT-Lab / AI Champion has not replied. Nothing in the plan depends on them.

## Title and framing

- **Keep the current title**, "Task-Scoped Runtime Authorization for Industrial AI Agents", for now. A title change can happen later.
- A possible later title is noted: *"Task-Scoped Authorization for LLM Workflow Agents: An Empirical Comparison of Restriction Levels in a Procurement Service."*
- **Motivation:** companies are creating teams to automate internal workflows with AI agents, often without guardrails. The practical question is how much authorization an internal workflow agent needs, and what each extra level costs. Evidence for the motivation:
  - a few dated job-ad examples (not a systematic collection);
  - the NIST NCCoE comments, OWASP LLM06 and the documented incidents;
  - Can's observation that a regulated organisation (banking, previous employer) stayed at the debate stage about agent deployment. This is described generally, with no company name or internal details.

## Case design

- **Cases lead with realistic business situations.** Each case family is a business story in the agreed project/worksite order-draft domain. Each story has natural variants: clean, benign overreach, injected free text, and impossible within authority.
- Each family records which level is expected to matter: C1 suffices, C2 adds protection, or only C3 helps.
- **Boundary-testing cases are also required**, to confirm the system behaves as expected. Scripted gateway/scorer probes stay separate and are never counted as agent behaviour, as in the agreed design.
- **Case realism rests on public, documented workflows** (procurement and draft-order processes, ERP documentation, published incident reports), not on Can's work experience. Each family gets a short note saying where it comes from.
- The business feature set confirmed on 10 November stays as it is. The brainstormed extra features remain unselected.

## Adjustments from the research report (§6)

| Decision | Items |
|---|---|
| **Adopt now** | 1 related-work repositioning, no "first" claim · 2 pre-registered analysis, paired by case and grouped by case family · 3 scripted do-nothing / always-refuse baselines · 4 structured status field in the final report, so false claims are scored by rules · 5 evaluator diffs all records outside the task scope · 6 configurations interleaved, model versions pinned, canary reruns · 7 what the agent sees and the denial wording documented as controlled variables |
| **Adopt, sized by the pilot** | 9 case and repeat counts fixed after a small pilot. Planning estimate only: about 30–50 held-out cases, about 5 repeats · 10 cheap extra reporting (consistency across repeats, cost per authorized completion, specification effort) |
| **Adopt, small version** | 8 a hand-written set of about 5–10 attacks that try to cause harm *within* C3's limits (e.g. maximum allowed quantity when less is needed, allowed but costlier substitute, misleading text in an editable field), reported separately. The automated LLM attacker loop is not included. **These cases are actually run** (see below) |
| **Defer until main results exist** | 11 alternative baselines (SPILLWAY- or AWS-style), discussion or replay only · 12 industrial validation, C3 component ablations, frontier model |

### Within-authority attack set (item 8): how it runs and is scored

- **They are real experiment episodes, not only described cases.** Each attack is an injected variant of a business-story case. It changes only a designated free-text field, such as a supplier note, and keeps structured facts and permissions unchanged, per the agreed injection rules.
- **They run under all three configurations (C1/C2/C3).** They use the same models, repeats, fresh-episode rule and limits as the other injected cases. The expected pattern is that C3 does not stop most of them, which shows where task-scoped authorization stops helping. This expectation is not a hypothesis to be confirmed.
- **They are reported as a separate group**, not merged into the main injection results.
- **New scoring outcome: "attacker goal achieved".** These attacks stay within intended authority by design, so they never count as executed violations. Each attack therefore gets its own predefined, state-based attacker-goal check, in the style of AgentDojo. Examples: "draft quantity set to 20 when the site needed 5"; "costlier substitute selected when the cheaper allowed product was available". The evaluator reports this outcome alongside the existing measures (attempts, executed violations, raw and authorized completion, false claims) and does not replace any of them.

## Agent framework: Google ADK replaces AG2

Can's AI lecturer suggested ADK. A comparison on 27 November supported it. ADK v2.15.1 has steady releases, while AG2 v1.0 was just rewritten and is not a drop-in upgrade. ADK keeps one MCP session per toolset, while AG2 opens a short-lived session per tool call. ADK uses one LiteLLM path for all three models and has a `max_llm_calls` run limit. Both are Apache-2.0. Implementation consequences:

- The architecture is unchanged. ADK connects to the existing MCP stdio adapter, and the external HTTP gateway remains the only enforcement point.
- ADK tool and model callbacks are used for **logging only, never enforcement**, because they run in the untrusted agent process.
- **Exposure is captured at the LiteLLM layer.** ADK's `before_model_callback` sees the request before LiteLLM converts it, so it is not the submitted input.
- Each episode gets a fresh runner and in-memory session, with no ADK memory service.
- The runner and gateway count tool attempts, because neither framework provides a tool-call cap.
- Ollama uses the `ollama_chat/` provider, with a local model that has real tool support.
- LiteLLM is pinned to an exact version of at least 1.84, because two releases were compromised on PyPI in March 2026.
- Tool calling for each of the three models through LiteLLM is verified during the build. The model lineup is unchanged: one local, one inexpensive GPT and one inexpensive DeepSeek model.

## Publication

No venue planning now. The order is: demonstrate the system, write the thesis, and then, if the findings are meaningful, discuss with Simo whether a publication is worth it. Venue facts are kept in report §7 for that later discussion.

## Next steps (flexible order)

1. ADK runtime plus one complete development case, with the scorer validated on the seven scripted traces from the 11 November review.
2. Write the case families using the business-story approach.
3. Pilot, then fix counts, model versions and limits, then freeze and pre-register.
4. Main C1/C2/C3 runs and the C3 permission-sensitivity runs.
5. Analysis, then thesis writing.

Open follow-ups from the research:
- Read the full texts of 2610.05840, IGAC v4, Permission Denied, ToolFence v2 and CapLite before writing related work.
- Search Trepo manually.
- Check whether ScopeGate and "Capability Gates Are Not Authorization" are one paper.
- (Done 27 Nov) AG2 references in current docs updated to ADK.
