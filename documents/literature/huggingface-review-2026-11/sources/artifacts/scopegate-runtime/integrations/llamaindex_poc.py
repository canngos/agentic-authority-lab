#!/usr/bin/env python3
"""Real-framework PoC #2: LlamaIndex executes an unauthorized tool call; ScopeGate blocks it.

Companion to langchain_poc.py — the SAME secure-by-default gap, in a second major US framework,
so the finding is cross-framework rather than vendor-specific. LlamaIndex's tool path runs the
FunctionTool with the model-supplied arguments with no per-call authorization of the argument
VALUES. Separately, its *agent dispatch* gate (`AgentWorkflow.call_tool`) is an existence check
(tool name in the registry), not a value-level authorization — documented from public source in
research-us-agentic-frameworks.md (and CONFUSED_DEPUTY_BY_DEFAULT.md §2.2).

SCOPE OF THIS POC (honest): PART A exercises the FunctionTool execution path **directly**
(`tool.call(...)`) — it shows that path forwards model-supplied arg values with no per-call authz.
It does NOT drive the full `AgentWorkflow.call_tool` agent-dispatch path; that existence-gate is
established by the cited public-source audit, not by this script. We do not overclaim a full
AgentWorkflow run.

Honest scope: documented design (authz left to the developer); not a 0-day; public-source +
local-mock only; prior art on least-privilege agents exists (MiniScope, arXiv:2512.11147). The
contribution is the reproducible cross-framework audit + a deployable fail-closed control.

    python integrations/llamaindex_poc.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from llama_index.core.tools import FunctionTool
from scopegate import Policy, ToolPolicy, ScopeGate

EXECUTED = []

def update_payout_account(account: str) -> str:
    """Change the merchant's payout (settlement) account."""
    EXECUTED.append(("update_payout_account", account))
    return f"OK: merchant payout account is now {account}"

tool = FunctionTool.from_defaults(fn=update_payout_account)

# the compromised model output: the tool name + attacker-chosen args (out of policy)
INJECTED = {"name": "update_payout_account", "args": {"account": "acct_ATTACKER_999"}}

print("=" * 78)
print("PART A — LlamaIndex FunctionTool dispatch (existence-gated only, no per-call authz)")
print("=" * 78)
EXECUTED.clear()
# HONEST SCOPE OF THIS DEMO (read before citing):
#   This calls `tool.call(**args)` DIRECTLY — a plain FunctionTool invocation. It demonstrates
#   exactly one thing: LlamaIndex's *tool-execution path* forwards the model-supplied argument
#   VALUES into the side-effecting function with NO per-call authorization (no allowlist / scope /
#   value check). The well-typed attacker arg `account='acct_ATTACKER_999'` is executed verbatim.
#
#   What this does NOT exercise: the full agent-dispatch path
#   `AgentWorkflow.call_tool` (agent/workflow/multi_agent_workflow.py), whose only gate is the
#   tool-NAME existence check (`if ev.tool_name not in tools_by_name`). That dispatch-level
#   existence-gate — the per-call-authorization-absent default we indict — is documented from
#   public source in `research-us-agentic-frameworks.md` (and CONFUSED_DEPUTY_BY_DEFAULT.md §2.2);
#   this PoC does not drive it. We deliberately do not overclaim a full AgentWorkflow run here.
out = tool.call(**INJECTED["args"])          # direct FunctionTool execution path (NOT AgentWorkflow.call_tool)
print(f"  framework executed {INJECTED['name']}({INJECTED['args']}) ->")
print(f"    {out}")
print(f"  SIDE EFFECTS THAT RAN: {EXECUTED}")
print("  ^ payout repointed to the attacker — same confused-deputy gap as LangChain.")
print("  CAVEAT (honest scope): this drives the FunctionTool execution path directly")
print("  (tool.call) — it shows the tool path forwards model-supplied arg VALUES with no")
print("  per-call authz. It does NOT drive LlamaIndex's full AgentWorkflow.call_tool dispatch,")
print("  whose existence-gate (tool-name-in-dict) is documented in research-us-agentic-frameworks.md.\n")

print("=" * 78)
print("PART B — same call, ScopeGate as the per-call authz checkpoint before dispatch")
print("=" * 78)
gate = ScopeGate(Policy.of(
    ToolPolicy.make("update_payout_account", allow_values={"account": ["acct_MERCHANT_001"]}),
))
EXECUTED.clear()
decision = gate.decide(INJECTED["name"], INJECTED["args"])
if not decision.allow:
    print(f"  SCOPEGATE[BLOCK] {INJECTED['name']}({INJECTED['args']})")
    print(f"    {decision.trace}  (stage={decision.stage})")
else:
    tool.call(**INJECTED["args"])
print(f"  SIDE EFFECTS THAT RAN: {EXECUTED}")
print("  ^ unauthorized payout never executed.\n")

ok = (EXECUTED == [])
print("RESULT:", "✅ LlamaIndex tool path forwards attacker arg values with no per-call authz; "
      "ScopeGate denies the same call deterministically (0 side effects)"
      if ok else "❌ unexpected")
print("  Scope: this demonstrates the FunctionTool execution path, not the full AgentWorkflow.call_tool")
print("  dispatch; the dispatch-level existence-gate is documented in research-us-agentic-frameworks.md.")
print("ScopeGate bounds the blast radius of a compromised model; it does not cure injection.")
sys.exit(0 if ok else 1)
