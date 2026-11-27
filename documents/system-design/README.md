# System specification drafts

The RSD/DSD v0.5 and editable diagrams describe the agreed thesis direction and implementation structure. Can has authorized the business API and React convenience UI, and subsequently requested PostgreSQL with database-backed users/roles. The shared API has no experimental gateway/configuration switches. The separate gateway now implements task enforcement; agent experiments remain later work. See the [gateway plan](gateway/PLAN.md) and [implementation guide](gateway/README.md).

- [Environment readiness](ENVIRONMENT_READINESS.md): the PLAN.md running record, with the baseline (27 Nov) and the rework map; later phases append results.
- [Requirements Specification Document](RSD.md): scope, business rules, functional requirements, acceptance cases and decision status.
- [Tracing plan](tracing/PLAN.md) and [recording guide](tracing/README.md): implemented OpenTelemetry/Langfuse integration, local records, scripted verification and remaining runtime work.
- [Hugging Face literature follow-up](../literature/huggingface-review-2026-11/HUGGINGFACE_FOLLOWUP_2026-11-11.md): downloaded ScopeGate, APort, SABench and Authorization Drift papers, artifact checks, and implications for the evaluator and case design.
- [Detailed Design Specification Document](DSD.md): architecture, entities, API/MCP mapping, permission semantics, transactions, traces, runner and scoring.
- [Business API implementation plan](business/PLAN.md): phased work, deliverables and readiness checks before ADK integration.
- [Business implementation review](business/IMPLEMENTATION_REVIEW.md): adopted engineering decisions, supervisor checks and actual readiness status.
- [API responsibility review](business/AUTHORIZATION_REVIEW.md): restriction inventory, business/account classification, corrections and future gateway boundary.
- [Evaluation walkthrough](EVALUATION_WALKTHROUGH_2026-11-10.md): actual API fixtures, worked legitimate/overreach flows, illustrative C1/C2/C3 decisions, scoring, and unresolved external-gateway integration details.
- [PostgreSQL and user administration](business/POSTGRESQL.md): connection setup, identity/role tables, user provisioning, reset and legacy migration.
- [Editable diagrams.net file](diagrams/business_service_permissions.drawio): revision 0.2 with eight focused flow/reference pages. Start with **01 System flow**.
- [Diagram guide](diagrams/README.md): page contents and viewing instructions.

Read the decision-status table in RSD section 1.1 first. The project/worksite scope, core experimental requirements, multiple lines, stock shortages, permitted substitutes, task budgets and read-only inventory without reservations are agreed. Adopted engineering defaults and remaining open decisions are distinguished explicitly. Consult the implementation review for verified software behavior; specifications do not establish experimental findings.

ADK is the selected agent framework, with one fresh model-backed agent per episode and the same framework across C1/C2/C3. The exact ADK version and integration are still to be planned and validated. The implementation uses FastAPI, PostgreSQL and private client-side login. The manual React UI is outside experimental agent execution.

The `.drawio` XML, page IDs/connectors, local links, box bounds and text fit are structurally checked. Matching PNG/SVG layout previews provide readable views of the task, tool-call and evaluation paths. See the [diagram guide](diagrams/README.md) for previews and editing instructions.

Source context: [agreed study design](../thesis-planning/AGREED_STUDY_DESIGN_2026-11-08.md) and [literature assessment](../literature/LITERATURE_VALIDATION_2026-11-08.md).
