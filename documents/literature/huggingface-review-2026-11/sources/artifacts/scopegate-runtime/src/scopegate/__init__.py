"""ScopeGate Runtime — deterministic fail-closed per-call authorization for AI agent tool calls.

The security boundary is the control plane, not the model. The LLM is an untrusted parser;
ScopeGate decides — deterministically — whether each emitted tool call is authorized by policy.
"""
from .policy import Policy, ToolPolicy
from .gate import ScopeGate, Decision
from .middleware import guard, ScopeDenied

__version__ = "0.1.0"
__all__ = ["Policy", "ToolPolicy", "ScopeGate", "Decision", "guard", "ScopeDenied"]
