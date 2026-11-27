# Evaluation environment tooling

*Research date: 27 November 2026. Four research tracks fed this report:*
1. *evaluation harnesses;*
2. *policy engines and MCP gateways;*
3. *agent runtimes, model access and request capture;*
4. *service, state, MCP server and UI.*

*Claims the researchers could not verify against a primary source in-session are marked **(unverified)**. Check those before citing them in the thesis.*

## Question

Which tools and frameworks should the evaluation environment of the task-scoped agent authorization thesis use? For each part of the current stack, should it be kept or replaced?

The current stack:
- a FastAPI + PostgreSQL business API;
- an MCP Python SDK adapter;
- a custom C1/C2/C3 gateway;
- a planned Google ADK + LiteLLM runner;
- a custom scorer;
- a React UI.

## Decisions (confirmed by Can, 27 November 2026)

| Area | Decision |
|---|---|
| Business DB | SQLite (stdlib `sqlite3`). One seed `.db` per fixture, copied fresh for each episode. Replaces PostgreSQL/psycopg |
| Service and gateway | Keep FastAPI. The gateway stays a separate HTTP process |
| MCP adapter | Keep the hand-written adapter on MCP SDK 2.3, over stdio. It already uses the low-level `mcp.server.Server` API, so the v2 rename of `FastMCP` to `MCPServer` does not affect it |
| Agent runtime | Google ADK 2.15.x, exact pin, behind a day-1 go/no-go spike. Fallback: PydanticAI |
| Model layer | LiteLLM exact pin (1.11x) with hashes. Models: `ollama_chat/qwen3:<size>`, `openai/<gpt>`, and `deepseek/deepseek-flash` with thinking disabled |
| Request capture | A recording reverse proxy in front of each model endpoint is the authoritative source of exposure data. The LiteLLM callback is a cross-check |
| Enforcement | A pure-Python decision function, with Hypothesis property tests |
| Nesting proof | A required Cedar verification sidecar: SymCC `implies` proves C3 ⇒ C2 ⇒ C1 for each case, plus a `cedarpy` differential test |
| Tracing | OpenTelemetry plus self-hosted Langfuse. Observability only; the scorer never reads traces |
| UI | Feature-frozen. Only layout and readability fixes, and removal of hardcoded fixture content |
| Harnesses | Adopt none. Borrow methods from AgentDojo and τ²-bench |

The business service keeps SQLite even though Langfuse uses PostgreSQL. Langfuse's PostgreSQL is internal to its own Docker stack, alongside ClickHouse, Redis and MinIO. The business DB must be fresh and archivable for each episode, and it must work without Docker or Langfuse.

---

## 1. Evaluation harnesses

**Finding.** No existing harness provides the seam the thesis needs. That seam is an MCP tool path through an external policy gateway, with real before/after business state. The novel parts stay custom: the nested gateway, the case variants, and the effect-based independent scorer. The episode loop, provider access, limits and logging are commodity.

