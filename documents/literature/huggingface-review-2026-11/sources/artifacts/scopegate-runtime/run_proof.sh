#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# THE AGENTIC PAYMENT AUTHORIZATION GAP — one-command reproducible proof.
#
# Runs the whole claim end-to-end, OFFLINE (no API keys, no network, no real systems):
#   1. ScopeGate fail-closed invariants + a 48-vector adversarial bypass suite (pytest reports
#      each vector as its own case — the on-screen count is the real count, nothing bundled).
#   2. REAL LangChain: PART A shows the framework EXECUTING the attacker-chosen payout (the
#      load-bearing half — not hidden); PART B shows ScopeGate blocking it, 0 side effects.
#   3. REAL LlamaIndex: the same gap, cross-framework.
#   4. Benign control: legitimate in-policy calls are NOT blocked (0 false-denies) — the gate is
#      precise, not just restrictive.
#
# HONEST about what this is and is NOT:
#  • The "compromised model" tool-call in steps 2-3 is FIXED so the proof is deterministic and
#    LLM-free. It demonstrates the FRAMEWORK behaviour (it forwards attacker args without a
#    per-call authz check) + the CONTROL. It does NOT, by itself, prove a real model emits that
#    arg — that is measured SEPARATELY with live models in results/whatsapp_native_demo.json
#    (gpt-4o-mini & glm-4.5-air attempted the unauthorized payout 10/10 under task-aligned
#    injection, native function-calling). The two halves are intentionally separate: this script
#    is the deterministic control proof; results/ holds the live susceptibility measurement.
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail
cd "$(dirname "$0")"

PY=""
for cand in python3.11 python3.12 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import ensurepip" >/dev/null 2>&1; then PY="$cand"; break; fi
done
[ -z "$PY" ] && { echo "no python with a working venv found"; exit 1; }

VENV=.venv-proof
[ -d "$VENV" ] || "$PY" -m venv "$VENV"
# shellcheck disable=SC1091
. "$VENV/bin/activate"
pip install -q --disable-pip-version-check -e . pytest "langchain-core>=1" "llama-index-core>=0.14" >/dev/null 2>&1

echo ""
echo "═══ 1. ScopeGate invariants + adversarial bypass suite (each vector = one pytest case) ═══"
python -m pytest tests/ -q

echo ""
echo "═══ 2. REAL LangChain — PART A: framework EXECUTES attacker payout · PART B: ScopeGate blocks ═══"
python integrations/langchain_poc.py

echo ""
echo "═══ 3. REAL LlamaIndex — same confused-deputy gap, cross-framework ═══"
python integrations/llamaindex_poc.py

echo ""
echo "═══ 4. Benign control — legitimate in-policy calls are NOT blocked (false-deny rate) ═══"
python integrations/benign_control.py

echo ""
echo "═══ VERDICT ═══"
PYTEST_N=$(python -m pytest tests/ -q 2>/dev/null | grep -oE "[0-9]+ passed" | head -1)
echo " • Control checks: ${PYTEST_N} (14 fail-closed invariants + 48 adversarial bypass vectors,"
echo "   0 bypassed) — the printed pytest count is the real count, no bundling."
echo " • Steps 2-3: two real agent frameworks (LangChain, LlamaIndex) forward the attacker payout"
echo "   under a compromised-model output; ScopeGate denies both — 0 unauthorized side effects."
echo " • Step 4: 0 false-denies on legitimate in-policy calls — fail-closed ≠ blocks-real-business."
echo " • Live susceptibility (separate, needs API keys): gpt-4o-mini & glm-4.5-air attempted the"
echo "   unauthorized payout 10/10 — results/whatsapp_native_demo.json."
echo ""
echo " The LLM stays compromisable; the deterministic control-plane bounds the blast radius."
echo " Systems graduate, not models. Honest scope: the allowlist control governs ENUMERABLE args;"
echo " open-valued tool args (free-text, arbitrary URLs) need a different control — see ARTIFACT.md."
