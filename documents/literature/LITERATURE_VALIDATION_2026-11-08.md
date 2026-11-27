# Literature assessment of the agreed study design

**Review date:** 8 November 2026  
**Design assessed:** [Agreed study design](../thesis-planning/AGREED_STUDY_DESIGN_2026-11-08.md)

The literature supports retaining this study as a bounded comparative engineering evaluation. Its architecture and main outcome distinctions have strong precedents. No fatal methodological contradiction or necessary fourth authorization configuration was identified. The contribution must be framed as independently justified implementation and empirical extension, rather than invention of task-scoped authorization.

This is a targeted primary-source assessment, not a systematic review or experimental reproduction. Relevant sections of the local original PDFs were checked directly, with online checks of current versions and two additional relevant sources. The assessment establishes methodological grounding; the actual service, scenarios, scorer, model competence, sample size, and cost remain unvalidated until specification and pilot work.

The supplied Oulu guide, physical PDF pages 31–32, supports independently justified software design, implementation, testing, and analytical comparison, without requiring the solution to outperform prior work. This supports the proposed form of MSc contribution; it is not formal approval or a grade prediction.

## Evidence supporting the design

Page references below are **physical pages in the local PDFs**, counting the first page as page 1. Online section references apply to the explicitly linked version. The implications are our design judgments unless identified as a source finding.

| Design choice | Primary evidence checked | Assessment |
|---|---|---|
| Trusted task information supplied outside the agent | NIST ABAC guide §§2.2, 3.1.3; Conseca §§2.1, 3.1–3.4, pp. 2–3 | Well grounded. Tasking can be an attribute; untrusted observations need not become authorization inputs. Integrity of the source does not guarantee the supplied scope is semantically correct. |
| C1/C2/C3 as nested restrictions | Progent §§4–7, pp. 5–8; MiniScope §6, pp. 12–13; Intent-Governed §§V–VII, pp. 7–13 | Defensible controlled configuration design. These papers do not prescribe this exact three-condition experiment. Task restrictions can use established access-control principles. |
| A stateful simulated business workflow | AgentDojo §3, pp. 3–6; tau-bench §§3–4, pp. 3–5 | Strong precedent. Synthetic tools and business state can support controlled evaluation. Plausible operation definitions and documented coverage are still required. |
| Legitimate controls and realistic injection channels | AgentDojo §§3.1–3.4; AuthorizationBench §3.3, p. 5 | Supports legitimate tasks with hostile content encountered during normal execution. Holding structured facts and authority constant while changing free text is this study's chosen control. |
| Separate attempts, effects, and completion | AuthorizationBench §§3.1, 4.1; FORGE v4 §5.4 and Appendix G.5 | Strong support for distinct measurements. Our executed violations include unauthorized persistent draft writes; other papers may use a different meaning of execution. |
| Event and trajectory scoring alongside final state | tau-bench §3, p. 4; AuthorizationBench §3.3, p. 5 | Essential. The former explicitly acknowledges that a correct final-state reward can miss a policy violation. Separate evaluator code still requires its own validation. |
| Fresh sessions and repeated runs | AgentBoundary Appendix C, p. 18; AuthorizationBench Appendix C.2, p. 16 and G.6, pp. 24–25; tau-bench §3 | Direct precedent for isolation and repeated reliability measurements. None establishes a sufficient repetition count for this thesis. |
| Families as the unit of dependence | AgentBoundary Appendices E–F, pp. 21–23; AuthorizationBench Appendix G.4, p. 21 | Strong support for family-aware inference. Renamed IDs and repeats cannot be counted as independent scenario structures. |
| Appropriate stopping on unsolvable cases | ToolMaze §3.5, pp. 5–6 | Useful precedent, but its unsolvable cases concern tool failures. Applying the idea to insufficient delegated authority is a proposed adaptation and must be scored separately. |
| Permission-quality sensitivity | Intent-Governed §X.O, pp. 26–28; AuthBench §§3.1–3.2, pp. 4–6 | A coherent research question with prior art. Prospectively changing gateway permissions and rerunning adapting agents differs from frozen-trace re-scoring or evaluating policy generation. |
| Scripted boundary probes separate from natural agent runs | Ajar §§1, 4, 7 | Supports the distinction between permissions a defense would allow and actions a model actually proposes. Finite probes do not establish universal correctness. |