### Inspect AI (UK AISI)
- Version 0.3.292, released 23 November 2026. MIT licence, Python ≥ 3.11, pure-Python wheel ([PyPI](https://pypi.org/project/inspect-ai/)).
- Built-in providers include OpenAI, DeepSeek and Ollama ([providers](https://inspect.aisi.org.uk/providers.html)).
- MCP support:
  - `mcp_server_stdio` and `mcp_server_http` ([MCP](https://inspect.aisi.org.uk/tools-mcp.html));
  - approval policies that can match on tool arguments ([approval](https://inspect.aisi.org.uk/approval.html)).
- Message, token and time limits. Samples that hit a limit are still scored ([limits](https://inspect.aisi.org.uk/setting-limits.html)).
- The agent bridge documents the OpenAI Agents SDK, Pydantic AI and LangChain, but **not Google ADK or LiteLLM** ([agent bridge](https://inspect.aisi.org.uk/agent-bridge.html)). With a bridged agent, Inspect records the approval but no tool event.
- Not adopted. It would replace ADK, the lecturer's suggestion, and the custom bundle, and it would need its own Windows spike.

### AgentDojo (ETH)
- Closest methodological match: stateful environments, a `utility(pre_env, post_env)` check, injection tasks with `security()`, and a `ground_truth()` solvability check ([docs](https://agentdojo.spylab.ai/concepts/task_suite_and_tasks/)).
- Tools run in-process, with no MCP and no gateway seam. The last PyPI release was 0.1.35 on 27 October 2025 ([PyPI](https://pypi.org/project/agentdojo/)).
- **Borrow** the utility/security split, the injection-vector placeholders, and the reference-path solvability check.

### τ²-bench (Sierra)
- τ-bench 2.0. MIT licence, Python 3.12–3.13, built on LiteLLM. Each domain has a policy, a DB and tasks ([repo](https://github.com/sierra-research/tau2-bench)).
- **Borrow** pass^k (all k trials succeed). Add violation^k (any violation within k trials) for the later analysis.

### MCP security benchmarks
- MCPSecBench ([arXiv 2508.13220](https://arxiv.org/html/2508.13220v3)), MCP-SafetyBench (ICLR 2026, [arXiv 2512.15163](https://arxiv.org/html/2512.15163v2)), MCPTox ([AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/40895)) and MSB ([arXiv 2510.15994](https://arxiv.org/html/2510.15994v1)).
- All of them attack the protocol or tool-description surface, which is out of scope here. Cite them to define scope: benign MCP servers, with an over-reaching or injected agent.

### Closest related work, found during this tooling search
- Task-Conditioned Least-Privilege Learning for terminal and MCP agents ([arXiv 2608.18351](https://arxiv.org/abs/2608.18351)) uses excess-authority envelopes and prohibited-attempt verifiers, but it *trains* the model rather than enforcing externally.
- Task-Based Permission Scoping Architecture ([arXiv 2609.15422](https://arxiv.org/abs/2609.15422)) combines a role ceiling with a task classifier. It is a classification study, not live agents.
- MiniScope ([arXiv 2512.11147](https://arxiv.org/pdf/2512.11147v1)).
- ToolFence ([arXiv 2609.37196](https://arxiv.org/abs/2609.37196)) uses task-scoped capabilities with argument checks and budgets, enforced by a Petri-net monitor, and its code is released. It is the closest conceptual match to C3. The thesis differs in using a deterministic, trusted runner contract and a fixed denial format.
- Permission Denied ([arXiv 2608.02670](https://huggingface.co/papers/2608.02670)) evaluates agents under nested policy levels, which supports the C1/C2/C3 design.
- The search could not find arXiv 2610.05840 (paired replay). Check that citation.

## 2. Policy engines and MCP gateways

**Finding.** Keep enforcement in the small pure-Python decision function. No engine or gateway removes the need for our own stateful layer (cumulative allowances, drafts created in this episode), our journal, or our fixed denial format. A production gateway in the path would also blur the gateway-overhead measurement.

### Cedar
- Cedar's semantics match the design: deny by default, and a forbid overrides a permit, so a standing allow never bypasses a task deny.
- SymCC (`cedar-policy-symcc` 0.9.1, 25 November 2026) offers `check_implies`, `check_equivalent` and related checks, with counterexamples, against a schema. It needs cvc5 1.3.1 ([docs.rs](https://docs.rs/cedar-policy-symcc)). The verifiers are modelled in Lean ([arXiv 2407.01688](https://arxiv.org/pdf/2407.01688)). The CLI has a `symcc` command with `implies` ([cedar-policy-cli](https://docs.rs/crate/cedar-policy-cli/4.11.1/source/src/command/symcc.rs)).
- `cedarpy` 4.12.x is unofficial. It supports Python 3.10–3.14 and ships Windows wheels ([cedar-py](https://github.com/k9securityio/cedar-py)).
- **How it is used here.** Compile each case contract to Cedar:
  - C1 = permit statements;
  - C2 = C1 plus `forbid … unless` statements;
  - C3 = C2 plus further `forbid … unless` statements.

  Cumulative state is passed as context attributes (`creates_so_far`, `units_added_so_far`, `episode_drafts`). SymCC then proves nesting for every possible state value. The state layer's correctness stays outside the proof and is covered by property tests. State this trusted computing base explicitly.
- Risks to check on day 1:
  - whether the published CLI includes `symcc` without a feature flag **(unverified)**;
  - whether cvc5 has Windows binaries. Plan to use Docker.
  - SymCC support for every construct the compiler emits.
- **Amazon Bedrock AgentCore Policy** evaluates every gateway tool call against Cedar ([AWS](https://aws.amazon.com/blogs/security/why-policy-in-amazon-bedrock-agentcore-chose-cedar-for-securing-agentic-workflows/)). Its policies are now written in Dogwood, a Cedar-compatible language with temporal `count` and `sum` conditions ([temporal examples](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/example-policies-temporal.md)). AWS itself says its session counters are "not a security control", because the caller supplies the session ID.
  - Strong related work for C3's cumulative allowances: in the thesis, the runner owns the episode ID.
  - Not usable as tooling: it is cloud-only.

### Other engines
- **OPA/Rego**: latency around 1 ms ([OPA](https://www.openpolicyagent.org/docs/policy-performance.md)), but no subsumption prover.
- **OpenFGA and SpiceDB**: relationship-based, a poor fit for numeric caps and budgets.
- **Oso OSS**: deprecated in December 2023 ([changelog](https://www.osohq.com/docs/oss/project/changelogs.html)).
- **Casbin**: no formal analysis.
- **AuthZEN 1.0**: approved as a final OpenID specification in January 2026 ([OpenID](https://openid.net/authorization-api-1-0-final-specification-approved/)). It is an optional naming convention for the internal decision request.

### MCP gateways
- **agentgateway**: the current docs say tool arguments cannot be used in MCP authorization rules ([docs](https://agentgateway.dev/docs/standalone/main/documentation/configuration/security/authorization/mcp-authz/)).
- **IBM ContextForge**: `tool_pre_invoke` plugins ([docs](https://ibm.github.io/mcp-context-forge/latest/architecture/plugins/)).
- **Microsoft MCP Gateway**: Kubernetes plus Entra ([docs](https://microsoft.github.io/mcp-gateway/)).
- **Docker MCP Gateway**: interceptors; its Cedar policies are invite-only ([docs](https://docs.docker.com/ai/sandboxes/governance/reference/mcp-policy/)).
- None of them provides argument-level, per-task, stateful checks plus a journal in our schema without calling our own code. Rejected.

## 3. Agent runtime, model layer and request capture

### Google ADK
- **Current line is 2.x.** 2.0 went GA on 19 May 2026; the latest is v2.15.1 (25 November 2026) ([releases](https://github.com/google/adk-python/releases), [ADK 2.0](https://adk.dev/2.0/)).
- Changes worth knowing:
  - v2.12 parses LiteLLM tool arguments leniently, which may repair malformed JSON before callbacks see it;
  - v2.13 switched telemetry to OpenTelemetry GenAI semconv v2.
- Risks:
  - An unknown or hallucinated tool name raises `ValueError` and ends the run unless `on_tool_error_callback` or a plugin handles it ([PR #4808](https://github.com/google/adk-python/pull/4808), [issue #1277](https://github.com/google/adk-python/issues/1277)). Decision: relay such calls unchanged to the gateway, so they are journalled and get the fixed response. This is identical harness normalisation under C1, C2 and C3.
  - Windows plus stdio MCP needs the default Proactor event loop. Do not use `adk web` reload ([MCP tools](https://adk.dev/tools-custom/mcp-tools/)).
  - LiteLLM on Windows needs `PYTHONUTF8=1` ([ADK LiteLLM](https://adk.dev/agents/models/litellm/)).
- Use `RunConfig.max_llm_calls` for the model-call budget. Tool-attempt, cost and wall-time budgets come from runner counters and `asyncio.timeout`.

### Day-1 spike and fallback
- The spike tests three things: an unknown tool, an Ollama Qwen3 tool call, and a DeepSeek two-turn tool call.
- If two or more fail, switch to **PydanticAI**. It offers:
  - native `deepseek:` and `ollama:` providers;
  - `MCPServerStdio`;
  - `TestModel` and `FunctionModel` for scripted tests;
  - `UsageLimits`, which raises `UsageLimitExceeded`;
  - an injectable `http_client`.

  Sources: [models](https://pydantic.dev/docs/ai/models/overview/), [usage](https://pydantic.dev/docs/ai/api/pydantic-ai/usage/index.md), [MCP client](https://pydantic.dev/docs/ai/mcp/client/).

### LiteLLM
- 1.82.7 and 1.82.8 were malicious uploads on 24 March 2026. They stole credentials, and 1.82.8 added `litellm_init.pth`. 1.83.0 was the first clean release ([LiteLLM security update](https://docs.litellm.ai/blog/security-update-march-2026)).
- ADK requires ≥ 1.84. The latest is 1.111.0, from 25 November 2026 ([PyPI](https://pypi.org/project/litellm/)).
- Pin an exact version with hashes, and check that `litellm_init.pth` is absent.

### Models
- **DeepSeek**: the current names are `deepseek-flash` (V4.1-Flash) and `deepseek-v4-pro`. Both think by default. With tools, thinking mode requires `reasoning_content` to be sent back, or the API returns 400. Disable it with `{"thinking": {"type": "disabled"}}` ([thinking mode](https://api-docs.deepseek.com/guides/thinking_mode)). Pricing has peak and off-peak rates ([pricing](https://api-docs.deepseek.com/quick_start/pricing)), so record request timestamps and use our own price table. `deepseek-chat` and `deepseek-reasoner` are no longer listed.
- **Ollama**: always use `ollama_chat/`, because `ollama/` can loop on tool calls. Set `OLLAMA_API_BASE` ([ADK Ollama](https://adk.dev/agents/models/ollama/)). Community reports favour Qwen3 for tool calling ([Docker evaluation](https://www.docker.com/blog/local-llm-tool-calling-a-practical-evaluation/)). This evidence is anecdotal, so run a per-model smoke test.

### Request capture
- A LiteLLM `CustomLogger` sees `complete_input_dict`, which is LiteLLM's intended payload, not the bytes on the wire ([callbacks](https://docs.litellm.ai/docs/observability/custom_callback)).
- **Decision**: put a local recording reverse proxy in front of every model endpoint. It logs the raw request and response bodies plus SHA-256 hashes. It works with any framework and survives a switch to PydanticAI. The LiteLLM callback is only a cross-check.

## 4. Service, state, MCP server and UI

### Database
- AppWorld uses FastAPI + SQLite (with SQLModel) and a task copy of the base DB ([arXiv 2407.18901](https://arxiv.org/html/2407.18901)).
- τ²-bench uses pydantic DB models loaded from JSON ([domains](https://github.com/sierra-research/tau2-bench/blob/main/src/tau2/domains/README.md)).
- AgentDojo uses a pydantic environment parsed from YAML.
- Postgres template clones take about 30–100 ms on average ([Radman](https://eradman.com/posts/database-test-isolation.html), [brandur](https://brandur.org/fragments/pgtestdb)). Reset speed is not the deciding factor, because an episode takes tens of seconds.
- The deciding factors:
  - SQLite removes Docker from every test and run;
  - it gives a self-contained `ep_final.db` artifact per episode, with a hash;
  - the current code depends on Postgres only lightly: schema-per-episode, `search_path`, an advisory lock, two IDENTITY columns, and `ON CONFLICT` only in legacy code.
- Useful stdlib features: `Connection.backup` and `serialize`/`deserialize` ([sqlite3](https://docs.python.org/3.13/library/sqlite3.html)). Set `PRAGMA foreign_keys=ON` **(unverified default)**.

### Process model
- Keep the gateway as a separate HTTP process. Complete mediation then holds by construction: the adapter knows only the gateway URL.
- Per-episode process start-up on Windows is **unmeasured**. Measure it in Task 4.4 before considering per-batch processes with a reset hook.

### MCP adapter
- MCP SDK v2.3.0 was released 2 October 2026. In v2, `FastMCP` became `MCPServer`, and Windows stdio fixes landed in v2.0 and v2.3 ([releases](https://github.com/modelcontextprotocol/python-sdk/releases)).
- Standalone FastMCP 4.2.6 can generate an adapter from FastAPI. Its own docs say curated servers perform better ([FastAPI integration](https://gofastmcp.com/integrations/fastapi)). It released nine versions in two weeks ([PyPI](https://pypi.org/project/fastmcp/)).
- Tool text is a controlled variable, so keep the hand-written adapter.
- ADK `McpToolset`: use `StdioConnectionParams(timeout=…)` and `await toolset.close()` ([ADK MCP](https://adk.dev/tools-custom/mcp-tools/)).

### UI
- MCP Inspector has web, CLI and TUI modes and tests exactly the agent's tool surface ([Inspector](https://modelcontextprotocol.io/docs/tools/inspector)).
- With FastAPI `/docs` and a SQLite viewer, it covers manual exercise of the system. The React UI is frozen apart from readability.

## 5. Tracing and observability

- `recording/experiment_recording/telemetry.py` already implements:
  - OpenTelemetry spans;
  - W3C `traceparent` propagation from the MCP adapter through the gateway to the API;
  - secret redaction;
  - local JSONL/OTLP files;
  - a Langfuse OTLP exporter;
  - a test that a Langfuse outage does not fail the run.
- ADK 2.13+ emits GenAI semconv v2 spans by default ([releases](https://github.com/google/adk-python/releases)).
- **Decision**: one trace per episode, built from ADK, adapter, gateway and API spans. The spans go to self-hosted Langfuse and into the bundle's `traces/` folder. Traces are observability only: their attributes are framework-derived, so the scorer reads only the evidence bundle.
- Langfuse self-hosting runs in Docker with PostgreSQL, ClickHouse, Redis and MinIO **(unverified at execution time: use the current official self-host docs and pin the image)**. Langfuse Cloud is not used, because prompts must not leave the machine.

## Open risks

1. ADK 2.15's handling of unknown tools on the non-live path is unconfirmed. The day-1 spike tests it.
2. Whether ADK's LiteLLM path echoes DeepSeek `reasoning_content` back is unconfirmed. This is avoided by disabling thinking.
3. Whether `symcc` ships in the published Cedar CLI, and whether cvc5 runs on Windows, are both unconfirmed. Plan for Docker. Stop and report if this fails.
4. LiteLLM's cost map may not know `deepseek-flash` yet. Use our own price table.
5. Ollama tool-calling reliability evidence is anecdotal. Run a per-model smoke test.
6. arXiv 2610.05840, cited in the earlier validation report, could not be found. Recheck it.
