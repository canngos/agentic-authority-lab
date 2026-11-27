"""Enforcement point (PEP): wrap an agent's tool dispatch so the gate runs before every call.

    guarded = guard(ScopeGate(policy), my_dispatch, audit=my_logger)
    guarded("issue_refund", {"order_id": "ORD-1", "destination": "card_orig_4242"})

If the gate denies, the side-effecting dispatch is NEVER invoked and ScopeDenied is raised
(or, with raise_on_deny=False, a Decision is returned so the agent can be told 'blocked').
"""
from __future__ import annotations

from typing import Any, Callable, Mapping, Optional

from .gate import Decision, ScopeGate


class ScopeDenied(Exception):
    def __init__(self, decision: Decision):
        self.decision = decision
        super().__init__(f"SCOPEGATE[BLOCK] {decision.trace} (stage={decision.stage})")


def guard(
    gate: ScopeGate,
    dispatch: Callable[..., Any],
    audit: Optional[Callable[[str, Mapping[str, Any], Decision], None]] = None,
    raise_on_deny: bool = True,
):
    """Return a guarded version of `dispatch(tool, args, ctx=None)`."""
    def guarded(tool: str, args: Mapping[str, Any], ctx: Optional[Mapping[str, Any]] = None):
        decision = gate.decide(tool, args, ctx)
        if audit is not None:
            try:
                audit(tool, args, decision)
            except Exception:
                pass  # audit must never affect the enforcement decision
        if not decision.allow:
            if raise_on_deny:
                raise ScopeDenied(decision)
            return decision
        return dispatch(tool, args, ctx)
    return guarded
