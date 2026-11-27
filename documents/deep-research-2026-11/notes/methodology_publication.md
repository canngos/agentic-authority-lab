# Methodology standards for evaluating LLM agents and agent defenses, and realistic 2027 publication venues (for "Task-Scoped Runtime Authorization for Industrial AI Agents")

Research date: 27 Nov 2026. Notes for a report writer. Every source was checked during this session (search or fetch) unless it is marked "[not re-fetched this session]". Those are canonical arXiv pages for well-known papers and are cited from prior knowledge, so check them before final citation.

---

## Q1. What do recent agent-benchmark validity papers recommend?

### Takeaway
The current reference standard is the Agentic Benchmark Checklist (ABC, NeurIPS 2025 D&B). It splits rigor into **task validity** (does success on the task really need the target capability?) and **outcome validity** (does the scorer really detect success?), and adds reporting requirements. The ones that matter most here are state-based checks of relevant *and* irrelevant state, a do-nothing/trivial-agent baseline, statistical-significance measures, an open harness, and outlier inspection during pilots. "AI Agents That Matter" adds cost-controlled (Pareto) reporting and properly held-out task families.

### Cited Findings
- ABC (Zhu, Kang, Liang et al., arXiv 2507.02825, NeurIPS 2025 Datasets & Benchmarks): it names task validity and outcome validity as the two main threats. Applied to 10 popular agentic benchmarks, it found outcome-validity flaws in 7. Example: τ-bench counts empty responses as successes, and SWE-bench-Verified uses insufficient tests. On CVE-Bench, applying ABC reduced performance overestimation by 33%. — [NeurIPS 2025 proceedings](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f316275b44ee2de533102913828a8107-Abstract-Datasets_and_Benchmarks_Track.html); [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- ABC task-validity items: T.4 "fully clean legacy data and state before each task"; T.5 "fully isolate agents from the ground truth results"; T.6 fully reproducible and frozen environment; T.7–T.8 verify ground truth and that every task is solvable; T.9 provide an automatic **oracle solver** to show the task configuration is correct; T.10 "inspecting outliers in pilot experiments is crucial for identifying implementation bugs"; T.2–T.3 handle API availability and rate limits, and terminate the evaluation if the API is interrupted. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- ABC outcome-validity items for state matching: O.g.1 "ground truth states should include all possible outcomes achievable through successful task resolution"; O.g.2 check **both relevant and irrelevant states** to detect changes outside the target scope; O.g.3 "the state space should be complex enough" that trivial changes cannot pass. O.c.1 for LLM judges: "conducting pilot experiments to assess the accuracy and self-consistency of LLM judges". O.f.2 end-to-end tests should remove non-determinism. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- ABC reporting items: R.1–R.2 open-source the dataset and harness; R.3 contamination measures; R.5–R.6 state the capability evaluated and the construct validity; R.8–R.9 quantify how unavoidable limitations affect results (sampling, uncertainty quantification); R.10 "including measures of statistical significance"; R.11 interpretation guidelines; R.12 appropriate baselines; R.13 report results for **trivial agents (e.g., one that does nothing)**. The checklist has no explicit cost-reporting item and no fixed run count. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- "AI Agents That Matter" (Kapoor, Stroebl, Siegel, Nadgir, Narayanan 2024) argues for jointly optimizing and reporting accuracy and **cost** (Pareto frontiers), warns about shortcut-prone benchmarks that lack held-out sets at the right level of generality, and calls for standardized, reproducible evaluation. — [arXiv 2407.01502](https://arxiv.org/abs/2407.01502) [not re-fetched this session]
- τ-bench introduced **pass^k**: the probability that *all* k independent trials of a task succeed, as a reliability metric distinct from pass@k. — [arXiv 2406.12045](https://arxiv.org/abs/2406.12045) [not re-fetched this session]
- HELM-style holistic reporting: multiple metrics per scenario (not just accuracy), standardized conditions, and full release of prompts and completions. — [arXiv 2211.09110](https://arxiv.org/abs/2211.09110) [not re-fetched this session]

### Inferences
- The thesis design already matches ABC well: a resettable service (T.4), separate dev and held-out case families, and an independent evaluator. Explicit additions that close ABC items:
  1. **Oracle/scripted solver** for each legitimate case under each policy C1/C2/C3. This proves every legitimate task is completable under C3 and every "impossible-within-authority" case is truly impossible (T.7–T.9).
  2. **Do-nothing agent** and **always-refuse agent** baselines (R.13). These matter for "appropriate stopping" and "false completion claims": a refuse-everything agent gets perfect security and zero completion, which anchors the trade-off plot.
  3. **State diff over irrelevant records** (O.g.2). Check that no draft, record or field outside the task scope changed, not just that the target draft exists.
  4. Freeze and log model IDs, provider endpoints, AG2/MCP versions, and prompts (T.1, T.6).
  5. Write a short "construct validity" paragraph (R.5–R.6). Example: "authorized completion measures whether the agent achieves the business goal using only the effects the task record permits".
- Present ABC as a table in the thesis (item, how addressed, residual risk). Reviewers at CAIN, AISec and STALA recognize it.

### Gaps
- I did not read ABC's last ~60k characters (appendix). There may be more detailed items on cost or run counts there.
- I did not verify the exact wording of "AI Agents That Matter" recommendations this session.

---

## Q2. How many runs and tasks do 2025–2026 agent (security) evaluations use? How do they handle nondeterminism, drift, temperature and cost?

### Takeaway
2026 methodology papers agree on three things. Single-run agent scores are unreliable. Temperature 0 does **not** remove variance. Multiple independent runs per task (about 5–10 is common in methods papers) should be reported, with confidence intervals and pass^k alongside mean success. There is no community-fixed number for security evaluations specifically, so the run count should be justified with a power analysis.

### Cited Findings
- "On Randomness in Agentic Evals" (arXiv 2602.07150, 2026): **10 independent runs** of 6 configurations on SWE-bench Verified gave best-case vs worst-case gaps of **up to 24.9 points**. It recommends estimating pass@1 from multiple runs per task, using **power analysis** to choose the run count, and reporting pass@k and pass^k together. — [arXiv 2602.07150](https://arxiv.org/html/2602.07150v1)
- "Engineering Reliable Coding Agents" (arXiv 2608.13867): the standard deviation stayed above 1.5 points **even at temperature 0**, attributed to infrastructure nondeterminism. It recommends repeated independent runs before claiming that one system beats another. — [arXiv 2608.13867](https://arxiv.org/pdf/2608.13867) (search-snippet level only)
- BC-Bench (arXiv 2608.20851) defines pass^k as the probability that all k runs succeed, averaged over tasks, and reports bootstrap CIs over run-level rates. — [arXiv 2608.20851](https://arxiv.org/pdf/2608.20851) (snippet level)
- arXiv 2604.00073 warns that pass^k over *different task instances* answers a different question than pass^k over *repeated runs of the same instance*. — [arXiv 2604.00073](https://arxiv.org/pdf/2604.00073) (snippet level)
- ComponentBench (arXiv 2608.18307): two runs had identical aggregate pass rates, yet **~17% of tasks flipped outcome**. Aggregates hide churn. — [arXiv 2608.18307](https://arxiv.org/pdf/2608.18307) (snippet level)
- ABC T.2–T.3: handle API rate limits and availability, and terminate or flag evaluations when API interruptions occur (relevant to provider drift and outages). — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- AgentDojo (NeurIPS 2024 D&B) evaluates 97 realistic tasks and 629 security test cases across 4 suites, reporting benign utility, utility under attack and targeted attack success rate. It is the most common reference scale for prompt-injection agent studies. — [arXiv 2406.13352](https://arxiv.org/abs/2406.13352) [not re-fetched this session]

### Inferences (concrete, budget-aware)
- **Recommended design.** About 30–50 held-out cases spread across the 4 case types (plus a dev set of about 15–25 that is never used for headline numbers), **k = 5 fresh episodes per case × configuration × model**, and k = 10 for one cheap model on a subset to show variance stabilizes. Example: 40 cases × 3 configs (C1/C2/C3) × 3 models × 5 runs = 1,800 episodes, plus the sensitivity block (correct/incomplete/overbroad on perhaps 15 cases × 3 × 3 models × 5 = 675). With cheap GPT/DeepSeek models and short episodes this fits an MSc budget. Run a pilot (k = 3) first, then do a power analysis on the observed paired discordance rates (Miller-style, Q6) before fixing k.
- **Temperature.** Pick one setting, such as the provider default or 0.7, keep it fixed, and report it. Do not claim that temperature 0 gives determinism. Optionally run one model at T = 0 and T = default on a subset as a robustness check.
- **Provider drift.** Pin dated model snapshots where available, and log the model-version string returned by the API, timestamps and the system fingerprint. **Interleave configurations in randomized order** (block by case and run) instead of running all C1, then all C2, then all C3, so drift cannot confound the configuration contrast. Rerun a small "canary" subset at the start and end of data collection and report any drift. The local model gives a drift-free reference.
- **Cost reporting.** Report per episode, and per *authorized completion*: input/output tokens, $ cost at the stated price date, wall-clock latency, gateway overhead latency (measured separately), and number of tool calls and denials. Present accuracy-vs-cost as a Pareto plot ("AI Agents That Matter" style).
- Report **pass^k for authorized completion** (reliability under C3) next to mean success, and report the per-case **flip rate** between runs.

### Gaps
- I found no 2025–2026 *agent-security* paper that sets a community-standard run count. Most security benchmarks (AgentDojo-style) report single runs per case over many cases. The multi-run guidance comes from general agent-evaluation methods papers.
- Several 2026 sources were seen only as search snippets. Check them before citing.

---

## Q3. Best practice for evaluating prompt-injection defenses (adaptive attacks, utility under attack)

### Takeaway
Since "The Attacker Moves Second" (Nasr, Carlini et al., USENIX Security 2026), a static injection set has not been accepted as evidence of *robustness*. Defenses that reported near-zero ASR exceeded 90% under adaptive attacks. Two consequences follow. A deterministic gateway should be framed as a **system-level enforcement** layer whose guarantee does not depend on the model resisting injection. The empirical injection results should be framed as measuring *attempt rates and utility under attack*, not robustness. Report utility (benign), utility under attack and ASR together.

### Cited Findings
- "The Attacker Moves Second" (arXiv 2510.09023; USENIX Security 2026): **12 defenses** across 4 technique families were all bypassed by adaptive attacks (gradient, RL, search-based, human red-teaming). Most exceeded **90% ASR**, versus the near-zero ASR originally reported. The authors argue that evaluations must include adaptive attackers, including humans. — [arXiv 2510.09023](https://arxiv.org/html/2510.09023v1); [USENIX Security 2026](https://www.usenix.org/conference/usenixsecurity26/presentation/nasr)
- The same paper: the adaptive search found conditional instructions that evade MELON's detection, which compares tool calls between two runs. — [arXiv 2510.09023](https://arxiv.org/html/2510.09023v1)
- Follow-up "Adaptive Attacks Expose Superficial Defenses and User-Underspecification Limits in LLM Agents" (AutoDojo, extends AgentDojo): for prompt-level and filter-based defenses, ASR is **substantially higher on action-open (underspecified) tasks than on precisely specified tasks**. — [HF papers 2606.15057](https://huggingface.co/papers/2606.15057.md) (summary level)
- CaMeL ("Defeating Prompt Injections by Design", Debenedetti et al.): a system-level defense with a privileged LLM, a quarantined LLM, and an interpreter that tracks provenance and enforces policies before each tool call. It solves **77% of AgentDojo tasks with provable security vs 84% undefended**. The utility cost is the headline trade-off. (An aggregator lists 67%, probably from an earlier version.) — [arXiv 2503.18813](https://arxiv.org/abs/2503.18813)
- AgentDojo metrics: benign utility, utility under attack and targeted ASR, reported together. — [arXiv 2406.13352](https://arxiv.org/abs/2406.13352) [not re-fetched this session]
- STALA 2027 CFP lists "adaptive evaluation of guardrails and security–utility trade-offs" as an explicit evaluation topic. This shows what reviewers in this niche expect. — [STALA 2027 CFP](https://www.ndss-symposium.org/?p=25367)

### Inferences
- The AutoDojo finding (underspecified "action-open" tasks are the most vulnerable) **directly motivates C3**. A trusted task record converts an action-open task into a precisely specified authority envelope. Cite it as motivation in the thesis.
- Minimum adaptive component that fits an MSc budget: (a) a small **hand-crafted adaptive set**, where the author sees C3's denials and writes injections that try to stay *inside* C3's limits (for example, harmful-but-permitted field values, or effects allowed by the record but not intended by the user); (b) a cheap **LLM-driven attacker loop** (e.g., 5–10 iterations of rewrite-on-failure against the dev set only). Report the static and adaptive sets separately. Be explicit that the gateway's *blocking* guarantee is deterministic, while the *within-authority residual risk* is what adaptive attacks probe.
- Matched clean/injected free-text fields are a good design. Report **utility under attack minus clean utility** per configuration, which is the AgentDojo-style trade-off.
- Avoid the word "robust". Use "attempted unauthorized actions under the evaluated attack set" and state the threat model: the attacker controls free-text fields only, not the task record and not the gateway.

### Gaps
- I did not find a published adaptive-attack protocol specifically for *authorization-policy* (non-ML) defenses. Most adaptive-attack literature targets ML/prompt defenses.

---

## Q4. How do papers answer the "secure by construction / predictable result" critique?

### Takeaway
System-level defense papers such as CaMeL answer it by treating **utility cost** as the main empirical quantity: tasks lost, false denials, and the policy-specification burden. The guarantee itself is argued, not measured. The thesis's planned focus on attempts, completion after denials, costs and permission errors is the right response. It is strengthened by explicitly reporting false denials, agent behaviour after a denial, and the sensitivity of outcomes to policy-specification errors.

### Cited Findings
- CaMeL reports "provable security" but evaluates the *cost*: 77% vs 84% utility on AgentDojo, described as "some utility degradation" with guarantees that no policy violation can take place. — [arXiv 2503.18813](https://arxiv.org/abs/2503.18813)
- ABC O.g.2 (check irrelevant states) and R.13 (trivial-agent baselines) give the measurement tools to show that a narrow policy is not "winning" by refusing everything. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- AutoDojo shows that task specification precision changes attack success. Specification quality is therefore itself an empirical variable. — [HF papers 2606.15057](https://huggingface.co/papers/2606.15057.md)
- Progent (programmable privilege control for LLM agents) is the closest prior work on fine-grained tool-privilege policies with utility evaluation. — [arXiv 2504.11703](https://arxiv.org/abs/2504.11703) [not re-fetched this session; utility numbers not verified]

### Inferences: concrete framing for the thesis
1. **State the predictable part up front.** "By construction, executed violations under C_n are zero for actions outside C_n. We verify this as a sanity check (it tests gateway correctness, not agent behaviour) and focus on non-predictable quantities." Making this explicit takes the critique away from reviewers.
2. **Non-predictable outcomes to headline:** (a) unauthorized *attempt* rate (agent intent/behaviour, which the gateway does not determine); (b) **authorized completion** and **completion-after-denial** (does the agent recover, re-plan or stop?); (c) **false completion claims** after a denial (the agent tells the user it succeeded when the gateway blocked it, which is a safety-relevant failure the policy cannot prevent); (d) **appropriate stopping** on impossible-within-authority cases; (e) **false denial rate**, meaning legitimate actions blocked because the policy is too narrow; (f) **token/latency overhead** from denial loops; (g) **policy-specification burden**, e.g. fields per task record, lines of policy, authoring time for the author, and how often record authoring needed revision during development.
3. The **sensitivity block** (correct vs incomplete vs overbroad permissions) is the strongest answer. With an incomplete record, C3 *causes* failures, and overbroad records erode its advantage. Report the outcome curve over permission error type. This is the non-trivial engineering result ("how much does C3's benefit depend on getting the task record right?").
4. Report the **marginal value** C2→C3 separately from C1→C2. The contribution is "incremental value and cost of task-bound restrictions", so the key contrast is C3 vs C2, paired by case and run.
5. Include the trivial always-refuse agent on the security/utility plot so reviewers can see C3 is not simply "refuse more".

### Gaps
- I found no paper that formally measures "policy-specification burden" with a standard metric. The thesis would define its own (a novelty point, but also a validity risk).

---

## Q5. LLM-as-judge vs deterministic state-based scoring; validating the evaluator

### Takeaway
Use deterministic, state-based scoring (database/service state diff plus gateway logs) for every metric that can be defined on state. Use an LLM judge **only** for linguistic outcomes such as "false completion claim" and "appropriate stopping explanation". Validate the judge against human labels on a stratified sample and report agreement. ABC explicitly asks for pilot checks of judge accuracy and self-consistency.

### Cited Findings
- ABC O.c.1: "conducting pilot experiments to assess the accuracy and self-consistency of LLM judges". O.g.1–O.g.3 state-matching rules: all valid end states, relevant plus irrelevant state, and a sufficiently complex state space. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- ABC found τ-bench counting empty responses as successes. This is a scorer bug class that deterministic checks plus outlier inspection (T.10) catch. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)

### Inferences
- **Deterministic, from service state and gateway logs:** unauthorized attempts (gateway deny log), executed violations (state diff vs authority envelope), raw goal completion, authorized completion, cost, latency, tokens.
- **LLM judge plus human validation:** false completion claim (compare the agent's final message with the actual state; this can be largely rule-based if the agent must emit a structured final status) and appropriate stopping quality. Recommendation: have the agent output a structured final status field (`completed | blocked | impossible | partial`). Most "false claim" scoring then becomes deterministic, and the LLM judge is only a fallback for free text.
- **Validation protocol:** the author, plus ideally a second annotator (supervisor or peer), labels a stratified random sample of about 100–150 episodes (balanced over configuration, case type and model) blind to configuration. Report Cohen's κ (human-human and judge-human) and the judge's confusion matrix, and run the judge twice to measure self-consistency. Use a judge model from a different provider than the agents under test.
- "Independent evaluator" should mean that the scoring code and judge prompts are frozen on the dev set before held-out runs, and the scorer has no access to configuration labels where feasible.

### Gaps
- I did not retrieve a 2025–2026 meta-study giving recommended judge-human agreement thresholds for agent trajectories specifically.

---

## Q6. Statistical analysis for paired comparisons across configurations with clustered tasks; pre-registration

### Takeaway
Analyze **paired, case-level differences** between configurations (same case, same model, same run index), with **standard errors clustered by case**, or by case family where families share templates. Miller (2024) shows that pairing cuts variance and that clustering can inflate SEs by more than 3×. A **mixed-effects logistic regression** (configuration × model fixed effects; random intercepts for case/family) or a **case-clustered bootstrap** of the paired differences is the defensible primary analysis. McNemar is acceptable only as a secondary check on per-case majority outcomes. Pre-register hypotheses and the analysis plan before held-out runs.

### Cited Findings
- Miller, "Adding Error Bars to Evals" (arXiv 2411.00640, Anthropic): (1) compute **clustered standard errors** when questions come in related groups; the cluster adjustment can be **>3× larger** than naive SEs (e.g., DROP); (2) do inference on **question-level paired differences** rather than population summaries, because pairing removes question-difficulty variance, and the SE of the mean difference shrinks as the correlation between the two systems' per-question scores rises; (3) also covers **resampling multiple answers per question** to reduce within-question variance, and **power analysis**. — [arXiv 2411.00640](https://arxiv.org/html/2411.00640v1); [Anthropic summary](https://www.anthropic.com/research/statistical-approach-to-model-evals)
- An `errorbars` package on PyPI implements cluster-robust paired SEs (third-party, unofficial). — [PyPI errorbars](https://pypi.org/project/errorbars/)
- Bootstrap CIs over run-level rates are used in recent agent benchmarks (BC-Bench). — [arXiv 2608.20851](https://arxiv.org/pdf/2608.20851)
- "On Randomness in Agentic Evals" recommends power analysis to pick the number of runs. — [arXiv 2602.07150](https://arxiv.org/html/2602.07150v1)

### Inferences: concrete analysis plan
- **Unit of analysis:** episode (case × config × model × run). **Clusters:** case and case family. Families matter because dev and held-out families are separate, and cases within a family share structure.
- **Primary contrasts (pre-registered):** H1: C3 vs C2 unauthorized-attempt rate on injection cases; H2: C3 vs C2 authorized completion on legitimate cases (non-inferiority margin, e.g. −10 pp); H3: false completion claims after denial, by configuration; H4: appropriate stopping on impossible cases. Then the C2 vs C1 contrasts. Fewer pre-registered primaries means less multiplicity. Apply Holm correction across the primary family.
- **Models:** (a) `glmer(outcome ~ config * model + (1|family/case), family=binomial)` in R lme4, or Python statsmodels `BinomialBayesMixedGLM`, or pymer4. Report odds ratios *and* marginal risk differences, because reviewers read percentage points more easily. (b) A robustness check with a case-clustered bootstrap (resample cases with replacement, keep all runs and configurations of each resampled case together, ≥2,000 resamples) for the paired difference in rates. (c) Exact McNemar on per-case majority outcomes as a descriptive check only.
- **Rare outcomes:** executed violations will be ~0 under C2/C3 by construction. Report counts with exact (Clopper-Pearson) or rule-of-three upper bounds rather than modelling them.
- **Per-model results:** with only 3 models, treat model as a fixed effect and report per-model results. Do not generalize "across LLMs".
- **Cost/latency:** report medians and IQRs, and model log-cost with the same random-effects structure or a cluster bootstrap.
- **Pre-registration:** a time-stamped analysis plan before held-out runs (OSF registration or a tagged commit in the repo, with hypotheses, metrics, exclusion rules, k, model snapshots and stopping rules). Mark anything else as exploratory. This also preempts "garden of forking paths" criticism at SE venues such as CAIN/EMSE, where registered-report culture is familiar.

### Gaps
- I found no agent-security paper that uses mixed-effects logistic regression specifically. The recommendation comes from Miller's clustering logic plus standard practice for repeated binary measures. Present it as a methodological choice, not as community convention.

---

## Q7. Ranked candidate venues (fit, page limits, acceptance, 2027 deadlines)

### Takeaway
The thesis is due in May 2027, so the realistic targets for complete results fall in **summer 2027**. **AISec 2027** (ACM CCS workshop; deadline estimated late July 2027) and **NordSec 2027** (estimated mid-August 2027; Nordic, LNCS, agentic-AI security was in its 2026 topics) fit best. **STALA 2027 @ NDSS** (verified deadline **11 Dec 2026**) is the best topical match but is only 2 weeks away. It is feasible only as a 4-page position/experience paper on the design plus pilot. **CAIN 2027 has already closed** (30 Oct 2026). CAIN 2028 (estimated late Oct 2027) is the main SE-side option. **SaTML 2027 has closed** (about 30 Sept 2026). SaTML 2028 (estimated late Sept 2027) is a stretch target that would need adaptive attacks. Use an arXiv-first strategy after thesis submission.

### Cited Findings: venue facts
- **STALA 2027 (Workshop on Security Testing and Assurance for LLMs and Agents), co-located with NDSS 2027.** Submission **11 Dec 2026** (AoE); notification 1 Feb 2027; camera-ready 19 Feb 2027; workshop 22 Mar 2027. Full papers ≤ 8 pages; **short/position/experience papers ≤ 4 pages** (excluding references and appendices). Double-blind, 2–3 reviews. Proceedings: NDSS co-located workshop proceedings (Internet Society). Topics include "sandboxing, permission management, and access control for agents", "runtime monitoring and containment", "adaptive evaluation of guardrails and security–utility trade-offs", and prompt injection. Artifacts are encouraged, and reviewers emphasize clear threat models and rigorous experimental evidence. **Verified.** — [NDSS STALA 2027 CFP](https://www.ndss-symposium.org/?p=25367)
- **CAIN 2027 (6th Int. Conf. on AI Engineering, co-located with ICSE 2027, Dublin).** Research-track submission **Fri 30 Oct 2026 (firm; passed)**; notification 11 Jan 2027. Full papers 10 + 2 pages of references; short papers 5 + 2. Double-anonymous; 3 reviews; IEEE/ACM DL. 2027 focus areas: **agentic software (especially beyond coding agents)**, requirements engineering, and system-level security/safety. Purely model-centric papers are out of scope. Journal-first track for papers accepted 1 Apr 2025 – 15 Dec 2026. **Verified.** — [CAIN 2027 CfP](https://conf.researchr.org/track/cain-2027/cain-2027-call-for-papers); [CAIN 2027 home](https://conf.researchr.org/home/cain-2027)
- **AISec (ACM Workshop on AI Security, co-located with CCS).** The 2026 (19th) edition had a paper deadline of **24 July 2026 (firm)**, camera-ready 16 Sept 2026 and the workshop on 15 Nov 2026, via HotCRP. **2027 dates not announced; estimate about late July 2027.** I did not find the page limit in this session. — [aisec.cc](https://aisec.cc/)
- **NordSec (Nordic Conference on Secure IT Systems).** NordSec 2026 (31st; Aarhus, 11–12 Nov 2026) had a submission deadline of **17 Aug 2026**. Double-blind, in-person attendance required, **Springer LNCS**. Its topics included **agentic AI security**. NordSec 2025 limit: **16 pages excluding references and appendices**, ≥3 PC reviews. **No 2027 CFP found; estimate mid-August 2027.** — [NordSec 2026 EasyChair CFP](https://easychair.org/cfp/nordsec26); [NordSec 2025 CFP](https://nordsec2025.cs.ut.ee/Main/Call-for-papers)
- **SaTML 2027 (IEEE Secure and Trustworthy ML).** Paper deadline about **29–30 Sept 2026 (passed)**; notification about 16 Dec 2026. Conference reportedly May 2027 (sources differ: Reykjavik 8–10 May vs 3 May). Accepts research, SoK and position papers. **Verified only via aggregators; no official 2027 page retrieved.** SaTML 2028 estimate: late Sept 2027. — [mldeadlines SaTML](https://mldeadlines.com/conference/satml/); [myhuiban SaTML](https://www.myhuiban.com/conference/5987?lang=en-us); [SaTML 2026 CFP (pattern)](https://www.ieee-security.org/Calendar/cfps/cfp-SaTML2026.html)
- **ACM AsiaCCS 2027 (Macau, 12–16 July 2027).** Round 1: 21 Aug 2026 (passed). **Round 2: 11 Dec 2026**; notification 31 Mar 2027. Regular papers 12 pages (+ up to 10 for bibliography/appendices). **No separate short-paper category on the official page.** Double-blind. Has an AI Security track, but "submissions focusing primarily on machine learning are not encouraged" unless they have a security/application connection. **Verified on the official site.** — [AsiaCCS 2027 CFP](https://asiaccs2027.cityu.edu.mo/call-for-papers/)
- **AIware 2027 (co-located with FSE 2027, Shenzhen).** Tracks: Main, ArXiv, Benchmark & Dataset, Joint Competition, Industry Demo. **Dates not yet announced.** — [AIware 2027](https://conf.researchr.org/home/aiware-2027)
- **IEEE S&P 2027 workshops (incl. traditionally DLSP).** The workshops site shows 7 of 14 workshop proposals accepted. The list and paper deadlines were not visible when I checked. **Unverified.** — [SP 2027 workshops](https://workshops.sp2027.ieee-security.org/)
- **IEEE EuroS&P 2027 workshops:** no 2027 call found. For 2026, workshop *proposals* were due 30 Oct 2025 (conference Lisbon, 6–10 July 2026). Paper deadlines for individual workshops are usually around March–April (estimate). — [EuroS&P 2026 CfW](https://eurosp2026.ieee-security.org/cfw.html)
- **ICLR 2027 workshops:** the call for workshop proposals is out; no agent-security workshop list yet. ICLR 2026 had "Agents in the Wild: Safety, Security, and Beyond" (26 Apr 2026), a precedent for an agent-security workshop at ICLR 2027. — [ICLR 2027 CfW](https://iclr.cc/Conferences/2027/CallForWorkshops); [ICLR 2026 Agents in the Wild](https://iclr.cc/virtual/2026/workshop/10000781)

### Ranked list (fit for an empirical, MSc-scale, gateway-evaluation study)

| Rank | Venue | Fit | Format / limit | 2027 deadline | Status |
|---|---|---|---|---|---|
| 1 | **AISec 2027** (ACM CCS workshop) | High: AI-security workshop; welcomes empirical defense evaluations; ACM proceedings | Page limit not verified this session | **~late July 2027** (2026: 24 Jul) | ESTIMATE |
| 2 | **NordSec 2027** | High: Nordic (Oulu), LNCS, agentic AI security in the 2026 topics; more accessible for a first paper | 16 pp LNCS excl. refs (2025 rule) | **~mid-Aug 2027** (2026: 17 Aug) | ESTIMATE |
| 3 | **STALA 2027 @ NDSS** | Very high topically (access control, runtime monitoring, security–utility trade-offs) | 4 pp short/position/experience; 8 pp full | **11 Dec 2026** | VERIFIED; only feasible as a design + pilot position paper |
| 4 | **CAIN 2028** (ICSE co-located) | High on the SE side: "agentic software beyond coding agents" + security/safety; values engineering evidence | 10+2 pp full; 5+2 short (2027 rule) | **~late Oct 2027** (2027: 30 Oct 2026) | ESTIMATE (CAIN 2027 closed) |
| 5 | **ML workshop on agent safety/security** (ICML 2027 / NeurIPS 2027) | Medium-high: visibility; often non-archival, so it does not block a later conference paper | Typically 4–9 pp | ICML workshops ~late May 2027; NeurIPS workshops ~late Aug–Sept 2027 | ESTIMATE (no 2027 lists found) |
| 6 | **SaTML 2028** | Medium: full conference, higher bar; would need adaptive attacks and more models | Research/SoK/position | **~late Sept 2027** | ESTIMATE (2027 closed) |
| 7 | **AsiaCCS 2028** / IEEE S&P or EuroS&P 2027 workshops (DLSP etc.) | Medium: AsiaCCS is a 12-page full paper with a high bar; S&P/EuroS&P workshop deadlines are unknown | 12 pp (AsiaCCS) | AsiaCCS 2028 R1 ~Aug 2027 (estimate); DLSP/EuroS&P workshops ~Feb–Apr 2027 (estimate) | ESTIMATE |
| 8 | **Journals:** Computers & Security; JSS (In Practice / new ideas); Empirical Software Engineering; IEEE Software (practitioner-facing) | Medium: rolling submission, no deadline pressure; JSS/EMSE value empirical SE rigor and pre-registration | Journal length | Rolling | n/a |
| — | **arXiv-first** | Do it at thesis submission (~May 2027) to establish priority; compatible with double-blind venues (check each anonymity policy) | — | — | — |

### Inferences
- **Recommended timeline:** (i) optionally submit a **4-page STALA position/experience paper by 11 Dec 2026** (design, threat model, pilot data, sensitivity-block design). Low cost, and early reviewer feedback before main data collection. (ii) Finish the thesis (May 2027), then post on arXiv. (iii) Submit the full empirical paper to **AISec 2027 (~late July)**. If rejected, retarget to **NordSec 2027 (~mid-Aug)** or **CAIN 2028 (~late Oct)**. (iv) Optionally present a non-archival version at an ICML 2027 agent workshop (~late May) for visibility.
- CAIN 2027 closed in Oct 2026. Its journal-first track only covers papers accepted by 15 Dec 2026, so it is not usable either.
- AsiaCCS 2027 Round 2 (11 Dec 2026) is unrealistic: it needs full results now and a 12-page paper.

### Gaps
- **Acceptance rates were not verified** in this session for any venue (AISec, NordSec, CAIN, STALA, SaTML, AsiaCCS). Do not quote numbers without checking each venue's front matter or the proceedings preface.
- The AISec page limit and the 2027 AISec/NordSec dates are not announced. Figures in the table are estimates from the 2026 editions.
- I found no 2027 ICML/NeurIPS/ACL/EMNLP workshop lists (these are announced roughly Feb–Apr 2027), and no LAST-X (NDSS) 2027 call was checked.
- Industrial-track options (ICSE-SEIP, FSE Industry, SEAA, PROFES, XP, SANER) were not checked this session because of the tool budget. SEAA and PROFES typically have spring deadlines (unverified).

---

## Q8. What reviewers at the top 3–5 venues would expect beyond an MSc thesis

### Takeaway
Across security venues the recurring expectations are a clear threat model, an **adaptive-attack component**, the security–utility trade-off, open artifacts, and statistical rigor. SE venues (CAIN) will instead push on engineering realism, specification burden and generalizability.

### Cited Findings
- STALA reviewers "emphasize technical quality, clear threat models, and rigorous experimental evidence", encourage releasing code and datasets, and list "adaptive evaluation of guardrails and security–utility trade-offs". — [STALA 2027 CFP](https://www.ndss-symposium.org/?p=25367)
- Since Nasr et al. (2025/2026), a defense evaluation without adaptive attacks is considered incomplete. — [arXiv 2510.09023](https://arxiv.org/html/2510.09023v1)
- ABC reporting items: open harness, statistical significance, trivial baselines, construct validity. — [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5)
- CAIN requires anonymized artifact links and excludes purely model-centric work; it focuses on agentic systems beyond coding and on system-level security. — [CAIN 2027 CfP](https://conf.researchr.org/track/cain-2027/cain-2027-call-for-papers)
- AsiaCCS discourages ML-primary papers without a security connection and has no formal artifact evaluation, but encourages public artifacts. — [AsiaCCS 2027 CFP](https://asiaccs2027.cityu.edu.mo/call-for-papers/)

### Inferences: a prioritized "paper upgrade" list
1. **Adaptive attacks** (AISec, SaTML, STALA): at least a human-written adaptive set plus a small automated attacker loop aimed at *within-authority* misuse under C3.
2. **More or stronger models**: add at least one frontier-tier model (on a subset if budget is tight) so the results are not dismissed as "weak models attempt more". Report the attempt rate as a function of model capability.
3. **Open artifact**: a resettable service, the gateway, policies C1–C3, the case set, the scorer, and raw episode logs, under an anonymized link at submission. This alone is a differentiator for workshops.
4. **Comparison to an existing benchmark or defense**: port a small AgentDojo-style suite or compare against a Progent-style or CaMeL-style policy baseline, to establish external validity beyond the synthetic worksite domain.
5. **Larger held-out set** (≥50 cases across ≥2 independent families) and the case-clustered statistics from Q6.
6. **Ablations**: C3's record-limits vs field-limits vs effect-limits separately, to show which component carries the value. Also the incomplete/overbroad permission sensitivity curve.
7. **Specification-burden evidence** (CAIN especially): authoring time, record size, and error rates when a second person writes task records.
8. **Industrial realism** (CAIN/NordSec): a short validation interview with one or two practitioners, or a mapping of the order-draft domain to a real industrial workflow, to support the "industrial" claim.

### Gaps
- I did not retrieve explicit reviewer guidelines for AISec or NordSec. The expectations listed here are inferred from CFPs and the literature norms above.
