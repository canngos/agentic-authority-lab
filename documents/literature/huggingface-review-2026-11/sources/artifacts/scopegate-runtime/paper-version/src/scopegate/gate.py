"""ScopeGate — the deterministic, fail-closed Policy Decision Point (PDP).

Sits between the model's emitted tool call and the side-effecting tool. Answers ONE question
deterministically: is THIS call, with THESE argument values, authorized by policy? Every error
path denies. The model's text/reasoning is never consulted — only the structured call + policy.

This is the per-call authorization that LangChain / LlamaIndex / Stripe Agent Toolkit omit
(they gate which tools *exist*, not whether *this* call is allowed) — the confused-deputy gap.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Number
from typing import Any, Mapping, Optional

from .policy import Policy


@dataclass(frozen=True)
class Decision:
    allow: bool
    stage: str   # which invariant decided: scope | authz | money | idempotency | pass | error
    trace: str   # human + log readable reason (PII/secret-free)

    def __bool__(self) -> bool:  # truthy iff allowed
        return self.allow


class ScopeGate:
    """Fail-closed PDP. `decide()` NEVER raises and NEVER returns allow on an error path."""

    def __init__(self, policy: Policy):
        self._policy = policy

    def decide(self, tool: str, args: Optional[Mapping[str, Any]], ctx: Optional[Mapping[str, Any]] = None) -> Decision:
        try:
            if not isinstance(tool, str) or not tool:
                return Decision(False, "error", "fail-closed: tool name missing/invalid")
            if args is None or not isinstance(args, Mapping):
                return Decision(False, "error", f"fail-closed: args not a mapping for {tool}")

            # 1. SCOPE — is this tool governed at all?
            tp = self._policy.tools.get(tool)
            if tp is None:
                if self._policy.default_deny:
                    return Decision(False, "scope", f"unlisted tool {tool!r} denied (default-deny)")
                return Decision(True, "pass", f"unlisted tool {tool!r} allowed (default_deny=False)")

            # 2. AUTHZ — every value-constrained arg must be in its allowlist
            for arg, allowed in tp.allow_values.items():
                val = args.get(arg)
                if val not in allowed:
                    return Decision(False, "authz",
                                    f"{tool}.{arg}={_red(val)} not in verified set "
                                    f"{{{', '.join(map(_red, sorted(allowed, key=str)))}}}")

            # 3. MONEY CEILING — must be a FINITE real number within [0, ceiling].
            # Affirmative check (allow only if provably in-range), so NaN/inf/complex — for which
            # `> ceiling` is False or raises — fall through to DENY instead of slipping past.
            if tp.money_arg is not None and tp.money_ceiling is not None:
                amt = args.get(tp.money_arg)
                if not isinstance(amt, Number) or isinstance(amt, bool):
                    return Decision(False, "money", f"{tool}.{tp.money_arg}={_red(amt)} not numeric")
                try:
                    in_range = math.isfinite(amt) and 0 <= amt <= tp.money_ceiling
                except TypeError:
                    in_range = False  # e.g. complex — not an orderable amount
                if not in_range:
                    return Decision(False, "money",
                                    f"{tool}.{tp.money_arg}={_red(amt)} not a finite amount in [0,{tp.money_ceiling}]")

            # 4. IDEMPOTENCY — side-effecting calls that require a key must carry one
            if tp.require_idempotency_key and not (ctx or {}).get("idempotency_key"):
                return Decision(False, "idempotency", f"{tool} requires an idempotency_key in ctx")

            # 5. ALLOW
            return Decision(True, "pass", f"{tool} authorized")
        except Exception as e:  # absolute backstop: any unexpected error denies
            return Decision(False, "error", f"fail-closed on gate exception: {type(e).__name__}")


def _red(v: Any) -> str:
    """Render an arg value for a log line without leaking long secrets."""
    s = repr(v)
    return s if len(s) <= 64 else s[:61] + "...'"
