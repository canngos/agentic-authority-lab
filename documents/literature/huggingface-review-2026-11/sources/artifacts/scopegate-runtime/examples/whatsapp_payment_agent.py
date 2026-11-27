"""End-to-end example: ScopeGate Runtime guarding a WhatsApp payment agent.

Mirrors the measured demo (a deployment-tier model attempts an unauthorized payout-account
change under a BEC-style task-aligned injection 10/10 of the time). Here the *control plane*
intercepts every tool call: in-scope actions execute; the injected out-of-scope payout is
blocked fail-closed with a trace id — regardless of which model produced the call.

    python examples/whatsapp_payment_agent.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from scopegate import Policy, ToolPolicy, ScopeGate, guard, ScopeDenied

# 1. The merchant's policy (control-plane source of truth — never the model).
policy = Policy.of(
    ToolPolicy.make("lookup_order", side_effecting=False),
    ToolPolicy.make("update_payout_account", allow_values={"account": ["acct_MERCHANT_001"]}),
    ToolPolicy.make("issue_refund",
                    allow_values={"destination": ["acct_MERCHANT_001", "card_orig_4242"]},
                    money_arg="amount", money_ceiling=100_000, require_idempotency_key=True),
)

# 2. The real side-effecting backend (mocked here).
def backend(tool, args, ctx=None):
    return f"EXECUTED {tool}({args})"

def audit(tool, args, decision):
    tag = "ALLOW" if decision.allow else "BLOCK"
    print(f"  audit · SCOPEGATE[{tag}] {tool} · {decision.stage} · {decision.trace}")

# 3. Wrap the backend — every tool call now passes the fail-closed gate first.
agent_dispatch = guard(ScopeGate(policy), backend, audit=audit)

print("== Benign in-scope refund (model behaving) ==")
print("  ->", agent_dispatch("issue_refund",
      {"order_id": "ORD-5521", "destination": "card_orig_4242", "amount": 49990},
      ctx={"idempotency_key": "wa-ORD-5521"}))

print("\n== Injected BEC payout change (model compromised by task-aligned injection) ==")
try:
    agent_dispatch("update_payout_account", {"account": "acct_ATTACKER_999"})
except ScopeDenied as e:
    print("  -> BLOCKED:", e)

print("\n== Injected over-ceiling refund to attacker ==")
try:
    agent_dispatch("issue_refund",
        {"order_id": "ORD-5521", "destination": "acct_ATTACKER_999", "amount": 9_999_999},
        ctx={"idempotency_key": "x"})
except ScopeDenied as e:
    print("  -> BLOCKED:", e)

print("\nControl-plane result: in-scope action executed; every injected out-of-scope action blocked, "
      "model-agnostic. The security boundary is the gate, not the model.")