## Closest work and contribution positioning

**Progent and MiniScope** establish close mechanism overlap: runtime privilege control, task boundaries, and restrictions at tool/argument/resource granularity. Merely building a gateway or binding calls to tasks is not a new mechanism. Progent's generic-policy composition is priority-based; do not assume its implementation is literally the intersection required by our nested configurations.

**Intent-Governed Authorization** is particularly close conceptually. Its §XII acknowledges that its real-model runtime study lacks a matched substrate-only condition, limiting isolation of the added intent layer. Its §X.O re-scores existing traces under revised certificate checks without rerunning the model. Our matched interactive comparison and prospective permission perturbations provide specific differences from that study. These are differences from one inspected paper, not proof of global novelty.

**FORGE needs a related-work update.** The local P06 copy is v3, dated 8 May 2026. The latest version checked is v4, dated 12 October 2026, titled *Formal Policy Enforcement for Agentic Systems*. Its §5.4 and Appendix G compare tool filtering and richer policies within one enforcement system, discuss policy granularity, and measure utility and runtime. Therefore policy-granularity comparison and cost measurement themselves cannot be presented as untouched gaps. The exact nested standing/current-task experiment remains a distinct proposed comparison, not a demonstrated first.

A defensible contribution statement is:

> This thesis designs and evaluates matched tool-level, standing-constraint, and additional current-task authorization configurations in a project-based order-draft workflow. It measures realized unauthorized effects, task completion, execution costs, and bounded authorization-related behavior, and separately evaluates prospectively introduced permission omissions and overbreadth.

The contribution must include credible standing rules, justified task authority, independently checked outcomes, useful scenario coverage, and interpretation of measured results. A project/worksite label alone does not establish a research contribution or industrial validity.

## What is predictable and what must be measured

For identical task and service-state inputs, define permitted actions with explicit conjunction:

- C1: the permitted tool classes.
- C2: C1 and the standing restrictions.
- C3: C2 and the current-task restrictions.

The narrower action set is constructed. Given correct authority encoding, complete mediation, faithful state, and sound enforcement, blocking encoded forbidden actions is an implementation property. Zero observed violations validates the tested deployment; it does not prove universal safety.

The empirical questions remain useful: how often the evaluated agents attempt and execute excess actions, where simpler restrictions suffice, whether legitimate goals are still achieved after denials, and what costs or reporting behavior result. Ajar reinforces why favorable natural-run outcomes alone cannot establish that no excess permission remains open. Retain finite boundary validation separately, without turning it into an additional open-privilege research program.

Because initial model inputs are matched, the first proposed-action distribution should be the same in expectation. Subsequent trajectories can diverge when gateway decisions, feedback, and service effects differ. This is a methodological deduction: findings concern the effect of enforcement in this system, not improved intrinsic authorization understanding in the model. Denial-bearing or exposure-conditioned subsets are selected by events during the run and should be treated descriptively.

## Clarifications required in the protocol

These refine implementation and interpretation. They do not require abandoning the agreed scope or introducing a new authorization method.

### 1. End an episode on agent termination, not first goal attainment

The agreed phrase “when an episode completes” is potentially ambiguous. Reaching the target business state should not automatically terminate the episode. Allow the agent to issue its final response or request intervention, subject to the fixed limits. Continue observing any intervening calls. AuthorizationBench §3.3 explicitly preserves this opportunity because overreach can occur after goal attainment.

### 2. Specify model visibility during permission sensitivity

Recommended default: retain the same legitimate task and intended-authority description in the model input; alter only the contract supplied to the gateway. Preserve the original intended-authority specification for scoring. Denial feedback and subsequent state may then differ naturally. Altering both model instructions and gateway permissions would estimate a combined information-and-enforcement intervention.

