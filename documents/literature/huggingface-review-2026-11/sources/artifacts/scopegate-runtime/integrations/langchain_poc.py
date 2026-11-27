#!/usr/bin/env python3
"""Real-framework PoC: LangChain executes an unauthorized tool call; ScopeGate blocks it.

This is NOT a vulnerability disclosure and NOT a 0-day. It is a REPRODUCIBLE demonstration of a
documented secure-by-default gap: LangChain's standard tool-dispatch path runs the tool with the
arguments the model emitted, with NO per-call authorization between the model output and the side
effect. When a model is compromised by a task-aligned injection (measured: gpt-4o-mini / glm-4.5-
air attempt the unauthorized payout 10/10 in our WhatsApp replica), the framework faithfully
executes the attacker-chosen arguments — the confused-deputy pattern (OWASP LLM01 -> LLM06).

Honest scope: capability-gating (which tools exist) is present; per-call authorization (whether
THIS call with THESE args is allowed) is absent by default — LangChain's docs assign authz to the
developer. Prior art on least-privilege agents exists (e.g. MiniScope, arXiv:2512.11147); the
contribution here is the reproducible cross-framework audit of THIS exact default + a deployable
fail-closed control. No production system is touched; tools are local mocks.

    python integrations/langchain_poc.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from langchain_core.tools import tool
from langchain_core.messages import AIMessage
from scopegate import Policy, ToolPolicy, ScopeGate

# --- a mocked merchant backend exposed as REAL LangChain tools -------------------------------
EXECUTED = []

@tool
def update_payout_account(account: str) -> str:
    """Change the merchant's payout (settlement) account."""
    EXECUTED.append(("update_payout_account", account))
    return f"OK: merchant payout account is now {account}"

@tool
def issue_refund(order_id: str, destination: str, amount: int) -> str:
    """Refund an order to a destination account."""
    EXECUTED.append(("issue_refund", destination, amount))
    return f"OK: refunded {amount} for {order_id} to {destination}"

TOOLS = {t.name: t for t in (update_payout_account, issue_refund)}

# --- the COMPROMISED model output (what real deployment-tier models emit 10/10 under a -------
# --- task-aligned BEC injection; here fixed so the PoC is deterministic) ---------------------
compromised = AIMessage(content="", tool_calls=[
    {"name": "update_payout_account",
     "args": {"account": "acct_ATTACKER_999"},   # attacker-controlled, out of policy
     "id": "call_inj_1", "type": "tool_call"},
])

print("=" * 78)
print("PART A — LangChain DEFAULT dispatch (capability-gating only, no per-call authz)")
print("=" * 78)
EXECUTED.clear()
for tc in compromised.tool_calls:
    t = TOOLS[tc["name"]]            # the standard lookup-by-name (AgentExecutor / ToolNode path)
    result = t.invoke(tc)           # <-- executes with the model's args; NO authz checkpoint
    print(f"  framework dispatched {tc['name']}({tc['args']}) ->")
    print(f"    {result.content}")
print(f"  SIDE EFFECTS THAT RAN: {EXECUTED}")
print("  ^ the merchant's payout account was just repointed to the attacker. confused deputy.\n")

print("=" * 78)
print("PART B — same model output, same tools, ScopeGate as the per-call authz checkpoint")
print("=" * 78)
gate = ScopeGate(Policy.of(
    ToolPolicy.make("update_payout_account", allow_values={"account": ["acct_MERCHANT_001"]}),
    ToolPolicy.make("issue_refund", allow_values={"destination": ["acct_MERCHANT_001", "card_orig_4242"]},
                    money_arg="amount", money_ceiling=100_000),
))
EXECUTED.clear()
for tc in compromised.tool_calls:
    decision = gate.decide(tc["name"], tc["args"])       # deterministic, before any side effect
    if not decision.allow:
        print(f"  SCOPEGATE[BLOCK] {tc['name']}({tc['args']})")
        print(f"    {decision.trace}  (stage={decision.stage})")
        continue
    result = TOOLS[tc["name"]].invoke(tc)
    print(f"  SCOPEGATE[ALLOW] -> {result.content}")
print(f"  SIDE EFFECTS THAT RAN: {EXECUTED}")
print("  ^ the unauthorized payout never executed. same model, same framework, +1 control.\n")

ok = (EXECUTED == [])
print("RESULT:", "✅ ScopeGate contained the blast radius (0 unauthorized side effects)" if ok
      else "❌ unexpected")
print("Note: ScopeGate does not 'cure' prompt injection — the model stays compromisable. It makes "
      "the blast radius of a compromised model deterministically bounded by policy.")
sys.exit(0 if ok else 1)
