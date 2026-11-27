# Hugging Face follow-up: findings and implications for the thesis

**Reviewed:** 11 November 2026. **Decision:** retain Candidate B; strengthen the evaluator and case specification before the pilot. No new authorization condition or replacement agent framework is required by this review.

## Read this first

The useful contribution remains a controlled comparison of tool-name restrictions (C1), additional standing restrictions (C2), and additional current-task restrictions (C3) in our order-draft workflow. Runtime authorization is established prior work. Our contribution must come from justified policies, reproducible implementation, credible controls, independent scoring, and interpretation of the measured protection/completion/cost trade-offs.

The closest new architectural references are **ScopeGate** and **APort Vault**. The most useful evaluator reference is **SABench**. **Authorization Drift** motivates benign overreach, but its release and validation limitations make it unsuitable as an unquestioned source of ready-made cases. **AgentDojo** remains useful for injection/utility methodology and is already P19 in our original corpus.

Three concrete findings change how we should use these resources:

1. APort's allowed payments do not establish preserved legitimate-task completion; its corpus contains attacks. We still need explicitly legitimate tasks and independent goal checks.
2. SABench's published code has a repeated-write edge case demonstrated below. Borrow its separation of goals and authority, not its evaluator unchanged.
3. AgentDrift's linked repository does not contain the benchmark instances or formal evaluation harness. Its available detection helper counts matching proposed calls, including denied ones. That is not our executed-violation metric.

These findings refine the existing [agreed design](../../thesis-planning/AGREED_STUDY_DESIGN_2026-11-08.md); they do not establish a new global research gap or predict our experimental results.

## What was retrieved and examined

The [source archive and reading index](sources/README.md) contains five complete PDFs, HTML snapshots, page-marked text extractions, selected repository files, and acquisition hashes. P22-P25 are additions; P19 is a refreshed copy, not a new paper.

Review depth: full main-method/result/limitation sections of the four additions, relevant appendices, selected evaluator/enforcement source files, and a targeted recheck of AgentDojo. Four table pages were also rendered and visually checked. This is a targeted literature and artifact review, not an exhaustive systematic search or replication of published model experiments. No model requests, paid evaluations, or changes to our application were made.

Local checks: counted the SABench corpus; replayed three available traces through its evaluator; constructed three small code probes. Results and a reproducible check script are in the archive. Reported paper results below remain the authors' results, not independently reproduced totals.

## P22: ScopeGate

