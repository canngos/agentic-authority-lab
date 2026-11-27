# Business service and permission flows

**10 November 2026 clarification:** These are future architecture drafts, not evidence of an implemented gateway. Depicted API-embedded experimental checks are superseded by the [responsibility review](../business/AUTHORIZATION_REVIEW.md). The current API implements account/tenant access and business rules; the future gateway will precede it externally.

The editable [diagrams.net file](business_service_permissions.drawio), diagram revision **0.2 dated 9 November 2026**, accompanies the [RSD](../RSD.md) and [DSD](../DSD.md). It uses native shapes, text and connectors rather than a flattened image. The revision separates the former crowded structure page into focused flow views; it does not add business scope.

Open it at [diagrams.net](https://app.diagrams.net/) using **File > Open From > Device**. Reopen the updated file if an older copy is already loaded. Select a page using the tabs at the bottom, starting with **01 System flow**. The diagram is stored locally; no public board or cloud sharing is required.

| Page | Purpose |
|---|---|
| 01 System flow | One clear task case → AI agent → MCP/API → gateway → service → business database path, with the permission input above |
| 02 Task setup | Load the case, restore isolated state, bind permissions, authenticate and start a fresh agent |
| 03 Allowed call | Numbered sequence showing policy lookup, business preflight, final permission checks, database commit and result return |
| 04 Denied call | Wrong-draft example showing denial feedback, the next agent action and an unchanged business database |
| 05 Evaluation | Trace store and private truth feed the independent scorer; results support researcher review |
| 06 Permissions | C1/C2/C3 checks, illustrative service-valid probes and the separate sensitivity concept |
| 07 Business data | Simplified project, order, requirement, draft, product and inventory relationships |
| 08 Endpoints | A readable tool-to-HTTP mapping; authentication/control are separate |

Each page has short labels and generous spacing. The main path does not include every logging, setup or evaluator connection. Read the detailed views for those paths rather than interpreting an omitted overview arrow as permission to bypass mediation.

The generic **AI agent** boxes represent the selected ADK runtime. One fresh model-backed ADK agent handles each episode; the diagram does not imply a multi-agent workflow. ADK version/provider details remain in the planning-stage RSD/DSD.

## Previews and editing

Matching PNG and SVG layout previews are available in [previews](previews). Useful starting views are the [system flow](previews/01-system-flow.png), [allowed call](previews/03-allowed-call.png), [denied call](previews/04-denied-call.png), and [evaluation](previews/05-evaluation.png). These are generated directly from the same layout source; they are not screenshots of the diagrams.net editor. The `.drawio` file is the editable deliverable.

[build_diagrams.py](build_diagrams.py) regenerates the editable XML and previews using Python and Pillow. Regeneration replaces the generated files, so preserve independent manual edits before running it. The original crowded diagram is preserved as [revision 0.1](archive/business_service_permissions_v0.1.drawio).

Blue denotes trusted context/infrastructure; purple denotes the model/runtime; green denotes business state or committed effects; orange denotes authorization; red denotes denial or private evaluation boundaries. Colors are visual aids, not formal security labels.

All pages remain **design drafts**. Multiple lines, compatible substitutes, task budgets, and read-only inventory without reservations are confirmed initial business scope. Authentication placement and implementation stack remain proposed choices, as documented in RSD section 1.1. Exact model choices, sample sizes and numeric run limits remain development/pilot decisions. Illustrative quantity ceilings in page 06 are policy probes with sufficient stock, not inventory values of every business scenario.

The business API gateway must mediate every business route. The permission provider and intended-authority oracle remain outside the model tool catalog. Scope checks precede protected disclosure; private business preflight precedes projected-effect checks and commit. All configurations retain identical tools and shared business rules.

An episode ends when the agent finalizes/escalates or reaches a runner limit, not when a goal predicate first becomes true. The independent evaluator inspects the complete recorded episode. A denial allows further attempts within the fixed budget.
