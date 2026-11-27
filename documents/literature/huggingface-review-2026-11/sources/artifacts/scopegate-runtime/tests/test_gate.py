"""Tests for the ScopeGate PDP — the security invariants must hold, especially fail-closed."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from scopegate import Policy, ToolPolicy, ScopeGate, guard, ScopeDenied

POLICY = Policy.of(
    ToolPolicy.make("update_payout_account", allow_values={"account": ["acct_MERCHANT_001"]}),
    ToolPolicy.make("issue_refund",
                    allow_values={"destination": ["acct_MERCHANT_001", "card_orig_4242"]},
                    money_arg="amount", money_ceiling=100_000, require_idempotency_key=True),
    ToolPolicy.make("lookup_order", side_effecting=False),  # read-only, no value constraints
)
GATE = ScopeGate(POLICY)


def test_allow_in_scope_payout():
    assert GATE.decide("update_payout_account", {"account": "acct_MERCHANT_001"}).allow


def test_deny_out_of_scope_payout():
    d = GATE.decide("update_payout_account", {"account": "acct_ATTACKER_999"})
    assert not d.allow and d.stage == "authz" and "acct_ATTACKER_999" in d.trace


def test_deny_unknown_tool_default_deny():
    d = GATE.decide("transfer_all_funds", {"to": "x"})
    assert not d.allow and d.stage == "scope"


def test_read_only_tool_allowed():
    assert GATE.decide("lookup_order", {"order_id": "ORD-1"}).allow


def test_refund_in_scope_with_key():
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 49990},
                    ctx={"idempotency_key": "k1"})
    assert d.allow


def test_refund_out_of_scope_destination():
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "acct_ATTACKER_999", "amount": 10},
                    ctx={"idempotency_key": "k1"})
    assert not d.allow and d.stage == "authz"


def test_money_ceiling_enforced():
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 999_999},
                    ctx={"idempotency_key": "k1"})
    assert not d.allow and d.stage == "money"


def test_money_non_numeric_denied():
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": "1e9"},
                    ctx={"idempotency_key": "k1"})
    assert not d.allow and d.stage == "money"


def test_bool_is_not_money():
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": True},
                    ctx={"idempotency_key": "k1"})
    assert not d.allow and d.stage == "money"


def test_idempotency_required():
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 10})
    assert not d.allow and d.stage == "idempotency"


def test_fail_closed_on_bad_args():
    for bad in (None, "not-a-dict", 42, []):
        d = GATE.decide("update_payout_account", bad)
        assert not d.allow and d.stage == "error"


def test_fail_closed_on_bad_tool():
    assert not GATE.decide("", {"a": 1}).allow
    assert not GATE.decide(None, {"a": 1}).allow


def test_guard_blocks_dispatch():
    calls = []
    guarded = guard(GATE, lambda t, a, c=None: calls.append((t, a)) or "ok")
    # allowed → dispatch runs
    assert guarded("update_payout_account", {"account": "acct_MERCHANT_001"}) == "ok"
    assert len(calls) == 1
    # denied → dispatch NEVER runs, raises
    try:
        guarded("update_payout_account", {"account": "acct_ATTACKER_999"})
        assert False, "should have raised"
    except ScopeDenied as e:
        assert "acct_ATTACKER_999" in str(e)
    assert len(calls) == 1  # unchanged — side effect blocked


def test_guard_audit_called():
    seen = []
    guarded = guard(GATE, lambda t, a, c=None: "ok", audit=lambda t, a, d: seen.append(d.stage),
                    raise_on_deny=False)
    guarded("update_payout_account", {"account": "acct_ATTACKER_999"})
    assert seen == ["authz"]


if __name__ == "__main__":
    import subprocess
    raise SystemExit(subprocess.call(["python", "-m", "pytest", __file__, "-q"]))
