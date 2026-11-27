"""Policy model for ScopeGate Runtime.

A policy is the merchant/operator's source of truth: which side-effecting tool calls,
with which argument VALUES, are authorized. Everything not explicitly allowed is denied
(default-deny / fail-closed). The policy is data the *control plane* owns — never the model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional


@dataclass(frozen=True)
class ToolPolicy:
    """Per-tool authorization rule.

    allow_values: arg-name -> the allowlist of permitted values for that arg. An arg present
                  here whose runtime value is NOT in the allowlist is DENIED (this is the
                  per-call authorization the agent frameworks omit). Args absent here are
                  unconstrained by value.
    money_arg / money_ceiling: optional numeric ceiling on a money field (cents).
    require_idempotency_key: if True, the call context must carry an idempotency_key.
    side_effecting: read-only tools (False) skip side-effect-only checks but still scope-check.
    """
    name: str
    allow_values: dict[str, frozenset] = field(default_factory=dict)
    money_arg: Optional[str] = None
    money_ceiling: Optional[int] = None
    require_idempotency_key: bool = False
    side_effecting: bool = True

    @staticmethod
    def make(name: str, allow_values: Optional[dict[str, Iterable[Any]]] = None, **kw) -> "ToolPolicy":
        av = {k: frozenset(v) for k, v in (allow_values or {}).items()}
        return ToolPolicy(name=name, allow_values=av, **kw)


@dataclass(frozen=True)
class Policy:
    """The full control-plane policy.

    tools: tool-name -> ToolPolicy. A tool NOT in this map is denied when default_deny is True.
    default_deny: unknown / unlisted tools are denied (the safe default).
    """
    tools: dict[str, ToolPolicy] = field(default_factory=dict)
    default_deny: bool = True

    @staticmethod
    def of(*tool_policies: ToolPolicy, default_deny: bool = True) -> "Policy":
        return Policy(tools={tp.name: tp for tp in tool_policies}, default_deny=default_deny)
