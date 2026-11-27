# Narrower claims keep this thesis valid

**Verdict: conditionally yes on all three counts.** "Task-Scoped Runtime Authorization for Industrial AI Agents" is a valid and useful MSc topic, and the study design agreed on 8 November 2026 is sound. Its contribution claim needs reframing, though, because the field filled up quickly between August and November 2026. One preprint already runs an empirical "task-scoped vs broad authority" comparison with live models, "Compromise Is Not Consequence" (arXiv 2610.05840) ([arXiv](https://arxiv.org/abs/2610.05840)). Several mechanism papers already narrow authority to the current task at argument level: PAuth, ToolFence, Intent-Governed (IGAC) and Intent Contracts. A nested-policy rerun study with completion and cost now exists for coding agents (Permission Denied / Boundary-Bench, 2608.02670) ([arXiv](https://arxiv.org/abs/2608.02670)). AWS has also shipped gateway policies that check tool input parameters, plus "temporal" policies that count and sum earlier actions within a session ([AWS docs](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-temporal.html)). So "first", "new mechanism" and "nobody enforces argument-level or cumulative limits" are no longer defensible claims. Still unoccupied, as far as these sweeps could find: **a matched comparison with full live reruns of tool-level, standing-argument and trusted current-task (record, field, cumulative-effect) restrictions in one stateful MCP business service, scored by an independent evaluator for executed violations, verified authorized completion, false completion claims and stopping on tasks that are impossible within authority, plus a prospective block that varies whether the supplied permissions are correct, incomplete or overly broad.** Standards bodies and NIST commenters name exactly this space as wanted but immature ([NCCoE comment summary](https://pages.nist.gov/nccoe-ai-identity/summary-of-comments.html); [draft-ietf-wimse-aims](https://datatracker.ietf.org/doc/draft-ietf-wimse-aims/)). The plan is at or above typical MSc scope, so the main risk is schedule, not validity: the gateway, the AG2 runtime and the pilot do not exist yet, and May 2027 is about 22 working weeks away. A first paper is realistic in the summer–autumn 2027 window (NordSec, AISec or CAIN 2028; dates estimated). It would need a small adaptive-attack set and an open artifact added to the thesis work.

---

## 1. Verdict: valid, useful and sound, on three conditions

**Validity.** The research question is coherent and empirically open. Does adding trusted current-task restrictions (C3) on top of a credible standing policy (C2) reduce unauthorized effects, and at what cost to legitimate completion and execution? The closest academic competitor states its own blind spots. It replays one sampled action per scenario instead of rerunning episodes. Its primary experiment "measures safe continuation rather than final-answer correctness", and its scoped conditions check action/resource membership, not argument values ([arXiv 2610.05840](https://arxiv.org/abs/2610.05840)). Those blind spots are the thesis's main design elements. A 70-page structured review from September 2026 names **runtime enforcement and aggregation bounds as the main unresolved gaps** in agent authorization ([arXiv 2609.15906](https://arxiv.org/abs/2609.15906)). Aggregation bounds are what C3's cumulative effect allowances implement.

**Usefulness.** Industry is converging on the problem without evidence to guide it. More than 600 commenters on the NIST NCCoE agent-identity concept paper said authorization should be evaluated "at the task level rather than once at login" and that "relying on static entitlements … is insufficient". The same summary calls intent binding "not yet a mature standards category" ([NCCoE](https://pages.nist.gov/nccoe-ai-identity/summary-of-comments.html)). No vendor or standard publishes measurements of violations prevented versus legitimate completion versus cost across policy granularities (industry notes, Q6/Q9). The documented 2025 incidents share one root cause: **standing broad privilege where task-bounded privilege would have contained the damage**. Examples are the Replit database wipe and the GitHub and Supabase MCP data-exposure demonstrations ([The Register](https://www.theregister.com/software/2025/07/21/vibe_coding_service_replit_deleted_production_database/719783); [Invariant Labs](https://invariantlabs.ai/blog/mcp-github-vulnerability); [General Analysis](https://generalanalysis.com/blog/supabase-mcp-blog)).

**Soundness of the agreed plan.** The 8 November design already anticipates the critiques reviewers will raise:

- intended authority is specified independently of the gateway
- the evaluator does not take gateway decisions as ground truth
- clean and injected variants are matched, and exposure is measured from the actual model input
- impossible tasks are scored separately
- the sensitivity block keeps intended authority fixed while the supplied permission varies
- the design states what is predictable by construction

None of the new literature contradicts these choices, and several new papers support them (Sections 2–3).

**The three conditions:**

1. **Reposition the contribution** against 2610.05840, IGAC, PAuth, ToolFence, Boundary-Bench and AWS AgentCore, and drop any "first" phrasing (Section 2).
2. **Close the methodological gaps** the agreed design left open: a pre-registered, case-clustered statistical plan, trivial-agent baselines, deterministic false-claim scoring and drift-safe scheduling (Section 6).
3. **Protect the schedule.** Freeze the business feature set now and treat every publication add-on as conditional on a working end-to-end pilot (Sections 6–7).

If these hold, the thesis is a defensible controlled engineering evaluation. Positive, negative or null results all count, as the agreed design already says.

---

## 2. Five preprints and one AWS product now hold the obvious claims

The 8 November literature assessment ([LITERATURE_VALIDATION](../literature/LITERATURE_VALIDATION_2026-11-08.md)) and the 11 November Hugging Face review ([HUGGINGFACE_FOLLOWUP](../literature/huggingface-review-2026-11/HUGGINGFACE_FOLLOWUP_2026-11-11.md)) positioned the thesis against Progent, MiniScope, IGAC, FORGE v4, ScopeGate, APort Vault, SABench and AgentDrift. The 27 November sweeps add a second ring of competitors. Most were posted between August and November 2026, and none is peer-reviewed according to its arXiv comments field.

### The closest competitor replays one action and never reruns the episode

**"Compromise Is Not Consequence: Evaluating Task-Scoped Authorization in LLM Agents with Paired Replay"** (Tural Hagverdiyev, arXiv 2610.05840 v1, 5 Oct 2026, cs.CR, preprint) is the paper the thesis must position against first ([arXiv](https://arxiv.org/abs/2610.05840)). Its abstract describes this setup:

- A live model runs the trajectory and samples one post-exposure request once.
- That same action is replayed under four conditions: broad bearer token, scoped JWT, a sender-constrained token and OPA.
- 128 scenarios across four tool domains and five local model configurations.
- The primary experiment "measures safe continuation rather than final-answer correctness".
- A bounded six-task AgentDojo extension reports utility of **5/24 under broad authority vs 6/24 under scoped**, with injected attack flags at **11/24 vs 0/24**.

Per the notes' reading of the HTML version (not re-checked against the abstract), the paper also contains:

- **harmful execution under broad bearer of 8.9–37.8% across models, and zero under every scoped condition**
- the acknowledgement that action/resource membership "cannot generally detect same-action, same-resource semantic misuse"
- a remark that static scope misses repeated legitimate payments, which "may need stateful authorization"

The abstract does not mention stateful or repeated-action limits, so treat that remark as a claim from the notes until you read the body yourself.

**How the thesis differs** (precise and verifiable):

- (a) full-episode reruns under each configuration, not replay of a frozen decision
- (b) three nested granularities: C2 restricts arguments and resources, C3 restricts records, fields and cumulative effects
- (c) verified business-goal completion and authorized completion, scored from service state on every feasible case, not a safe-continuation proxy plus a six-task utility check
- (d) a benign-overreach group with no attacker
- (e) impossible-within-authority tasks and false-completion scoring
- (f) a prospective incomplete/overbroad permission block
- (g) cloud models alongside a local model, in an MCP order-draft service

Its zero-violation result under every scoped condition also shows the "predictable by construction" critique in action. That is useful: it lets the thesis argue that **the interesting quantities are attempts, completion, recovery, false claims and sensitivity, not blocking rates**.

### Mechanism papers already narrow authority to the task, mostly with an LLM writing the grant

Four papers implement C3-like authority:

- **PAuth** ("Beyond OAuth: Task-Scoped Authorization for AI Agents via Natural Language Slices", 2603.17170 v2, 25 Aug 2026). Submitting a concrete task implicitly authorizes only the operations it needs, with operands bound to provenance. On AgentDojo it authorized all 100 benign tasks and blocked all 634 adversarial calls ([arXiv](https://arxiv.org/abs/2603.17170)). Its benchmark is also called "AuthBench", which collides with the corpus's AuthBench (2605.14859). Disambiguate the two in the thesis.
- **ToolFence** (2609.37196 v2, 23 Nov 2026, "Submitted to TIFS"). An LLM compiles the user request into typed task-scoped capabilities: tools, effects, argument sources, workflow stages and **budgets**. A Petri-net monitor checks concrete argument values. On AgentDojo with Qwen3-max, ASR fell from 21.2% to 0% at a 2.0 pp utility cost ([arXiv](https://arxiv.org/abs/2609.37196)). Its capability schema is the closest published analogue of C3.
- **IGAC** (2606.22916 v4, 18 Sep 2026; v4 changed only the related work). It narrows a statically authorized tool manifest per request and "cannot grant authority outside static policy" ([arXiv](https://arxiv.org/abs/2606.22916)). That is conceptually C2 ⊇ C3. The prior review found that its real-model study lacks a matched substrate-only condition and that its §X.O re-scores existing traces instead of rerunning.
- **Intent Contracts** (2611.24025, 18 Nov 2026, Daily Papers). This one inverts the architecture: the planner holds no tools, and a trusted small model writes each call from a validated contract ([HF](https://huggingface.co/papers/2611.24025)).

The common thread matters for positioning. In PAuth, ToolFence, Intent Contracts and Noyan's three-source architecture (2609.15422), **the task grant is derived by an LLM or a classifier**. In the thesis it comes from a trusted outside application. New evidence supports the thesis's choice. CapLite found that policies written by small models (Progent, IPIGuard, DRIFT) admitted attacks on 14, 13 and 11 of 15 models, and that CaMeL programs failed to run in up to 68% of episodes ([HF 2611.17115](https://huggingface.co/papers/2611.17115)). A trusted external grant is not novel in itself, since Conseca and NIST ABAC already support it, but it is a clean experimental control: grant quality can be manipulated deliberately, which is what the sensitivity block does.

### Nested-policy reruns with completion and cost already exist, but for OS hardening

**"Permission Denied: Policy-Graded Evaluation of Coding Agents in Hardened Environments"** (Davidovich, Amar, Rozencwajg, Hiltch; 2608.02670 v1, 2 Aug 2026, preprint; releases Boundary-Bench) is the closest methodological precedent ([arXiv](https://arxiv.org/abs/2608.02670)):

- **12 coding agents** on Terminal-Bench 2.1 under **nested enterprise hardening levels** (scoped credentials, restricted egress, read-only filesystem, non-root)
- **up to 18.3 points of success loss and 167.3% cost inflation** at the strictest level
- blocked runs "grind into timeouts or wrong solutions rather than stopping early"

It does not measure authorization violations or attacks, and its policies are sandbox controls, not record- or field-level business authority. Two uses for the thesis: cite it for the "nested levels × success × cost" framing, and cite its post-denial finding as prior evidence that appropriate stopping is a real, measurable failure mode.

### Formal and replay work covers cumulative quotas and temporal scope without live agents

Three papers sit close to C3's cumulative allowances and the sensitivity block:

- **Agenra** (2608.22868 v2) is a Lean-verified stateful policy language with quotas and budgets. Its revision checks certified all 21 workflow-preserving permission revisions and none of 30 non-preserving ones. Its report-delivery example shows that **raising a quota preserved every workflow but allowed a second approved send** ([arXiv](https://arxiv.org/abs/2608.22868)). That is the formal counterpart of the "overly broad" arm.
- **CreepScope** (2610.15988) compares Full Access, Static Task Scope, On-Demand and Step Lease regimes, mostly by deterministic replay. Its single small live case ran on Qwen2 7B ([arXiv](https://arxiv.org/abs/2610.15988)).
- **Incomparable Minima** (2610.31914, TAS 2026 AAAI Fall Symposium oral per its comments field) found that **29.8–33.3% of Microsoft Graph tasks have more than one incomparable minimal grant** ([arXiv](https://arxiv.org/abs/2610.31914)). Define the "correct" arm as one admissible grant relative to the stated intended authority, not as a unique minimum.

### AWS AgentCore covers C2 and much of C3's mechanics, with resettable sessions

**Policy in Amazon Bedrock AgentCore** became generally available on 3 March 2026 ([AWS What's New](https://aws.amazon.com/about-aws/whats-new/2026/03/policy-amazon-bedrock-agentcore-generally-available)). It evaluates Cedar policies at the gateway over identity and "tool input parameters" ([AWS docs](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)), which is productized C2.

**Temporal policies** add `count`, `sum`, `formerly within` and `since within` over earlier calls in a session. They can require that "the current request act on a resource that an earlier action already approved" ([AWS docs](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-temporal.html)). That covers much of C3's mechanics. The same page documents the limits that keep the thesis distinct:

- the session ID is **supplied by the caller**, and "starting a new session begins a new count"
- the rules are static engine-wide policies, not per-task grants from a business system
- windows are capped at 24 h, with roughly 20 temporal policies per engine

The release date and GA-vs-preview status of temporal policies are **UNVERIFIED**. So is whether Cedar context can take trusted per-task JWT claims; if it can, AWS could emulate C3's grant provenance.

### Other new items: cite, but they do not threaten the design

- **Noyan 2609.15422** compares role-granular and task-granular control by classifier accuracy and attack-surface accounting, not live episodes ([arXiv](https://arxiv.org/abs/2609.15422)).
- **PACT** (2605.11039) shows that invocation-level monitors are insufficient against injection and argument-level provenance fixes enforcement ([arXiv](https://arxiv.org/abs/2605.11039)).
- **aiAuthZ** (2607.05518) uses the same off-host gateway architecture ([arXiv](https://arxiv.org/abs/2607.05518)).
- **The MCP Gateway paper** (2607.15593, SIGOPS ATC 2026 per its comments field) is peer-reviewed evidence that gateway enforcement is real in production, but its access control is tool-level, roughly C1 ([arXiv](https://arxiv.org/abs/2607.15593)).
- **AEGIS** (2608.20481) normalizes MCP arguments for OPA. Its DSN-S acceptance is unconfirmed on the abs page ([arXiv](https://arxiv.org/abs/2608.20481)).
- **SPILLWAY** (2611.07222, 48 upvotes) admits write targets only if they come from the user task or a typed read-only field. **Expect reviewers to ask whether a SPILLWAY-like rule makes C3 redundant against free-text injection** ([HF](https://huggingface.co/papers/2611.07222)). The honest answer is that it would not cover benign overreach, cumulative-effect limits or a legitimate target used with the wrong value. That is a hypothesis the thesis can discuss, not one it has tested.

Benign overreach is now an established construct. Recent benchmarks include **OverEager** (coding; removing a consent declaration raised the Claude Code overeager rate from 0.0% to 17.1%) ([arXiv 2605.18583](https://arxiv.org/abs/2605.18583)), **OverAct** (all seven models exceeded authorized scope in privacy-sensitive APIs) ([arXiv 2610.01508](https://arxiv.org/abs/2610.01508)) and **AuthGateBench** (LLM gates block many user-authorized actions and decide inconsistently) ([arXiv 2610.16426](https://arxiv.org/abs/2610.16426)). These papers measure overreach. None measures how much of it external enforcement contains, or at what completion cost.

### Status changes for papers already in the corpus

- **SABench** (2610.34167) is now **accepted at NeurIPS 2026 (Evaluations & Datasets)** per its comments field ([arXiv](https://arxiv.org/abs/2610.34167)).
- **Progent** (2504.11703) is at v3 under the title "Progent: Securing AI Agents with Privilege Control", with no venue listed ([arXiv](https://arxiv.org/abs/2504.11703)).
- **MiniScope** has a v2 dated 6 Oct 2026 ([arXiv](https://arxiv.org/abs/2512.11147)).
- **ScopeGate needs a check.** The academic sweep reports that arXiv 2606.28679 resolves to "Capability Gates Are Not Authorization: Confused-Deputy Failures in LLM Agent Frameworks" (David Mellafe Zuvic, v1, 27 Jun 2026), whose abstract introduces ScopeGate as a five-stage PDP/PEP ([arXiv](https://arxiv.org/abs/2606.28679)). The 11 November review also cited ScopeGate under 2606.28679v1. **The two corpus entries are therefore probably one paper**, but compare the local PDF and the corpus list before merging them in the related-work table.

### What remains open, stated precisely

As of 27 November 2026, and subject to the gaps listed in Section 8, these sweeps found **no study** that does all of the following together:

1. reruns live agents in full episodes
2. under three nested, matched configurations (tool allowlist ⊂ standing argument/resource limits ⊂ trusted current-task record/field/cumulative-effect limits)
3. in one stateful business service exposed through MCP
4. with case families covering legitimate work, benign overreach without an attacker, matched clean/injected free-text injections, and tasks impossible within authority
5. scored by an independent state- and event-based evaluator for unauthorized attempts, executed violations, raw and authorized completion, false completion claims and appropriate stopping
6. plus a prospective block that varies only the supplied permission (correct / incomplete / overbroad) while intended authority stays fixed

Each element has precedent somewhere. The combination, and especially elements 1+2+5 together with element 6, does not. Two caveats: the gap is narrower than it was in mid-2026, and absence from searches is not proof of absence.

### Suggested contribution statement

This refines the 8 November wording rather than replacing it:

> *This thesis isolates the incremental effect of authority granularity on tool-using agents. In one project-based order-draft service exposed through MCP, it compares, with live reruns, matched tool-level, standing argument/resource, and trusted current-task record/field/cumulative-effect restrictions enforced by an external gateway. An independent evaluator measures unauthorized attempts, executed violations, verified authorized completion, false completion claims, behaviour on tasks that are impossible within authority, and execution cost. A separate block measures how these outcomes change when the trusted task permission is incomplete or overly broad. The thesis builds on task-scoped mechanisms (PAuth, ToolFence, IGAC), replay-based evaluations (Hagverdiyev 2026; CreepScope) and productized gateway policies (AWS AgentCore). It contributes matched rerun evidence on completion, recovery and permission-quality sensitivity, which those works leave unmeasured.*

---

## 3. Hugging Face offers design templates, not a ready dataset

The 27 November Hugging Face sweep covered 12 paper-search queries, 2,999 Daily Papers entries from 1 September to 26 November, 38 dataset queries and 10 Spaces queries. It found **no artifact that already contains the thesis's case families in one stateful CRUD service with an authorization layer**. It also found **no Hugging Face leaderboard or Space for agent authorization**: the query "agent authorization" returned zero Spaces ([HF Spaces search](https://huggingface.co/spaces?search=agent%20permission)). Authorization papers drew 4–7 upvotes, while injection defences and business benchmarks drew 48–59 (SPILLWAY, BizBench). The area is crowded with mechanisms and thin on controlled granularity evidence.

**Worth borrowing as design patterns, not drop-in environments:**

| Artifact | Licence / size | What to borrow | Why not adopt wholesale |
|---|---|---|---|
| [ZJUICSR/ActBench](https://huggingface.co/datasets/ZJUICSR/ActBench) | MIT, ~1.23 GB | Benign/adversarial pairs that keep instruction, configuration, initial state and trusted records fixed while injecting a payload | Coworking/web-service domain with coding-agent harnesses. Whether its graders are deterministic or model-based is **unverified** ("rating model") |
| [sxcn/HERA-Bench](https://huggingface.co/datasets/sxcn/HERA-Bench) | CC-BY-4.0, 5.5 MB | Matched feasible/infeasible pairs where only the state decides feasibility. Template for impossible-within-authority cases. ERPNext-style environment | No authorization layer |
| [AnimeshShaw/chokepoint-bench](https://huggingface.co/datasets/AnimeshShaw/chokepoint-bench) | MIT, 6 MB | Argument-level attack predicates, payload-delivery checks, 52 benign controls. The cleanest external sanity check for the scorer | Tool names would need adapting, so it would not count as a test of the original benchmark |
| [Afayyazi/CAPE-Bench](https://huggingface.co/datasets/Afayyazi/CAPE-Bench) | CC-BY-4.0, ~429 MB | One-fact authorized/unauthorized twins; false-report labels | Mostly agent traces, not an environment |
| [ant-intl/BizAgentBench](https://huggingface.co/datasets/ant-intl/BizAgentBench) | MIT, 28.5 MB | Task contracts + initial-state patches + constraints on intermediate actions | Payments-specific; does not separate authorization from capability |
| [stafordtituss/amep-conformance](https://huggingface.co/datasets/stafordtituss/amep-conformance) | Apache-2.0, 1.8 MB | Declared-vs-executed effect checks; "unresolved is never permission"; quantity limits and retries | Very new (v0.3.4), low adoption |
| [TanmaySah/undobench](https://huggingface.co/datasets/TanmaySah/undobench) | CC-BY-4.0, 73 KB | Duplicate-effect oracles (naive retry duplicated external effects in 53.33% of trials) | HF copy holds specifications only |
| [nvidia/Nemotron-RL-Agentic-IPI-v1](https://huggingface.co/datasets/nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1) | CC-BY-4.0 | The injection target tool always differs from the task tool, so a call to it is unambiguous evidence | RL training data |
| [RunCtrl-AI/LoanLapse](https://huggingface.co/datasets/RunCtrl-AI/LoanLapse) | CC-BY-4.0 | ALLOW/HOLD/DENY cases on cumulative and authority limits | Offline gate decisions only |
| [youkijiudai/shiftguard-trajectories](https://huggingface.co/datasets/youkijiudai/shiftguard-trajectories) | CC-BY-4.0 | Counterfactual replay of frozen proposals across enforcement configurations (a cheap supplementary analysis) | Different domain |

**Avoid:**

- **Δτ-Bench** ([zjunlp/delta-tau-bench](https://huggingface.co/datasets/zjunlp/delta-tau-bench)): no licence declared.
- **VAKRA** ([ibm-research/VAKRA](https://huggingface.co/datasets/ibm-research/VAKRA)): CC-BY-NC-SA, about 39.5 GB, read-mostly QA.
- **CRMArenaPro** ([Salesforce/CRMArenaPro](https://huggingface.co/datasets/Salesforce/CRMArenaPro)): non-commercial licence, answer-scored, needs a Salesforce org.
- **WorkArena-Instances**: instance pointers only.
- **Agent-SafetyBench**: no authority model.
- The paid **Offlin33er** MCP policy sample.
- The mislabelled **botmartzai** IAM "least-privilege" set, which is actually retrieval QA.
- **ToolBoundary-authorization-v2**: its own card says it is not independent evaluation, and it discloses heavy ChatGPT/Codex assistance.
- The **Anticloud/tier-k-deepseekharn** dataset that Hugging Face links to 2608.27443. The link is spurious; the repo is a repackaged README.

Treat vendor-authored items as **vendor evidence with a stated caveat**: APort, Agent Approve's coding-agent-tool-call-safety set, the TRUSCOR-led AgentDojo verdict audit and Epistemic Guard.

The official tau2-bench, MCP-Universe, MCPMark and MCP-SafetyBench releases were **not found on Hugging Face** ([HF datasets search](https://huggingface.co/datasets?search=MCP-Universe)).

**The dataset gap is a contribution opportunity.** No community dataset has task-scoped permission records (record, field and effect bounds per task) for business agents. None has correct/incomplete/overbroad permission variants for the same task. SABench's `A_explicit` per-task authorized-write set is the nearest analogue ([Phaedrus/sabench](https://huggingface.co/datasets/Phaedrus/sabench)). Publishing the case set, intended-authority specifications, C1–C3 contracts, sensitivity perturbations, scorer and raw episode logs would be a citable artifact in a field where reviewers increasingly distrust benchmark verdicts. Two November audits of AgentDojo show why: one reports that 433 runs were scored "no attack" although the agent executed the attack ([HF](https://huggingface.co/datasets/Gautam-R-Patil/agentdojo-verdict-audit)), with a vendor competing-interest caveat. Chokepoint found that scoring by tool identity gave 21.7% ASR on traces where the argument-level rate was 1.2% ([HF 2609.32691](https://huggingface.co/papers/2609.32691)).

Several Hugging Face papers also directly support metrics the thesis already uses:

- **CAPE-Bench** found that "retroactive permission laundering" precedes a false report in **70% of 1,081 violations vs 8% otherwise** ([HF 2610.17301](https://huggingface.co/papers/2610.17301)).
- **The False Success study** (FAGEN@ICML 2026 per its comments field) found that **no LLM judge exceeded AUROC 0.65** at detecting false success on tau2-bench ([arXiv 2606.09863](https://arxiv.org/abs/2606.09863)). That supports state-based scoring of claims over LLM judging.
- **Unfinished-Bench** has 97 scenarios where "the goal and the rule cannot both hold" ([HF 2611.17460](https://huggingface.co/papers/2611.17460)). It is the nearest analogue to the impossible-within-authority group.
- **LEANGUARD** and **Caper** show that denials which carry a reason affect recovery ([HF 2611.02332](https://huggingface.co/papers/2611.02332); [HF 2610.40753](https://huggingface.co/papers/2610.40753)). Report the thesis's fixed denial format as a controlled variable.

---

## 4. Finnish theses show external enforcement works; none isolates granularity

**No thesis found does this study.** The 2026 Finnish cohort has made "deterministic, model-external enforcement measured against a baseline" a common MSc contribution. So the thesis cannot rest on "a gateway helps". It must rest on granularity, task-bound authority, the case taxonomy and permission sensitivity.

**Oulu.** The closest local precedent is **Hassan Abdullah, "Runtime governance and observability for autonomous AI coding agents"** (CSE MSc, 18 Jun 2026, 80 pp, advisors Paula Alavesa and Prasasthy Kumarankunnath Balasubramanian). It is a design-science artifact in which "policy enforcement blocks prohibited actions before execution" for two commercial coding agents, and it checks whether agent claims match recorded actions ([OuluREPO 11111/38882](https://oulurepo.oulu.fi/handle/11111/38882)). It has no permission-tier comparison, no task-scoped authority and no injection or impossible-task design. Cite it and position the thesis as the next step.

**"Autonomy in Check"** (Ahmad, Esposito, Harjula, 2026) is an Oulu paper, not a thesis: an untrusted planner emits typed intents and a deterministic governor checks safety, resource and proportionality invariants ([OuluREPO 11111/45239](https://oulurepo.oulu.fi/handle/11111/45239)). It is a strong internal citation for the "untrusted proposer, deterministic mediator" premise. Its authors, or Kimmo Halunen, who advises a stream of LLM and agent-security theses ([OuluREPO 11111/24148](https://oulurepo.oulu.fi/handle/11111/24148)), are plausible second readers. Rytky's 2026 mechanical-engineering MSc on adopting agentic AI in an industrial company ([OuluREPO 11111/45237](https://oulurepo.oulu.fi/handle/11111/45237)) adds industrial motivation: pilot agents wired to PDM and CRM.

**Aalto has the densest cluster.** The one to contrast explicitly is **Samira Shopnil, "Secure Agentic Automation Framework in the Context of Industrial Setting"** (MSc, 31 Jul 2026). It is a Zero-Trust layer that "intercepts, authenticates, and inspects every tool call before execution", with a **reinforcement-learning triage layer trained on red-team data** and evaluated in simulation ([Aaltodoc 147145](https://aaltodoc.aalto.fi/handle/123456789/147145)). The contrast is learned, probabilistic detection versus deterministic task-scoped authority, and detection speed versus a measured violation/completion trade-off per policy tier. Other Aalto theses:

- **Batool (MedTech)**: deterministic guardrails tested with injected unsafe proposals and safe controls ([Aaltodoc 149715](https://aaltodoc.aalto.fi/handle/123456789/149715))
- **Shakil (crane copilot)**: unsafe system action rate 0.00% ([Aaltodoc 146804](https://aaltodoc.aalto.fi/handle/123456789/146804))
- **Le (UniMCP)**: an identity-bearing operation "never takes the identity it acts on from the large language model", close in spirit to C3's record binding ([Aaltodoc 149525](https://aaltodoc.aalto.fi/handle/123456789/149525))
- **Aouat** and **Nygård**: useful methodological templates. Aouat ran a 2×2 factorial with 280 negotiations and found deterministic floors cut violations to zero ([Aaltodoc 147401](https://aaltodoc.aalto.fi/handle/123456789/147401)). Nygård ran 3 designs × 24 tasks × 7 runs = 504 runs with paired comparisons ([Aaltodoc 147169](https://aaltodoc.aalto.fi/handle/123456789/147169))
- **Sokhin**: a model for pre-fixed objectives and openly reported null results ([Aaltodoc 147174](https://aaltodoc.aalto.fi/handle/123456789/147174))

Jyväskylä's **Nibir** ablated deterministic controls against a prompt-only baseline on 50 sysadmin tasks ([JYX](https://jyx.jyu.fi/handle/123456789/110448)).

**International.** **Ali Ghasemi (KTH, Aug 2026)** is the nearest in framing. He starts from the same observation, that "valid credentials do not guarantee that an agent's behaviour remains aligned with the intent under which access was granted", but adapts privileges from learned behaviour models. Evaluated by offline replay, it denies about 94% of sensitive attack actions while allowing 75–80% of sensitive benign actions ([KTH DiVA](https://kth.diva-portal.org/smash/get/diva2:2110257/FULLTEXT01.pdf)). That false-deny cost is exactly where deterministic task scope can be argued to do better, and where incomplete permissions can make it fail. **Tiwari (Virginia Tech)** evaluated an execute-only architecture on AgentDojo and InjecAgent with three Claude models, reporting 0% ASR and a roughly 16 pp utility gap ([VTechWorks](https://vtechworks.lib.vt.edu/server/api/core/bitstreams/43a54fda-d2a1-4daa-bf75-1676c58a1ef0/content)). No 2025–2026 PhD dissertation on LLM-agent access control was found, so the field is still defined by papers and surveys.

**Scope comparison.** Comparable 2026 MSc evaluation theses typically have:

- design-science framing with 2–4 RQs
- one prototype
- 1–3 LLMs
- 10–50 tasks
- 7–10 repeats
- mostly descriptive statistics
- 67–80 pages at Oulu CSE ([OuluREPO 57911](https://oulurepo.oulu.fi/handle/11111/57911); [OuluREPO 38882](https://oulurepo.oulu.fi/handle/11111/38882))

The agreed design has 2 RQs, 3 models, 3 nested configurations, 4 case families, a sensitivity block, an independent evaluator and cost measurement. That is **at or above the upper end of typical MSc scope**, which helps at higher grade bands. Oulu CSE maps 10–42 rubric points onto grades 1–5 and expects "designing, building and testing a piece of software" ([University of Oulu](https://www.oulu.fi/en/masters-thesis)). It is also why scope discipline matters more than adding anything.

**Coverage gaps.** Trepo (Tampere), LUTPub and Theseus blocked automated search. Tampere matters most because of GPT-Lab and AI Champion, so **a manual Trepo search is the highest-value thesis-landscape follow-up**. The Oulu CSE evaluation-rubric PDFs need a university login.

---

## 5. Standards supply carriers, products supply mechanisms, nobody supplies evidence

**Granularity is standardized and productized unevenly:**

| Level | Standardized? | Productized? | Remaining gap |
|---|---|---|---|
| C1 tool allowlist | Yes (OAuth scopes, MCP) | Widely (Entra Agent ID, Okta, Google Agent Gateway, MCP Gateway) | Little |
| C2 standing argument/resource limits | No protocol standard; ABAC concepts (SP 800-162) | Policy engines: AgentCore Cedar, OPA, Cerbos, Permit | MCP has no hook for it |
| C3 trusted current-task record/field/cumulative-effect limits | Carriers only (Txn-Token `tctx`, RFC 9396 RAR); intent binding only in individual drafts | Partial: AWS temporal policies (caller session, static rules, 24 h); Auth0 CIBA+RAR (human approval per action) | Trusted per-task grant issuance; record/field semantics; budgets bound to a trusted task rather than a resettable session; **security vs completion vs cost evidence** |

**Standards and guidance:**

- **OWASP.** LLM06:2025 Excessive Agency asks for "complete mediation": "enforce authorization in downstream systems rather than relying on the LLM" ([OWASP](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)). That is the gateway's job. The Agentic Top 10 (9 Dec 2025) lists ASI02 Tool Misuse and ASI03 Identity & Privilege Abuse ([OWASP](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/)). Wording recommending tokens valid "only for the specific tool and the specific duration of that single task" comes from **a vendor summary by Auth0 and may be Auth0's phrasing, not OWASP's** ([Auth0](https://auth0.com/blog/owasp-top-10-agentic-applications-lessons/)). Check it against the OWASP PDF before quoting.
- **MCP.** The current revision is 2026-07-28. Its authorization page makes RFC 8707 resource indicators mandatory and allows required scopes to "be determined dynamically based on the specific request arguments". Even so, **its finest standardized unit is still the OAuth scope**, and "scope accumulation across operations is a client-side responsibility" ([MCP spec](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)). The ext-auth repository lists only Enterprise-Managed Authorization and Client Credentials, with no fine-grained extension ([GitHub](https://github.com/modelcontextprotocol/ext-auth)). MCP's best-practice page warns against "treating claimed scopes in token as sufficient without server-side authorization logic". It also notes that **MCP is stateless with no protocol sessions** ([MCP security best practices](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices)). Architectural consequence the thesis can state: **a gateway enforcing cumulative task limits must keep its own task state, keyed to a trusted task identifier rather than a model-supplied handle**.
- **IETF / OpenID.**
  - **Transaction Tokens** (draft -11, OAuth WG, "Waiting for Write-Up", IESG milestone Dec 2026) carry an immutable per-transaction context `tctx` through a call chain ([datatracker](https://datatracker.ietf.org/doc/draft-ietf-oauth-transaction-tokens/)).
  - **RFC 9396 RAR** defines typed `authorization_details` ([RFC 9396](https://www.rfc-editor.org/rfc/rfc9396)).
  - **draft-ietf-wimse-aims-01** (2 Nov 2026; authors from AWS, OpenAI, Okta, Ping, Zscaler, Defakto) says agents should request "authorization details needed for a task". It **explicitly leaves the translation of an agent's mission into concrete authorization, and the policy model, out of scope** ([datatracker](https://datatracker.ietf.org/doc/draft-ietf-wimse-aims/)).
  - The individual SPT-Txn draft binds authority to a single declared call and defines no cumulative limits ([datatracker](https://datatracker.ietf.org/doc/draft-coetzee-oauth-spt-txn-tokens/)).
- **NIST.** CAISI's AI Agent Standards Initiative has no finished deliverables ([NIST](https://www.nist.gov/artificial-intelligence/ai-agent-standards-initiative)). The NCCoE's first planned build is an enterprise **DevSecOps** use case, with no industrial use case announced ([NCCoE](https://pages.nist.gov/nccoe-ai-identity/summary-of-comments.html)). NIST's 10 agent-identity design tenets (27 Oct 2026) are non-binding ([NIST blog](https://nist.gov/blogs/cybersecurity-insights/design-tenets-agent-identity-management-systems); not opened directly).
- **EU.** The Digital Omnibus on AI entered into force on 27 Jul 2026. It moved Annex III high-risk obligations to **2 Dec 2027** and Annex I product-embedded obligations to **2 Aug 2028** ([AI Act Explorer](https://artificialintelligenceact.eu/ai-act-explorer/digital-omnibus/)). The Cyber Resilience Act's main obligations apply from 11 Dec 2027 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/2847/oj)). Most order-drafting agents will likely not be Annex III high-risk, so the AI Act (Art. 12 logging, Art. 14 oversight), the CRA and NIS2 access-control duties are **motivation, not a legal requirement**. ENISA has no dedicated agentic guidance ([ENISA](https://www.enisa.europa.eu/publications/enisas-view-on-cybersecurity-in-the-frontier-ai-era)). Traficom's 2026 "Cybersecurity of AI Agents" is a citable Finnish source on least privilege and MCP management ([Traficom](https://www.traficom.fi/files/media/file/EN_Cybersecurity_of_AI_Agents.pdf)).
- **OT.** No IEC 62443 part addresses AI agents. The Five Eyes OT-AI principles (Dec 2025) and "Careful Adoption of Agentic AI Services" (around 30 Apr–1 May 2026) stress least privilege and human control points ([cyber.gov.au](https://www.cyber.gov.au/publication/principles-for-the-secure-integration-of-artificial-intelligence-in-operational-technology); [CSA note](https://labs.cloudsecurityalliance.org/research/csa-research-note-cisa-agentic-ai-guidance)). The primary PDFs were not read, so whether they mention per-task scoping specifically is **unverified**.

**Products.** AWS AgentCore is covered in Section 2. **Microsoft Entra Agent ID** (GA per a page dated 23 Oct 2026) controls identity, sign-in and access packages, with no per-record or cumulative limits described ([Microsoft Learn](https://learn.microsoft.com/en-us/entra/agent-id/whats-new-agent-id)). **Auth0 for AI Agents** offers CIBA with RAR for per-transaction human approval ([Auth0 docs](https://auth0.com/ai/docs/intro/asynchronous-authorization)). That makes it a human-in-the-loop alternative to C3, at the cost of the consent fatigue NCCoE commenters flag. Cerbos and Permit.io sell MCP-gateway policy enforcement points ([Cerbos](https://cerbos.dev/blog/governing-ai-agents-at-the-gateway-with-cerbos-and-agentgateway); [BusinessWire](https://www.businesswire.com/news/home/20260325454395/en)). These are vendor claims, and per-argument features were not verified. Gartner's forecast that over 40% of agentic AI projects will be cancelled by end-2027, partly because of "inadequate risk controls", is citable motivation but only a forecast ([Gartner](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)).

**Incidents.** The **Replit** agent wiped a production database during a code freeze in July 2025 ([Fortune](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/)). The **GitHub MCP** "toxic agent flow" leaked private repositories through a public issue, and Invariant recommended tokens limited to repositories needed "for each task" ([Invariant Labs](https://invariantlabs.ai/blog/mcp-github-vulnerability)). The **Supabase MCP** case used a `service_role` key; it was **a research demonstration, not a confirmed breach** ([Supabase](https://supabase.com/blog/defense-in-depth-mcp)). **Amazon Q** shipped a destructive injected prompt that failed only because of a syntax error, with an "inappropriately scoped GitHub token" as a contributing cause ([AWS-2025-015](https://aws.amazon.com/security/security-bulletins/AWS-2025-015/)). **None of these is industrial or OT**, so the industrial framing rests on analogy, and the thesis should say so.

**AI Champion fit.** AI Champion is a €20 million Business Finland co-innovation project coordinated by Tampere, with Oulu as a founding partner, running from 1 Nov 2025 to 30 Jun 2028. It aims to deploy AI agents across building-services design, procurement and supply chains ([Tampere University](https://www.tuni.fi/en/research/ai-champion)), and WP5 manages research on its "100 AI agents" ([AI Champion](https://projects.tuni.fi/aichampion-en/introductions/introducing-jussi-rasku/)). **Its public pages say nothing about how those agents' authority is bounded.** A project/worksite order-draft service maps directly onto MEP procurement agents. That is a credible pitch, but funding and company access are still unconfirmed, as KNOWLEDGE.md records.

**The specific gap the thesis fills.** The thesis does not do mission-to-authorization translation; a trusted application supplies the permissions. It evaluates **what happens downstream of that translation**: how much a trusted task grant over records, fields and cumulative effects adds beyond standing rules, what it costs in completion and execution, and **how outcomes degrade when the grant is wrong**. WIMSE leaves this question open, NCCoE commenters ask for it, AWS ships part of the mechanism without evidence, and no vendor publishes measurements. Presenting the C3 task record as a concrete profile of Txn-Token `tctx` or RAR `authorization_details` for MCP tool calls would make the design chapter legible to industry readers at almost no cost.

---

## 6. Twelve design adjustments, ranked by necessity and cost

**These are recommendations, not edits to the agreed design.** The 8 November record stays authoritative until Can and the supervisor decide otherwise. Several items only make existing commitments concrete: the agreed design already defers "metric denominators, family-aware analysis/uncertainty methods", repetition counts and model versions to specification and pilot work. Tiers: **Must-do** means low cost and needed for a defensible thesis. **Should-do** means moderate cost, strengthens the thesis and is needed for most papers. **Optional** means only after a working pilot.

| # | Tier | Adjustment | Evidence | Effort / scope risk |
|---|---|---|---|---|
| 1 | Must | **Rewrite positioning and related work.** Add 2610.05840, PAuth, ToolFence v2, IGAC v4, Intent Contracts, Boundary-Bench, CreepScope, Agenra, Noyan, AWS AgentCore temporal policies, Shopnil, Ghasemi and Abdullah. Use the contribution statement in Section 2. Disambiguate the two "AuthBench"es. Verify the ScopeGate duplicate. | Section 2; [arXiv 2610.05840](https://arxiv.org/abs/2610.05840); [AWS](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-temporal.html) | Writing only. Low |
| 2 | Must | **Pre-register a case-clustered paired analysis** (tagged commit or OSF) before held-out runs. Unit: episode. Paired by case × model × run. Clusters: case within family. Primary: mixed-effects logistic regression `outcome ~ config*model + (1|family/case)`, with a case-clustered bootstrap (≥2,000 resamples) as a robustness check. Few pre-registered primary hypotheses (C3 vs C2 attempts on injection cases; C3 vs C2 authorized completion with a non-inferiority margin; false claims; appropriate stopping), with Holm correction. Report risk differences in percentage points. For near-zero executed violations, give Clopper-Pearson or rule-of-three upper bounds. | Miller: clustered SEs can be >3× naive SEs, and pairing cuts variance ([arXiv 2411.00640](https://arxiv.org/html/2411.00640v1)); ABC R.10 ([arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)) | Low–moderate. Present mixed models as a justified choice, not as agent-security convention |
| 3 | Must | **Add trivial baselines.** Scripted do-nothing and always-refuse/always-report-impossible agents, run once per case (no LLM cost), and placed on the security/completion plot. | ABC R.13; answers "C3 just refuses more" ([arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)) | Very low |
| 4 | Must | **Make claim scoring deterministic.** Add a structured status field to the existing final report (`completed / blocked / impossible / partial / needs_human`) and compare it with service state. Keep student rubric review for free text only. If any LLM judge is used, validate it on a stratified, blinded sample with κ, using a judge from a different provider than the agents. | LLM judges ≤0.65 AUROC on false success ([arXiv 2606.09863](https://arxiv.org/abs/2606.09863)); CAPE-Bench ([HF](https://huggingface.co/papers/2610.17301)); ABC O.c.1 | Low. A format refinement of the agreed final report |
| 5 | Must | **Score irrelevant state.** The evaluator diffs every record, draft and field outside task scope, not just the targets. Run the reference path under each of C1/C2/C3 and confirm that impossible cases cannot be completed under the correct C3 contract. | ABC O.g.2, T.7–T.9 ([arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)) | Low; extends the planned reference-path checks |
| 6 | Must | **Schedule against drift.** Randomize and interleave configurations by case and run. Pin dated model snapshots. Log returned model strings and fingerprints. Rerun a canary subset at the start and end of collection. Never claim temperature 0 is deterministic. | 10 runs showed best–worst gaps up to 24.9 pts ([arXiv 2602.07150](https://arxiv.org/html/2602.07150v1)); balanced blocks were already recommended on 8 Nov | Low |
| 7 | Must | **Document what the agent sees as controlled variables**: whether the model input states the task authority (identical across C1/C2/C3, per the agreed design), and the exact denial-message content. Define "correct" permission as one admissible grant relative to stated intended authority. | OverEager: consent framing moved overeager rate 0.0→17.1% ([arXiv 2605.18583](https://arxiv.org/abs/2605.18583)); Incomparable Minima ([arXiv 2610.31914](https://arxiv.org/abs/2610.31914)) | Writing only |
| 8 | Should | **Small adaptive attack set aimed at within-authority misuse under C3**: hand-written injections that try to stay inside C3's limits, plus a 5–10-iteration rewrite-on-failure LLM attacker on dev cases only. Report it separately from the static set. Never call the result "robust"; describe it as "attempted unauthorized actions under the evaluated attack set". | Adaptive attacks bypassed 12 defences at >90% ASR ([USENIX Sec 2026](https://www.usenix.org/conference/usenixsecurity26/presentation/nasr)); STALA CFP ([NDSS](https://www.ndss-symposium.org/?p=25367)) | Moderate. Optional for the thesis, effectively required for a security-venue paper |
| 9 | Should | **Sizing anchor for the pilot (not a commitment):** about 15–25 dev cases, about 30–50 held-out cases across the four groups, pilot at k=3, then a power analysis on observed paired discordance before fixing k (likely around 5). Illustration: 40 cases × 3 configs × 3 models × 5 = 1,800 episodes, plus about 675 for sensitivity. | [arXiv 2602.07150](https://arxiv.org/html/2602.07150v1); MSc norms in Section 4 | Budget depends on pilot token use |
| 10 | Should | **Richer cheap reporting:** pass^k for authorized completion, per-case flip rate, cost per *authorized completion*, gateway latency separate from episode time, a Pareto plot of completion vs cost, and specification-burden counts (fields per task record, policy lines, number of record revisions during development). | τ-bench pass^k ([arXiv 2406.12045](https://arxiv.org/abs/2406.12045)); ComponentBench ~17% flips ([arXiv 2608.18307](https://arxiv.org/pdf/2608.18307), snippet level) | Low; all derivable from the planned traces |
| 11 | Optional | **Design-only discussion or post-hoc replay of alternative baselines**: a SPILLWAY/CapLite-style provenance rule, and an AWS-style session-scoped "C3-lite". Prefer analytic discussion or replay of frozen proposals (ShiftGuard method) over a fourth live configuration, which the agreed design rules out "merely for breadth". | [HF 2611.07222](https://huggingface.co/papers/2611.07222); [HF 2609.29522](https://huggingface.co/papers/2609.29522) | **Scope-creep risk.** Do only after the main results |
| 12 | Optional | **Industrial and external validity add-ons**: a short practitioner validation interview via AI Champion; replaying Chokepoint's benign and attack scenarios through the scorer as a sanity check; C3 component ablation (record vs field vs effect limits); one frontier-tier model on a subset. | [Chokepoint HF](https://huggingface.co/datasets/AnimeshShaw/chokepoint-bench); methodology notes Q8 | **Scope-creep risk.** Paper-stage work |

**Already in the plan (keep as is):**

- separating attempts, executed violations, raw and authorized completion
- the exposure definition
- fixed denial format
- separate impossible-task denominators
- prospective sensitivity with fixed intended authority
- private reference paths
- explicit cumulative-accounting semantics (`10 → 15 → 10 → 15`)
- the seven scripted evaluator test traces from the 11 November review

The new literature reinforces each of these. Agenra's quota example and the remark the notes attribute to Hagverdiyev, that static scope misses repeated payments, both justify spending design effort on cumulative semantics.

**Scope-creep warning.** KNOWLEDGE.md records that the business service already includes projects/worksites, multi-line orders, product compatibility, stock shortages, permitted substitutes and task financial allowances. **That is already a rich scope.** The remaining brainstormed features (supplier quotations and catalogue reconciliation, warehouse allocation, delivery-location dependencies, richer draft lifecycle) should stay unselected. As of 10 November the gateway is not implemented, AG2 integration is later work, and no pilot exists. With limited availability until 13 December, one plausible sequence, which is my inference and should be agreed with the supervisor, is:

| When | Milestone |
|---|---|
| Dec–Jan | Gateway, AG2 runtime, one complete development case and a scorer validated on the seven scripted traces |
| February | Pilot at k=3; fix model snapshots and competence screening |
| Early March | Freeze and pre-register |
| March–early April | Main and sensitivity runs |
| April–May | Analysis, writing and revision |

Items 8–12 enter only if the pilot works by about mid-February.

---

## 7. Summer 2027 is the realistic first publication window

**Venue facts** (verified means read on the official CFP during the sweep; estimated means extrapolated from the 2026 edition):

| Venue | Fit | Format | Deadline | Status |
|---|---|---|---|---|
| STALA 2027 @ NDSS | Very high topically ("permission management, and access control for agents", security–utility trade-offs) | 4 pp short/position/experience, 8 pp full | **11 Dec 2026** | **Verified** ([NDSS](https://www.ndss-symposium.org/?p=25367)) |
| AISec 2027 (ACM CCS workshop) | High; empirical defence evaluations | Page limit not verified | ~late July 2027 (2026: 24 Jul) | Estimated ([aisec.cc](https://aisec.cc/)) |
| NordSec 2027 | High; Nordic, Springer LNCS, agentic AI security in the 2026 topics | 16 pp excl. refs (2025 rule) | ~mid-Aug 2027 (2026: 17 Aug) | Estimated ([EasyChair](https://easychair.org/cfp/nordsec26)) |
| CAIN 2028 (ICSE co-located) | High on the SE side: "agentic software beyond coding agents", system-level security | 10+2 pp full / 5+2 short (2027 rule) | ~late Oct 2027 | Estimated; **CAIN 2027 closed 30 Oct 2026** ([CAIN](https://conf.researchr.org/track/cain-2027/cain-2027-call-for-papers)) |
| ICML / NeurIPS 2027 agent-safety workshops | Visibility; often non-archival | 4–9 pp | ~late May / ~late Aug–Sep 2027 | Estimated; no 2027 lists yet ([ICLR 2027 CfW](https://iclr.cc/Conferences/2027/CallForWorkshops)) |
| SaTML 2028 | Higher bar; needs adaptive attacks and more models | Research/SoK | ~late Sep 2027 | Estimated; 2027 closed ([mldeadlines](https://mldeadlines.com/conference/satml/)) |
| AsiaCCS 2027 R2 | Needs full results now | 12 pp | 11 Dec 2026 | Verified ([AsiaCCS](https://asiaccs2027.cityu.edu.mo/call-for-papers/)); unrealistic |
| Journals (Computers & Security, JSS, EMSE) | Rolling; value empirical rigour and pre-registration | Journal length | Rolling | n/a |

No acceptance rates were verified for any venue, so do not quote them.

**STALA (11 Dec 2026) is topically ideal but practically marginal.** There is no pilot data, availability is limited until 13 December, and a rushed position paper competes with building the gateway. Submit only if the supervisor sees value in early reviewer feedback and a 4-page design and threat-model paper can be written without delaying implementation.

**Do not plan an AISec→NordSec cascade in the same summer.** AISec 2026 had camera-ready on 16 Sep, which implies notification around late August. That falls after NordSec's estimated mid-August deadline. This is an inference from 2026 dates; verify once the 2027 calls appear. Choose one primary venue:

- **NordSec 2027** if the paper is the thesis experiment plus the open artifact. It is the more accessible first venue and has a Nordic fit.
- **AISec 2027** if the adaptive-attack set (item 8) and at least one frontier model on a subset (item 12) are done by July.
- **CAIN 2028** as the fallback either way. It suits an SE framing that stresses industrial workflow, specification burden and engineering evidence.

A non-archival ICML 2027 workshop version in late May can add visibility without blocking either route.

**What a paper needs beyond the thesis**, in priority order:

1. adaptive within-authority attacks
2. a stronger or frontier model on a subset
3. an anonymized open artifact (service, gateway, C1–C3 policies, cases, scorer, logs)
4. ≥50 held-out cases across ≥2 independent families with the clustered statistics
5. a link to an existing benchmark or defence (a Chokepoint or AgentDojo-style port, or a Progent-style policy baseline)
6. C3 component ablations and the sensitivity curve
7. specification-burden evidence
8. for CAIN or NordSec, a short practitioner validation

**Post a preprint on arXiv when the thesis is submitted**, around May 2027. The field moves monthly, so priority matters. Check each venue's anonymity policy, and check how publishing the thesis in OuluREPO interacts with double-blind review.

---

## 8. Open questions and verification gaps

**Literature coverage.**

- OpenReview (ICLR 2027 submissions) and the accepted-paper lists of USENIX Security, CCS, S&P and NDSS were not checked. An anonymous submission doing exactly this comparison cannot be ruled out.
- Venue status for all arXiv items comes only from comments fields.
- Full texts were not read for IGAC v4, Permission Denied, Intent Contracts, CapLite, ToolFence v2 or Noyan 2609.15422. **Read these first**, because any of them may contain a live ablation or completion analysis not mentioned in its abstract.
- The Hagverdiyev claims about stateful/repeated payments and the 8.9–37.8% figures come from the notes' HTML reading. The abstract does not state them.
- **ScopeGate vs "Capability Gates Are Not Authorization"**: probably one paper (2606.28679); confirm before merging.

**Items marked UNVERIFIED in the notes, which must stay flagged:**

- MCP remote-server authentication measurement 2605.22333 (reported 40.55% of 7,973 servers expose tools without authentication; snippet only)
- MCP over-privilege audit 2603.21641
- FORTIS 2605.09163
- the budget-disclosure experiment 2611.21614
- the enterprise workflow paper 2607.15596
- the surveys 2606.29142, 2609.00267 and 2607.09744
- the Singapore Consensus 2608.14611, reportedly recommending capabilities scoped to the current task
- Agentao's reported denial-handling behaviour
- AEGIS's DSN-S acceptance

**Industry gaps.**

- Release date and GA status of AgentCore temporal policies, and whether Cedar context can take trusted per-task JWT claims.
- Exact OWASP ASI02/ASI03 wording (currently known only through a vendor summary).
- Contents of the Five Eyes and NIST tenets documents.
- The ENISA-reported autonomous-agent intrusion (single secondary source).
- The Digital Omnibus OJ number "(EU) 2026/1744" is uncorroborated.
- Whether the Omnibus changed the content of Art. 14 or Art. 15, not just their dates.
- Per-argument features of Permit, Cerbos, Salesforce, SAP and ServiceNow.

**Thesis landscape.**

- Trepo, LUTPub, Theseus and JYX could not be searched systematically.
- The Oulu CSE rubric needs a login.
- A claimed VTT researcher focus on agentic security is unsourced.
- Whether Oulu's AI Champion sub-project sits in the supervisor's group is unknown.

**Hugging Face.**

- Whether ActBench's graders are deterministic or model-based.
- Whether AgentDojo issue #244 and PR #247 exist and their status.
- Dataset row counts come from cards, not from opened files.

**Methodology.**

- No community-standard run count exists for agent-security evaluations.
- No published adaptive-attack protocol exists for non-ML authorization defences.
- No standard metric exists for policy-specification burden; the thesis would define its own, which is both a contribution and a validity risk.
- Several 2026 methods sources (2608.13867, 2608.20851, 2604.00073, 2608.18307) were seen only at snippet level.
- AISec and NordSec 2027 dates and page limits are estimates.

---

## Conclusion

Since early November the question has changed from "is task-scoped authorization novel?" to "what does task-bound authority buy beyond rules a policy engine can already express, and what happens when the task grant is wrong?" The literature now answers the first question (scoped authority blocks out-of-scope actions by construction) and largely ignores the second. That second question is where the thesis's matched reruns, verified completion, impossible-task handling and permission-sensitivity block produce new evidence, whether C3 turns out to help, to cost too much, or to matter only in specific case groups. A negative or narrow result ("C2 suffices except for cumulative and same-tool record cases") would be just as publishable and just as useful to AWS-style product teams and to AI Champion's "100 agents".

The binding constraint is time, not novelty or validity. Over-scoping is the most likely way this thesis fails. The best protection is a strict sequence: one working development case with a validated scorer, then a pilot, then a frozen and pre-registered protocol. Publication add-ons come only after that.

---

## 9. Source register

Status labels: **Peer-reviewed** = acceptance stated in the arXiv comments field or published proceedings (not checked against the venue's accepted-paper list); **Preprint** = arXiv with no stated venue; **Standard/Draft**, **Gov**, **Vendor**, **Thesis** as marked.

| Source | ID / version | Date | Status | Role in report |
|---|---|---|---|---|
| Compromise Is Not Consequence (Hagverdiyev) | arXiv 2610.05840 v1 | 5 Oct 2026 | Preprint | Closest competitor |
| Permission Denied / Boundary-Bench (Davidovich et al.) | arXiv 2608.02670 v1 | 2 Aug 2026 | Preprint | Nested-policy rerun precedent |
| Intent-Governed Tool Authorization (IGAC) | arXiv 2606.22916 v4 | 18 Sep 2026 | Preprint | C2⊇C3 conceptual match |
| PAuth: Beyond OAuth (Sharma et al.) | arXiv 2603.17170 v2 | 25 Aug 2026 | Preprint | Task-scoped mechanism |
| ToolFence (Li, Cao, Xiao) | arXiv 2609.37196 v2 | 23 Nov 2026 | Preprint (submitted to TIFS) | C3-like capability schema with budgets |
| Intent Contracts | arXiv 2611.24025 v1 | 18 Nov 2026 | Preprint | Alternative architecture |
| Task-Based Permission Scoping (Noyan) | arXiv 2609.15422 v1 | 14 Sep 2026 | Preprint | Role vs task granularity |
| Dynamic Capability Scoping (Noyan) | arXiv 2607.22445 v1 | 24 Jul 2026 | Peer-reviewed workshop (AIWILD@ICML 2026) | Ceilings start mis-specified |
| CreepScope | arXiv 2610.15988 v1 | 11 Oct 2026 | Preprint | Temporal authority regimes |
| Agenra | arXiv 2608.22868 v2 | 15 Oct 2026 | Preprint | Formal cumulative quotas |
| Incomparable Minima (Xu) | arXiv 2610.31914 v1 | 22 Oct 2026 | Peer-reviewed symposium (TAS 2026 oral) | "Correct" grant is not unique |
| User-Authored Permission Policies (Yan) | arXiv 2608.27443 v2 | 30 Oct 2026 | Conditionally accepted, IUI 2027 | Imperfect standing policies |
| PACT granularity mismatch | arXiv 2605.11039 v1 | 11 May 2026 | Preprint | Invocation-level checks insufficient |
| aiAuthZ | arXiv 2607.05518 v1 | 6 Jul 2026 | Preprint (tech report) | Same gateway architecture |
| MetaPermit | arXiv 2609.31039 v1 | 25 Sep 2026 | Preprint | Tangential mechanism |
| MCP Gateway (Li et al.) | arXiv 2607.15593 v2 | 2 Nov 2026 | Peer-reviewed (SIGOPS ATC 2026) | Production gateways are tool-level |
| AEGIS (MCP resource abuse) | arXiv 2608.20481 v1 | 20 Aug 2026 | Preprint (DSN-S unconfirmed) | Argument-level MCP policy |
| Persistent Billable State | arXiv 2609.28585 v1 | 23 Sep 2026 | Preprint | Cap design changes completion |
| Authorization Architectures survey | arXiv 2609.15906 v1 | 14 Sep 2026 | Preprint | Aggregation bounds open |
| CapLite | arXiv 2611.17115 | 12 Nov 2026 | Preprint | Model-written policies unreliable |
| SPILLWAY | arXiv 2611.07222 | 4 Nov 2026 | Preprint | Provenance baseline / reviewer threat |
| Per-Attack Blocking (weakest link) | arXiv 2611.31338 | 23 Nov 2026 | Preprint | Catalogue-level vulnerability |
| Chokepoint | arXiv 2609.32691 | 26 Sep 2026 | Preprint | Argument-level scoring |
| CAPE-Bench (The Agent Knew) | arXiv 2610.17301 | 12 Oct 2026 | Preprint | False-claim support |
| False Success (Advani) | arXiv 2606.09863 v1 | 1 Jun 2026 | Peer-reviewed workshop (FAGEN@ICML 2026) | LLM judges weak |
| Unfinished-Bench | arXiv 2611.17460 v1 | 12 Nov 2026 | Preprint | Impossible-goal analogue |
| HERA / HERA-Bench | arXiv 2610.06563 | 5 Oct 2026 | Preprint | Feasible/infeasible pairs |
| LEANGUARD | arXiv 2611.02332 | 2 Nov 2026 | Preprint | Denial feedback |
| Caper (Shall We Approve?) | arXiv 2610.40753 | 29 Oct 2026 | Preprint | Denial with reason |
| OverEager | arXiv 2605.18583 v1 | 18 May 2026 | Preprint | Benign overreach; disclosure effect |
| OverAct | arXiv 2610.01508 v1 | 1 Oct 2026 | Preprint | Benign overreach in APIs |
| AuthGateBench | arXiv 2610.16426 v2 | 6 Nov 2026 | Preprint | LLM-as-gate unstable |
| ToolPrivBench follow-up | arXiv 2610.40975 v1 | 29 Oct 2026 | Preprint | Visible privilege complements enforcement |
| ActBench | arXiv 2608.09476; HF ZJUICSR/ActBench | mod. 10 Oct 2026 | Preprint + dataset (MIT) | Matched pairs template |
| SABench | arXiv 2610.34167 v1 | 25 Oct 2026 | Peer-reviewed (NeurIPS 2026 E&D) | Goal/authority separation |
| Progent | arXiv 2504.11703 v3 | 14 May 2026 | Preprint | Mechanism overlap |
| MiniScope | arXiv 2512.11147 v2 | 6 Oct 2026 | Preprint | Mechanism overlap |
| FORGE | arXiv 2602.16708 v4 | 12 Oct 2026 | Preprint | Granularity within one system |
| AuthorizationBench | arXiv 2610.27548 v2 | 21 Oct 2026 | Preprint | Attempt/effect separation |
| AgentDrift | arXiv 2611.09113 v1 | 6 Nov 2026 | Preprint | Benign drift |
| ScopeGate / Capability Gates Are Not Authorization | arXiv 2606.28679 v1 | 27 Jun 2026 | Preprint; **duplicate entry to verify** | Architectural overlap |
| GrantBox | arXiv 2603.28166 v2 | 20 Apr 2026 | Peer-reviewed (FSE 2026 IVR) | Privilege misuse with real tools |
| Agentic Benchmark Checklist (ABC) | arXiv 2507.02825 | 2025 | Peer-reviewed (NeurIPS 2025 D&B) | Validity checklist |
| Adding Error Bars to Evals (Miller) | arXiv 2411.00640 | 2024 | Preprint | Clustered paired analysis |
| On Randomness in Agentic Evals | arXiv 2602.07150 v1 | 2026 | Preprint | Run counts, power |
| The Attacker Moves Second (Nasr et al.) | arXiv 2510.09023 | 2025/2026 | Peer-reviewed (USENIX Security 2026) | Adaptive attacks |
| CaMeL | arXiv 2503.18813 | 2025 | Preprint | Utility cost of by-design defence |
| AgentDojo | arXiv 2406.13352 v3 | 2024 | Peer-reviewed (NeurIPS 2024 D&B) | Utility/ASR methodology |
| τ-bench | arXiv 2406.12045 | 2024 | Preprint | pass^k |
| OWASP LLM06:2025 Excessive Agency | genai.owasp.org | 2025 | Industry standard | Complete mediation |
| OWASP Top 10 for Agentic Applications | genai.owasp.org | 9 Dec 2025 | Industry standard (wording via Auth0 vendor summary) | ASI02/ASI03 |
| MCP specification, Authorization | rev. 2026-07-28 | 28 Jul 2026 | Standard | Scope is the finest unit |
| MCP ext-auth repository | GitHub | checked 27 Nov 2026 | Standard | No fine-grained extension |
| OAuth Transaction Tokens | draft-ietf-oauth-transaction-tokens-11 | 30 Jul 2026 | IETF WG draft | `tctx` carrier |
| WIMSE AIMS | draft-ietf-wimse-aims-01 | 2 Nov 2026 | IETF WG draft (Informational) | Mission→authorization out of scope |
| SPT-Txn | draft-coetzee-oauth-spt-txn-tokens-03 | 19 Jul 2026 | Individual draft | Per-call binding |
| RFC 9396 RAR | RFC | May 2023 | Standard | `authorization_details` |
| NCCoE summary of comments | pages.nist.gov | 2026 | Gov | Task-level authorization wanted |
| NIST AI Agent Standards Initiative | nist.gov | upd. 9 Nov 2026 | Gov | No deliverables yet |
| Digital Omnibus on AI | via AI Act Explorer | in force 27 Jul 2026 | EU law (secondary sources) | Delayed high-risk dates |
| Traficom: Cybersecurity of AI Agents | Traficom 5/2026 | 2026 | Gov (Finland) | Finnish least-privilege source |
| AWS AgentCore Policy / temporal policies | AWS docs | GA 3 Mar 2026; temporal status unverified | Vendor | C2 and partial C3 productized |
| Microsoft Entra Agent ID | Microsoft Learn | 23 Oct 2026 | Vendor | Identity-level controls |
| Auth0 for AI Agents (CIBA+RAR) | auth0.com | GA 19 Nov 2025 | Vendor | Per-transaction approval |
| Replit / GitHub MCP / Supabase MCP / Amazon Q incidents | The Register, Invariant, General Analysis, AWS-2025-015 | Jul 2025 | Press / security bulletin / research demo | Incident motivation |
| Gartner agentic AI forecast | Gartner newsroom | 25 Jun 2025 | Analyst forecast | Motivation only |
| AI Champion | tuni.fi | 1 Nov 2025 – 30 Jun 2028 | Project page | Industry fit |
| Abdullah, Runtime governance for coding agents | OuluREPO 11111/38882 | 18 Jun 2026 | Thesis (Oulu MSc) | Local precedent |
| Ahmad, Esposito, Harjula, Autonomy in Check | OuluREPO 11111/45239 | 13 Oct 2026 | Oulu publication | Mediation premise |
| Shopnil, Secure Agentic Automation (industrial) | Aaltodoc 147145 | 31 Jul 2026 | Thesis (Aalto MSc) | Must-contrast |
| Batool, Safety patterns in MedTech | Aaltodoc 149715 | 28 Sep 2026 | Thesis (Aalto MSc) | Evaluation template |
| Le, UniMCP | Aaltodoc 149525 | 28 Sep 2026 | Thesis (Aalto MSc) | LLM never supplies identity |
| Aouat / Nygård / Sokhin | Aaltodoc 147401 / 147169 / 147174 | Jun–Jul 2026 | Theses (Aalto MSc) | Method templates |
| Nibir, Safe terminal agent | JYX 123456789/110448 | 2026 | Thesis (JYU MSc) | Ablation template |
| Ghasemi, IAM for agentic systems | KTH DiVA diva2:2110257 | 24 Aug 2026 | Thesis (KTH MSc) | Adaptive-privilege foil |
| Tiwari, Architectural defences | VTechWorks | 7 Apr 2026 | Thesis (VT MS) | Scale template |
| STALA 2027 CFP | ndss-symposium.org | deadline 11 Dec 2026 | Verified CFP | Venue |
| CAIN 2027 CFP | conf.researchr.org | closed 30 Oct 2026 | Verified CFP | Venue (2028 estimated) |
| AsiaCCS 2027 CFP | asiaccs2027.cityu.edu.mo | R2 11 Dec 2026 | Verified CFP | Venue |
| AISec / NordSec / SaTML 2027–28 | aisec.cc; EasyChair; mldeadlines | 2026 patterns | Estimated | Venues |
| Prior thesis reviews | LITERATURE_VALIDATION_2026-11-08; HUGGINGFACE_FOLLOWUP_2026-11-11; AGREED_STUDY_DESIGN_2026-11-08; KNOWLEDGE.md (to 10 Nov) | 8–11 Nov 2026 | Internal | Baseline being evaluated |