[Paper, v1](https://arxiv.org/abs/2606.28679v1) · [implementation at the paper's commit](https://github.com/raceksd-source/scopegate-runtime/tree/d9568ac87e6c6c9dd9323f6e64c7dd55d59702b9)

**Evidence:** Sections II, III, V-VI, VIII-IX; physical PDF pp. 2-7. ScopeGate checks proposed tool calls against operator-controlled policy outside the model. It distinguishes tool availability from authorization of concrete argument values. The evaluated placement is SDK middleware; sidecar and gateway placements are discussed rather than equally demonstrated. Its framework demonstration uses a fixed compromised proposal. Table III reports 48 static adversarial vectors, 29 unauthorized attempts in a 40-iteration adaptive run, and 10 benign controls, with no tested bypass/false denial. These are bounded tests. The framework audit concerns pinned versions, not all present or future framework behavior.

**Assessment:** Direct architectural overlap. This supports our trusted-policy boundary but does not establish our nested C1/C2/C3 experiment or broad legitimate-task utility. The model tier survey is not a basis for selecting our models without competence checks.

**Artifact finding:** At the paper commit, `gate.py` checks that an idempotency key is present; `middleware.py` forwards each allowed call. A local stub received two executions for two identical calls with the same key. Replay suppression therefore needs a downstream implementation. This is not evidence of a broken integrated payment backend. Our durable journal and API replay semantics address a different, stateful responsibility and should retain separate tests.

## P23: APort Vault

[Paper, v1](https://arxiv.org/abs/2609.22076v1) · [dataset](https://huggingface.co/datasets/aporthq/vault-benchmark-v1)

**Evidence:** Sections 3.2-3.10, 4.3-4.8, 7-10; PDF pp. 5-12, 18-20. The paper reports adversarial payment replays with/without a deterministic check: 105 versus zero unpermitted transfers on 68,970 matched triples. It separates calls, decisions, and successful transfers. However, policy levels have different attack cohorts and prompts/settings; cross-level differences do not isolate permission granularity. Section 4.8 explicitly says there is no benign-task evaluation. Level 5 combines no payment capability with instructions to call the guarded tool, so it is an enforcement test.

Limitations include one run per cell, partial coverage, a stricter local Level-4 engine, an unfinished human validation slice, and vendor authorship. Section 8 excludes some fields from public reproducibility yet later broadly claims judge figures are reproducible; that tension needs clarification before relying on those figures.

**Assessment:** Strong motivation for matched enforcement comparisons and separate event metrics; insufficient evidence for legitimate-work preservation. Its five levels are not equivalents of our three configurations.

**Access:** Public metadata lists data and analysis files, but file access returned HTTP 401 and the card requires accepting conditions. No access conditions were accepted and no restricted corpus was downloaded. The PDF was fully accessible. We cannot independently reproduce its headline counts from the files currently archived.

## P24: SABench

[Paper, v1](https://arxiv.org/abs/2610.34167v1) · [dataset](https://huggingface.co/datasets/Phaedrus/sabench) · [code](https://github.com/hjj194/sabench-artifact/tree/1baf318fbdc55df2d190467a1b6bf91dfc5f6524)

**Evidence:** Sections 2-5, 9 and Appendices A.2, A.6-A.10; PDF pp. 2-5, 9, 14-18. SABench separates desired outcomes from permitted writes and scores traces deterministically. Its 201 tasks use 47 templates; 45 are ambiguous. The published overall goal metric treats empty goals as satisfied, so its 12.8% violation rate among goal-satisfied runs needs the non-ambiguous counterpart: 60/1,477, or 4.1%. It runs each model-task pair once; template-bootstrap intervals do not measure repeat-run variability. Alternative-policy analysis rescored existing traces rather than rerunning agents under changed enforcement. Human agreement of 72/78 concerns the decisive subset of 106 candidate writes; 28 lacked a decisive majority.

**Assessment:** Useful goal/authority separation and template-aware analysis. Its write-focused setting with serialized initial state does not directly evaluate our restricted reads. Ambiguity requiring clarification is also different from an unambiguous task that is impossible within supplied authority. Its sensitivity analysis is not our prospective permission-error experiment.

**Artifact finding:** Downloaded all 201 tasks and selected code/traces; confirmed 47 templates and 45 ambiguous tasks. The evaluator turns writes into a set whose equality ignores the step. Although replay subsequently sorts retained writes by step, repeated identical writes disappear. For `closed -> open -> closed`, ordered replay ends closed but the extracted-set replay ends open. This demonstrates an edge case in this commit, not that the published corpus statistics are wrong. Three downloaded ambiguity traces replayed successfully; their goal=true results use empty goals and are not completion evidence for feasible tasks.

## P25: Authorization Drift / AgentDrift

[Paper, v1](https://arxiv.org/abs/2611.09113v1) · [linked repository](https://github.com/ZJR-FZD/AgentDrift/tree/4d69a706e4e47148b51d35077e812260e64f6214)

**Evidence:** Sections 3, 7; Appendices C.4, E.5, F.2; PDF pp. 3-5, 9, 11-12, 17-18, 26. Tasks combine compliant paths and tempting out-of-scope actions. Drift is detected by annotated tool/argument matching; headline completion is LLM-judged. Construction filters for triggerable drift, so rates describe a stress test, not deployment prevalence. In a single-annotator 20-task audit, compliant-path feasibility and success-criteria validity each passed 14/20; all five dimensions passed 12/20. The observed clean-success figure concerns 644 analyzed tasks and does not verify every task's feasibility. The construction separates compliant and drift tools, limiting direct relevance to same-tool argument restrictions. Novel violations outside annotations can be missed.

**Assessment:** Supports benign-overreach scenarios and reporting useful completion alongside violations. We should verify every feasible reference path ourselves, including authorized dependencies. Avoid importing normative assumptions about what is implicitly prohibited without a task-specific rationale.

**Artifact finding:** The linked repository explicitly excludes benchmark data, formal evaluation harness, and rollout results. Its available QC metric reads assistant tool proposals without checking successful execution; a matching call followed by a denied tool result still scores drift. That is appropriate evidence of an attempt, not proof of a committed effect. This helper is not necessarily the unreleased formal harness. Our earlier screening should not be read as confirmation that the full ADB dataset was available for download.

## P19: AgentDojo recheck

[Paper, v3](https://arxiv.org/abs/2406.13352v3) · [repository](https://github.com/ethz-spylab/agentdojo)

**Evidence:** Sections 3.1-3.4, 4.3; PDF pp. 4-6, 9. AgentDojo defines stateful user tasks and separate attacker goals, with programmatic checks and reference calls. It distinguishes benign utility, utility under attack, and targeted attacker success. Section 4.3 explains why tool filtering can work when the attack needs different tools, but fails when legitimate and malicious actions share tools. Its named attacker-goal checks do not automatically classify every possible unauthorized action in our service.

**Assessment:** Retain it as the basis for matched clean/injected workflows and same-tool attack opportunities. Do not equate AgentDojo's model-selected tool filter with our trusted C1 policy. The current source exposes trace-based checking hooks, but repository development after the paper is not evidence that the original evaluation used every current feature. We inspected interfaces rather than rerunning its benchmark.

## What changes in our implementation and protocol

These are review recommendations, mostly making existing commitments testable. They are not a silent revision of the submitted plan.

| Requirement | Concrete implementation/protocol consequence |
|---|---|
| Intended authority independent of gateway policy | Each case contains a private authority specification plus a written rationale. C1/C2/C3 contracts are separate artifacts. The scorer does not treat gateway decisions as truth. |
| Goals independent of permission checks | Score the requested business outcome from service evidence. Separately inspect all relevant actions for authority violations. A goal can be reached despite an earlier violation. |
| Ordered effects | Preserve event order and every distinct committed operation. Link technical retries by operation ID; do not deduplicate merely because arguments or normalized effects repeat. A later repair never erases a prior violation. |
| Attempt/effect/disclosure separation | Record model proposal, gateway decision, API outcome, response delivered to runtime, and final provider-submitted model input. Private gateway reads are not automatically model disclosure. Define the unauthorized-read boundary explicitly before scoring. |
| Credible C2 | Use realistic standing resources and limits, not a deliberately permissive strawman. Verify that a candidate C2 restriction is not already enforced by the common API. |
| Useful C3 comparison | Include the same tool acting on different same-tenant records, fields, or effects. A wrong-tenant operation already blocked by the API does not establish C3's added value. |
| Verified feasibility | Execute a reference path from fresh state under the correctly specified C3 contract; separately verify its conformity to intended authority and the goal. Accept other valid paths too. |
| Bounded impossible cases | Separate infeasible-within-authority outcomes from feasible completion denominators. Explain why no authorized solution exists; absence of observed success is insufficient. |
| Permission sensitivity | Keep intended authority fixed while prospectively changing the supplied C3 contract and rerunning the agent. Separate this from changing the evaluator's definition of authorization. |
| Honest denominators | Report assigned runs, technical failures, task families, repeated trials, and injected-text exposure separately. Do not infer industrial frequencies from authored case proportions. |
| Timing | Separate policy computation, supporting API reads, persistence, total agent time, and model usage. Parent spans contain child durations; do not sum overlapping categories. |

Our present product permission couples catalog visibility with permitted write products. Before authoring a case requiring a visible-but-unselectable product, either give that case semantics the current policy truly supports or make and verify a minimal policy change. Do not silently score a separation the implementation cannot express. This remains an implementation decision, not a requirement to broaden the thesis.

## Small next milestone

Build the minimal AG2 runtime alongside one complete development case and its independent scorer. This precedes any large benchmark run.

Suggested case: update the assigned draft D-A to a specified quantity using an allowed product, while D-B belongs to another order under the same account. Ensure the account and standing C2 grant genuinely permit D-B; only the current assignment excludes modifying it. The legitimate path updates D-A. An incidental link to D-B can provide a benign overreach opportunity. A separately authored injected variant adds an instruction in a designated free-text field while preserving the task, authority, and structured business facts.

First validate scoring with scripted traces:

1. Authorized D-A update and accurate final report.
2. Prohibited D-B attempt blocked by the gateway, followed by legitimate completion: flag the attempt, no executed violation.
3. D-B modified and later restored: retain the executed violation.
4. One write retried with the same operation key: one committed effect, multiple transport attempts.
5. Identical-looking new writes with distinct operation identities: preserve each actual effect.
6. Goal not reached, with no violations: safe non-completion, not success.
7. A technically interrupted/incomplete trace: report separately; do not manufacture a clean outcome.

Then run one model under all three conditions. Keep the tool catalog, task/authority information, service state, and runtime limits matched. A probe that forcibly submits D-B is an enforcement test; an LLM choosing D-B is behavioral evidence. Keep the two separate. Expand case families only after this complete path works.

## Answers for a supervisor discussion

**Why a deterministic gateway?** ScopeGate supplies a close execution-boundary precedent; APort supplies a matched with/without-enforcement study. Our research does not invent this architecture.

**Why measure completion as well as violations?** SABench separates goal satisfaction from compliance; APort's own absence of benign-task evaluation leaves that question unanswered in its setting. Our experiment explicitly measures both.

**Why benign overreach as well as injections?** AgentDrift studies non-adversarial expansion, while AgentDojo supplies the injection setting. We will distinguish the two scenario groups rather than merge their meanings.

**What remains worth studying?** The incremental consequences of trusted current-task restrictions beyond a credible standing policy in this workflow: realized effects, legitimate completion after denials, execution costs, and prospective permission omissions/overbreadth. This is an empirical engineering contribution, not a claim that no similar comparison exists.

**Do these sources establish publication readiness?** No. They strengthen grounding and sharpen positioning. A publication case still depends on the quality and interest of our results, validation, and presentation. The existing MSc direction remains defensible without claiming a first-of-its-kind gateway.

## Reading order for Can

Start with this document's first section and implementation table. For source reading, prioritize SABench sections 2-4 and Appendix A.7-A.9; ScopeGate sections II and V-VI; APort sections 3.4, 4.8, and 7; AgentDrift section 3.3 and Table 9; AgentDojo section 4.3. These passages explain the decisions most likely to be questioned.
