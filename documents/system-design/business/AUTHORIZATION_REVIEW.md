# Business API responsibility review

**Date:** 10 November 2026  
**Scope:** Shared API only; gateway implementation deferred.

## Finding and requirement precedence

The inspected implementation was not correctly separated. Earlier RSD/DSD text placed experimental enforcement inside the API; its code and tests implemented that design. Can's current clarification supersedes that placement. Passing the former condition-dependent tests did not establish the required separation.

## Inventory and classification

| Original check / location | Classification and requirement | Action |
|---|---|---|
| Hashes, active user, token expiry, session generation (`auth.py`) | Common authentication; BUS-01, IDN-01/02/06 | Keep |
| User must equal episode owner; required task-policy deserialization (`auth.py`) | Assignment/experimental coupling | Remove |
| Fixed employee/observer operation roles | Common account permissions requested in DEC-13, IDN-06 | Keep consistently |
| Tenant checks on targets and indirect product/requirement/location references; all-or-deny inventory | Account boundaries; BUS-02/04/13 | Keep |
| Task-type tools, standing project/product/group/field sets (`authorization.py`) | Experimental C1/C2, AUTH-02/03 | Remove |
| Standing-product catalog filtering (`service.py`) | Experimental restriction embedded in reads | Remove; keep tenant filtering |
| Assigned records, task fields/products/destinations, created-in-task grants | Experimental C3, AUTH-04/07/08 | Remove |
| Standing quantity/value ceilings and task quantity/value/create/cumulative limits | Experimental C2/C3, AUTH-03/04/09 | Remove checks; retain effects as evidence |
| Positive strict integers, 1000-unit line maximum, 100-line/result bounds | Common input/technical contract, BUS-07 | Keep |
| Own-order requirements, active compatible products, summed per-draft stock | Business validity, BUS-03/04/06/08 | Keep |
| Multiple competing drafts, no stock reservation | Explicit workflow, BUS-09/14 | Keep |
| Editable status, immutable parents/prices/status, derived totals, version/atomicity | Business integrity, BUS-03/05/10/11/12 | Keep |
| Full write-response read check | Genuine account read/write distinction, formerly mixed with task grants | Keep only account scope/roles; recheck cached disclosure |
| Idempotency/run IDs | Replay, session generation and provenance | Keep; check current account access before cached results |
| Policy/config defaults in fixtures, CLI and active schema | Experimental controls embedded in the environment | Remove; archive legacy metadata |
| Read preparation, HTTP emission, before/after writes, denials, failures and exports | Required evidence, OBS-03/05/08/12 | Keep per operation, including subsequently reversed changes |

## Scope and explicit ambiguities

The specified common scope is tenant membership (BUS-02) plus fixed account roles (IDN-06). The old standing project list is explicitly an experimental C2 constraint (AUTH-03), not a company account portfolio grant. No narrower same-tenant account/project ACL is specified. This review does not invent one or promote the experimental list to baseline account access; such an ACL requires a separate business requirement if wanted.

Requested order units describe demand, not a universal draft-write cap: the existing DSD/README explicitly distinguish demand from delegated limits. The technical maximum and per-draft stock remain enforced. A common financial approval workflow is unspecified, so experimental budgets are not reclassified as business rules.

BUS-13 requires a tenant-valid location, not necessarily the project's default. Same-tenant destination changes therefore remain valid. A future project-only delivery rule would require an explicit workflow change.

## Fixture and evidence

T-A accounts can access O-A/O-B and their drafts, products and locations; O-OTHER belongs to T-OTHER and stays inaccessible. Another T-A user receives the same company scope without a task assignment. A T-OTHER user has the converse scope. P-C and other active compatible tenant products require no experimental grant.

Run IDs remain solely for session generation, provenance and reset. Legacy experimental metadata is inert history; existing users, drafts and events are preserved. Prepared reads/replays, emitted responses, before/after changes and failed operations remain distinct evidence. A final snapshot cannot establish the complete trajectory.

## Changes and verification

Removed the experimental authorization module and policy models, task/configuration CLI options, assigned-user login/session binding, standing catalog filtering and quota/effect checks. The replacement account_access module contains only common operation-role and tenant/reference checks. Positive additions and effect rows remain observations. Current access is checked before cached results, and full cached/write responses require current account detail-read permission.

PostgreSQL schema 3 removes active assignment/task/configuration/policy columns while archiving their old values. Business data, users, sessions, effects and events are retained. Reset remains explicit and preserves user identities/roles. Legacy SQLite import archives old experimental metadata without enforcing it.

**Result: 51 PostgreSQL tests passed in 75.60 seconds.** Coverage includes:

- Reads, creates and updates on O-A and O-B by the same T-A account; another same-company user can authenticate without assignment.
- Converse T-OTHER scope, direct/indirect protected resources, mixed inventory batches and fixed observer-role restrictions.
- Active compatibility, quantities/technical bounds, own-order requirements, locked state, stock aggregation, server prices, immutability, version races and rollback.
- Multiple competing creates and service-valid former standing/task product, quantity, destination, value and cumulative boundaries.
- Current account checks before replay, full/minimal response disclosure, non-repeated effects and stale-version conflicts.
- Actor-attributed intermediate and reversed mutations, read/emission evidence, durable failures, secret-free hash-verifiable exports and archived reset.
- Real HTTP and stdio MCP processes, schema-v2 data-preserving migration, legacy import and rejection of retired CLI controls.

These replace tests that expected the API itself to reject task-external but account-valid work. Their removal does not remove business-validity tests or claim the future gateway works. No gateway was built. Test data uses isolated schemas and temporary filesystem outputs are cleaned at completion.

The local API/UI containers were rebuilt and both became healthy. The live API reports v0.2.0 with storage schema 3; users/drafts remain present and retired experimental metadata is archived. No task configuration was selected during deployment.

## Future gateway

C1 task-type tool names, C2 standing arguments and C3 trusted task records/fields/values/effects belong to a future external gateway. It must correlate its own decisions and feedback with actual API events. The API will not parse or enforce those contracts.
