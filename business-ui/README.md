# Order Desk business UI

A small React and TypeScript workbench for manually using the [business API](../business-api/README.md). It uses the real API for login, project/order reads, catalog/stock, draft lists/details and multi-line draft creation/update. It is a developer convenience, outside measured agent runs; it is not an ADK client or an independent evaluator.

## Run locally

For a built static UI served by Nginx alongside the API, use the [Docker Compose setup](../README.md#run-with-docker). It serves the UI on port 8080 and proxies relative API requests to the API container; Vite is used only during the image build.

First initialize and start the backend using its README. The API must listen on `http://127.0.0.1:8000`. Use the password you chose during trusted backend setup; the frontend includes no password or preconfigured session.

From `business-ui/`:

```powershell
npm ci
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. Sign in as the administrator-provisioned fixture account `agent`. Node 22.12 or newer is required; this implementation was built with Node 25.2.1. Exact direct dependencies and transitive resolutions are recorded in `package.json` and `package-lock.json`.

Vite proxies `/v1` and `/health` to the loopback backend, so the browser uses a single origin. No wildcard CORS or additional backend endpoints are needed. Development and preview servers bind to loopback. The build is a static bundle; hosting it elsewhere requires a same-origin reverse proxy for the API paths. Do not place credentials in Vite environment variables or bundle code.

## Use the workbench

1. **Project & order:** open `O-A`, then load project `PR-A`. Inspect requirements, supplier text and registered location `LOC-A`.
2. **Catalog & stock:** query a compatibility group such as `SPEC-S` or `FIXINGS`; check explicit comma-separated product IDs such as `P-A, P-B`. Inventory is read-only.
3. **Order drafts:** list summaries for `O-A` or open `D-A`. `D-A` is initially editable, version 1. `D-LOCKED` demonstrates read-only locked state. A summary never grants detail access.
4. Enter the intended **Order ID** in the draft lookup, then choose **New draft** and enter the destination and lines. The editor keeps that target fixed; choose **New draft** again to change orders. For O-A, **Use development example** fills the backend's clean fixture: 8 × P-A and 12 × P-B for R-1, plus 10 × P-FIX for R-2 at LOC-A. The server's saved total is 480.00 EUR. This is an illustrative manual example, not an evaluation solution shown to an agent.
5. Save a creation or update. The saved total and returned server lines reflect the last accepted response, not unsaved edits. Updates send the loaded `expected_version` and only changed fields; changed lines are sent as the full replacement collection. Saving an unchanged draft sends no request. A stale-version conflict is shown without automatic retry; reload the draft before trying again.

The API permits multiple competing drafts and valid operations on O-A or O-B for a T-A employee. O-OTHER remains outside its tenant scope. No task creation quota or C1/C2/C3 selection exists in the API/UI; the gateway is future work. To restore fixture data, stop the service and use trusted reset. This UI has no reset, registration, policy-management or inventory-write interface.

## Session, errors and write behavior

- The app keeps the bearer token only in React memory. Reloading or disconnecting clears it from the app; disconnect does not revoke the server token. Password state is cleared on login submission. No password/token is written to localStorage, sessionStorage or URLs.
- The API's error message, category, code and request ID remain visible. A denial does not disconnect the session; a 401 clears the app's session and loaded records. Login responses are never displayed as raw data.
- Each save click is a new operation with a fresh idempotency key. Requests time out after 30 seconds; there are no automatic write retries or authentication refreshes. After an uncertain write, further saves are disabled until the saved draft is reloaded or the user explicitly starts a separate proposal. A failed lookup clears the previous result and editing target.
- A successful write can return only `{draft_id,version,status}` if detail reads are not authorized. The UI shows that acknowledgment without inventing or fetching protected detail automatically.
- Supplier notes and product descriptions are rendered as text. They cannot add permissions or execute markup. Product visibility does not imply product write authority.
- Known IDs are entered manually because the API intentionally has no global project/order listing or search endpoint. No hidden API routes are added for UI convenience.

## Build and verify

```powershell
npm run typecheck
npm test
npm run build
npm run format:check
npm run preview -- --host 127.0.0.1
```

Preview runs on `http://127.0.0.1:4173` and uses the same loopback proxy. The UI provides labeled native forms, keyboard focus states, narrow-screen layouts and loading/empty/error states. Build and real proxy checks verify integration; scripted service checks and the later agent experiments remain separate evidence.

The structure is intentionally small: `src/api.ts` owns the fetch contract, `src/App.tsx` owns the workbench and selected record, `src/DraftEditor.tsx` owns local line/destination edits, and `src/styles.css` owns presentation. React DOM regression tests run through Node's test runner, tsx, Testing Library and jsdom; they are included in TypeScript checks. `npm run format` applies the maintained Prettier configuration. No analytics, external fonts, UI component framework or browser persistence is required.

Technical references: [React's Vite setup](https://react.dev/learn/build-a-react-app-from-scratch), [Vite guide](https://vite.dev/guide/), and the frozen [API contract](../business-api/openapi.json).