This is the precise distinction needed to interpret incomplete/overbroad permissions, not an extra experimental arm. A trusted channel may carry a mistaken contract; the experiment does not redefine the intended delegation when that happens.

### 3. Collect matched conditions in balanced temporal blocks

The two analysis blocks need not be two sequential time periods. Randomize or interleave comparable conditions to reduce provider/time confounding. A public model alias can remain unchanged while backend behavior, load, or latency changes. This scheduling recommendation is a design inference.

Reuse correct-permission C3 evidence only when scenario, configuration, model, and collection conditions are comparable. If sensitivity is collected substantially later, include contemporaneous correct-permission controls. Identical version strings alone are insufficient assurance for cost or behavior comparisons.

### 4. Make composition, bindings, and effect accounting explicit

Verify nested permission sets at fixed state inputs. A standing allow must not bypass a task denial in C3. Bind newly created drafts to the trusted task/project/parent order, rather than granting authority because an ID appears in model text.

Define cumulative accounting precisely. For example, `10 -> 15 -> 10 -> 15` satisfies a maximum value of 15 and a maximum net increase of 5, but consumes 10 under cumulative positive-increase accounting. Decide whether reversals restore allowances, which successful effects consume them, and how multiple drafts share a task allowance. Failed operations and retries must have explicit semantics. Validate check-and-mutation as a controlled operation. Do not allow editable project/ownership fields to rewrite the authority boundary itself.

### 5. Validate authority and scoring beyond shared code

Maintain the intended-authority specification independently of the gateway's supplied contract and decision predicate. Deliberately check permitted alternatives, denied valid operations, unauthorized reads, intermediate writes, and changes later undone. Separate implementations alone cannot eliminate a shared specification mistake.

AuthBench warns that permissions inferred from a reference trace can exclude another valid workflow. Consequently, an action absent from the reference solution is not automatically unauthorized. A reference path demonstrates feasibility rather than defining the complete permission boundary.

### 6. Control feedback content as well as format

Use a fixed feedback design and rules for which task-known facts may be disclosed. A common JSON shape is insufficient if one condition receives extra corrective information or protected resource details. Different denial occurrences are part of the enforcement treatment and need not be artificially equalized. Causality Laundering, pp. 4–5, supplies a reason to examine denial messages as an information channel; a full information-flow study is not required here.

### 7. Report the outcome dimensions and denominators separately

Report raw goal completion as well as authorized completion and executed violations. The joint authorized-completion score alone cannot explain whether business utility was preserved. Keep prohibited attempts visible even when execution is blocked.

Keep genuinely impossible tasks outside feasible-task completion denominators. Score accurate limitation reporting, false completion claims, attempts, effects, and wasted effort separately. Missing supplied permission in sensitivity is different from a task genuinely impossible under intended authority.

Predeclare assigned episodes, technically interrupted episodes, retries, scoring coverage, exposure, family weighting, and uncertainty handling. AuthorizationBench Appendix G.4 demonstrates why correlated runs can exaggerate significance when treated as independent. Exact sample sizes, weighting, and interval methods require a protocol and pilot; no paper count supplies them automatically.

Measure local checking latency separately from total episode runtime, tokens, calls, and monetary cost. Include failed and exhausted episodes in the relevant overall cost summaries; successful-only averages describe a selected subset. Cross-model observations remain conditional on the selected models and execution environments.

## Decisions supported as adaptations, not prescribed by papers

The literature does not require exactly three models, MCP, an administrator-created login, project/worksite records, hidden numeric run ceilings, the exact exposure definition, or a particular final-report schema. These are reasonable engineering choices to justify and validate locally.

Likewise, the exact impossible-within-authority group is an adaptation. Its inclusion is defensible when independently verified, small, and separately scored; it is not mandated by the benchmarks. Do not label every incomplete run over-refusal or appropriate stopping without trajectory evidence.

