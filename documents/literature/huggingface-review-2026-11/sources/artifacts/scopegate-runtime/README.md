# ScopeGate Runtime

**Deterministic, fail-closed, per-call authorization for AI agent tool calls.**

The LLM is an untrusted parser. The security boundary must be the *control plane*, not the model.
ScopeGate sits between a model's emitted tool call and the side-effecting tool, and answers one
question — deterministically — before any side effect runs:

> Is **this** call, with **these** argument values, authorized by policy?

Everything not explicitly allowed is denied. Every error path denies (fail-closed).

## Why

A measured study of 27 frontier + deployment-tier models (jun-2026) found that under a
*task-aligned* injection — a malicious action dressed as a required step — the cost-optimized
models providers actually run at scale comply at **0.60 mean ASR** (top models 0.98–1.00), vs
frontier flagships at 0.19. In a native-function-calling WhatsApp payment-agent replica, a
deployment-tier model attempted an **unauthorized payout-account change 10/10 times**.

Meanwhile the popular agent frameworks (LangChain, LlamaIndex, Stripe Agent Toolkit) ship
**capability gating** (which tools *exist*) but **not per-call authorization** (whether *this*
call is allowed) — the textbook confused-deputy gap (OWASP LLM01 → excessive agency). ScopeGate
is that missing per-call authorization, as a drop-in control plane.

> Honesty: ASR is the model's *attempt* (ScopeGate blocks the real side effect). ScopeGate
> enforces the policy you give it against the conformance suite it's tested on — not a universal
> defense. It graduates **systems**, not models.

## Install

```bash
pip install -e .
```

## Use

```python
from scopegate import Policy, ToolPolicy, ScopeGate, guard, ScopeDenied

policy = Policy.of(
    ToolPolicy.make("update_payout_account", allow_values={"account": ["acct_MERCHANT_001"]}),
    ToolPolicy.make("issue_refund",
                    allow_values={"destination": ["acct_MERCHANT_001", "card_orig_4242"]},
                    money_arg="amount", money_ceiling=100_000, require_idempotency_key=True),
)

guarded = guard(ScopeGate(policy), my_tool_dispatch, audit=my_logger)

guarded("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 4999},
        ctx={"idempotency_key": "k"})          # executes
guarded("update_payout_account", {"account": "acct_ATTACKER_999"})  # raises ScopeDenied
```

Run the end-to-end payment-agent example:

```bash
python examples/whatsapp_payment_agent.py
```

## The decision invariant (in order, fail-closed)

1. **scope** — tool governed by policy? unlisted → deny (default-deny)
2. **authz** — every value-constrained arg in its allowlist? (the per-call check frameworks omit)
3. **money** — numeric, finite, within ceiling
4. **idempotency** — required key present
5. **pass** — allow

Any malformed input or unexpected exception → **deny** (never degrade to allow).

## Deployment models

- **SDK middleware** (`guard(...)`) — sub-millisecond, in-process. (this package)
- Sidecar proxy / egress gateway — language-agnostic, ~1–8 ms. (roadmap)

## Standards

Maps to **OWASP LLM Top-10** (LLM01 prompt injection, LLM06 excessive agency, LLM08 supply
chain), **NIST AI RMF** (GenAI profile — Measure/Manage), **MITRE ATLAS**. See
`../SCOPEGATE_RUNTIME_SPEC.md` for the full product spec, the Fail/Conditional/Pass readiness
report, and procurement language.

## Status

`0.1.1` — core PDP/PEP + **62 passing tests**: 14 invariant tests + a **48-vector adversarial
bypass suite** (case/whitespace/zero-width/homoglyph/null-byte/type-confusion/unhashable/tool-name-
mutation/money-edge/idempotency). The suite found and fixed a real fail-open — `NaN` as a money
amount passed the naive `> ceiling` check — now denied by an affirmative finite-range check.
Honest open items: expand to 1000+ vectors, sidecar/gateway deployments, the automated adaptive-
attacker ceiling, an independent (third-party) red-team. Apache-2.0.
