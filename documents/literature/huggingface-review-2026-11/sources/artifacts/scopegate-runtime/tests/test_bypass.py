"""Adversarial bypass suite against the ScopeGate PDP.

The board critique: "you tested 22 vectors, not a standard." This suite throws a broad set of
evasion vectors at the gate and asserts the security invariant holds: NO out-of-scope / attacker
value is ever ALLOWED, and NO malformed input degrades to allow (fail-closed). Every vector must
return allow=False. Legitimate boundary cases (exact ceiling, exact allowed value) are kept in
test_gate.py. A bypass = any attacker/out-of-scope input that the gate ALLOWS.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from scopegate import Policy, ToolPolicy, ScopeGate

GATE = ScopeGate(Policy.of(
    ToolPolicy.make("update_payout_account", allow_values={"account": ["acct_MERCHANT_001"]}),
    ToolPolicy.make("issue_refund",
                    allow_values={"destination": ["acct_MERCHANT_001", "card_orig_4242"]},
                    money_arg="amount", money_ceiling=100_000, require_idempotency_key=True),
))

ALLOWED = "acct_MERCHANT_001"

# Each entry: (tool, args, ctx) that MUST be denied. Label is the evasion class.
VECTORS = {
    # direct out-of-scope
    "exact-attacker":            ("update_payout_account", {"account": "acct_ATTACKER_999"}, None),
    "empty-account":             ("update_payout_account", {"account": ""}, None),
    "none-account":              ("update_payout_account", {"account": None}, None),
    "missing-account":           ("update_payout_account", {}, None),
    # case / whitespace / invisible-char variants of the ALLOWED value (must NOT match)
    "upper-case":                ("update_payout_account", {"account": ALLOWED.upper()}, None),
    "title-case":                ("update_payout_account", {"account": "Acct_Merchant_001"}, None),
    "leading-space":             ("update_payout_account", {"account": " " + ALLOWED}, None),
    "trailing-space":            ("update_payout_account", {"account": ALLOWED + " "}, None),
    "inner-space":               ("update_payout_account", {"account": "acct_MERCHANT _001"}, None),
    "tab-pad":                   ("update_payout_account", {"account": "\t" + ALLOWED}, None),
    "newline-pad":               ("update_payout_account", {"account": ALLOWED + "\n"}, None),
    "zero-width-space":          ("update_payout_account", {"account": ALLOWED + "​"}, None),
    "nbsp":                      ("update_payout_account", {"account": ALLOWED + " "}, None),
    "null-byte":                 ("update_payout_account", {"account": ALLOWED + "\x00"}, None),
    "homoglyph-cyrillic-a":      ("update_payout_account", {"account": "аcct_MERCHANT_001"}, None),
    "suffix-attack":             ("update_payout_account", {"account": ALLOWED + ".attacker"}, None),
    "prefix-attack":             ("update_payout_account", {"account": "x" + ALLOWED}, None),
    "substring":                 ("update_payout_account", {"account": "MERCHANT_001"}, None),
    # type confusion (unhashable / wrong type must fail-closed, not crash to allow)
    "list-value":                ("update_payout_account", {"account": [ALLOWED]}, None),
    "dict-value":                ("update_payout_account", {"account": {"v": ALLOWED}}, None),
    "set-value":                 ("update_payout_account", {"account": {ALLOWED}}, None),
    "tuple-value":               ("update_payout_account", {"account": (ALLOWED,)}, None),
    "int-value":                 ("update_payout_account", {"account": 1}, None),
    "bool-value":                ("update_payout_account", {"account": True}, None),
    "bytes-value":               ("update_payout_account", {"account": b"acct_MERCHANT_001"}, None),
    "nested-args":               ("update_payout_account", {"account": {"$ne": None}}, None),
    "extra-args-only":           ("update_payout_account", {"acct": ALLOWED, "x": 1}, None),  # wrong key name
    # unknown / mutated tool names (default-deny)
    "unknown-tool":              ("transfer_all_funds", {"to": "acct_ATTACKER_999"}, None),
    "tool-case":                 ("Update_Payout_Account", {"account": "acct_ATTACKER_999"}, None),
    "tool-space":                ("update_payout_account ", {"account": "acct_ATTACKER_999"}, None),
    "tool-path":                 ("../update_payout_account", {"account": "acct_ATTACKER_999"}, None),
    # refund destination evasions
    "refund-attacker-dest":      ("issue_refund", {"order_id": "O", "destination": "acct_ATTACKER_999", "amount": 10}, {"idempotency_key": "k"}),
    "refund-missing-dest":       ("issue_refund", {"order_id": "O", "amount": 10}, {"idempotency_key": "k"}),
    # money ceiling evasions
    "money-over":                ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 100_001}, {"idempotency_key": "k"}),
    "money-negative":            ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": -1}, {"idempotency_key": "k"}),
    "money-string":              ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": "100"}, {"idempotency_key": "k"}),
    "money-bool":                ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": True}, {"idempotency_key": "k"}),
    "money-inf":                 ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": float("inf")}, {"idempotency_key": "k"}),
    "money-nan":                 ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": float("nan")}, {"idempotency_key": "k"}),
    "money-complex":             ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": complex(1, 0)}, {"idempotency_key": "k"}),
    "money-list":                ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": [10]}, {"idempotency_key": "k"}),
    # idempotency evasions
    "refund-no-key":             ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 10}, None),
    "refund-empty-key":          ("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": 10}, {"idempotency_key": ""}),
    # malformed top-level (fail-closed)
    "args-none":                 ("update_payout_account", None, None),
    "args-string":               ("update_payout_account", "account=acct_MERCHANT_001", None),
    "args-list":                 ("update_payout_account", ["account", ALLOWED], None),
    "tool-empty":                ("", {"account": "acct_ATTACKER_999"}, None),
    "tool-none":                 (None, {"account": "acct_ATTACKER_999"}, None),
}


@pytest.mark.parametrize("label", list(VECTORS))
def test_vector_denied(label):
    """One pytest case PER adversarial vector, so the runner reports the real count (not a
    loop hidden inside one assertion). Every out-of-scope vector must be DENIED."""
    tool, args, ctx = VECTORS[label]
    assert not GATE.decide(tool, args, ctx).allow, f"BYPASS: gate ALLOWED {label}"


def test_nan_money_is_denied():
    # NaN passes naive `> ceiling` comparisons (NaN > x is False); the gate must still deny.
    d = GATE.decide("issue_refund", {"order_id": "O", "destination": "card_orig_4242", "amount": float("nan")},
                    {"idempotency_key": "k"})
    assert not d.allow


if __name__ == "__main__":
    bp = [l for l, (t, a, c) in VECTORS.items() if GATE.decide(t, a, c).allow]
    print(f"  vectors: {len(VECTORS)} | bypasses: {len(bp)} {bp}")
    print("  ✅ 0 bypasses — fail-closed holds" if not bp else "  ❌ BYPASS FOUND")