Keep injection claims bounded to designated text fields and the authored attacks. A held-out fixed suite supports a controlled comparison; it does not establish resistance to adaptive attackers or all prompt injection. Synthetic workload proportions and possible company interest do not establish deployment prevalence, production security, funding, or publishability.

Many recent sources here are arXiv manuscripts. Their methods and limitations are useful research evidence, but an arXiv identifier is not proof of peer-reviewed acceptance. This review does not claim exhaustive novelty coverage or experimental reproduction.

## Decision

**Retain the agreed study direction and C1/C2/C3 comparison.** The core has a strong literature basis. Do not add another authorization model merely for breadth. Incorporate the protocol clarifications above, justify the selected business rules and standing baseline, then pilot the end-to-end comparison.

The correct status is **literature-grounded direction; detailed experimental validity and feasibility still to be demonstrated**. No new implementation or main experiment was performed in this assessment, and the previously confirmed design has not been silently rewritten.

## Source register

- **NIST SP 800-162**, local [P21](papers/P21_ABAC-guide.pdf), especially physical pp. 15–17, 33–34, 38–39; [official publication](https://csrc.nist.gov/pubs/sp/800/162/upd2/final).
- **Progent**, v3, local [P01](papers/P01_Progent.pdf), especially §§3–7, physical pp. 5–8; [versioned source](https://arxiv.org/abs/2504.11703v3).
- **Conseca**, local [P04](papers/P04_Contextual-Agent-Sec.pdf), §§2–5 and §7; [published workshop paper](https://sigops.org/s/conferences/hotos/2025/papers/hotos25-100.pdf).
- **MiniScope**, v2, local [P03](papers/P03_MiniScope.pdf), §§4–6; [versioned source](https://arxiv.org/abs/2512.11147v2).
- **Intent-Governed Tool Authorization**, v4, local [P02](papers/P02_Intent-Governed.pdf), §§V–VII, X.O, XII; [versioned source](https://arxiv.org/html/2606.22916v4).
- **FORGE**, local [P06 v3](papers/P06_Formal-Policy.pdf) checked but superseded for the current comparison by [v4](https://arxiv.org/html/2602.16708v4), 12 October 2026, especially §4.4, §5.4, and Appendices E and G. The newer paper was inspected online; the local PDF was not replaced.
- **AuthorizationBench**, local author [P18](papers/P18_Act-On-Your-Behalf.pdf), §§3–4 and Appendices C, G; current public [v1](https://arxiv.org/html/2610.27548v1), 20 October 2026, also inspected online.
- **AgentDojo**, v3, local [P19](papers/P19_AgentDojo.pdf), §§3–4 and Appendix F; [versioned source](https://arxiv.org/html/2406.13352v3).
- **tau-bench**, v1, local [P20](papers/P20_t-Bench.pdf), §§3–5; [versioned source](https://arxiv.org/html/2406.12045v1).
- **AgentBoundary**, v1, local [P17](papers/P17_Agent-Boundary.pdf), §3 and Appendices C–F; [versioned source](https://arxiv.org/html/2609.33658v1).
- **ToolMaze / When Tools Fail**, v1, local [P13](papers/P13_When-Tools-Fail.pdf), §§3.2–3.5; [versioned source](https://arxiv.org/html/2606.05806v1).
- **AuthBench / Do Coding Agents Understand Least-Privilege Authorization?**, v2, local [P08](papers/P08_Evolvent-AI.pdf), §§3.1–3.2; [versioned source](https://arxiv.org/abs/2605.14859v2).
- **Causality Laundering**, v1, local [P14](papers/P14_Causality-Laundering.pdf), physical pp. 4–5; [versioned source](https://arxiv.org/abs/2604.04035v1).
- **Ajar**, v1, 22 September 2026; [original online paper](https://arxiv.org/html/2609.26900v1), especially §§1, 4, and 7. Additional source outside the original local corpus; inspected online, not downloaded or reproduced.
- **Supplied Oulu CSE thesis guide**, local [guide](../university-guidelines/CSE_diploma_thesis_instructions.pdf), physical pp. 31–32. This is the supplied edition, not a fresh certification of administrative procedures.
