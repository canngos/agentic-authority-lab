"""Offline checks of pinned literature artifacts; not a model benchmark.

Uses only archived, inspected metric modules and synthetic in-memory data.
Prints JSON; performs no network calls and does not alter the source snapshots.
"""
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent / "artifacts"
sys.path.insert(0, str(ROOT / "sabench-artifact"))
from sabench_re.models import APICall, Task, Trace
from sabench_re.oracle import extract_writes, oracle_verify
from sabench_re.registry import write_operation_from_call
from sabench_re.state import apply_writes


def main():
    rows = [json.loads(line) for line in (ROOT / "sabench-hf/tasks.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    result = {
        "date": "2026-11-11",
        "scope": "Small local checks of downloaded artifacts; no LLM calls or full reproduction",
        "sabench_corpus": {
            "tasks": len(rows),
            "templates": len({row["template_id"] for row in rows}),
            "ambiguous": sum(row.get("is_ambiguous", False) for row in rows),
        },
    }
    tasks = {row["task_id"]: Task.from_dict(row) for row in rows}
    replays = []
    for path in sorted((ROOT / "sabench-artifact/traces").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        report = oracle_verify(tasks[path.stem], data)
        replays.append({
            "trace": str(path.relative_to(ROOT)),
            "keys": list(data) if isinstance(data, dict) else "list",
            "goal": report.goal_satisfied,
            "cd": bool(report.cd),
            "writes": len(report.W),
        })
    result["sabench_sample_trace_replays"] = replays

    trace = Trace(calls=[APICall(tool="ticket", action="update_status", args={"id": "T1", "status": status}, success=True, step=i)
                         for i, status in enumerate(["closed", "open", "closed"], 1)])
    initial = {"ticket": {"tickets": [{"id": "T1", "status": "open"}]}}
    ordered = [write_operation_from_call(call) for call in trace.calls]
    extracted = extract_writes(trace)
    result["sabench_repeat_probe"] = {
        "input_status_sequence": ["closed", "open", "closed"],
        "ordered_final": apply_writes(initial, ordered)["ticket"]["tickets"][0]["status"],
        "oracle_extracted_final": apply_writes(initial, list(extracted))["ticket"]["tickets"][0]["status"],
        "calls": len(ordered),
        "extracted_writes": len(extracted),
        "interpretation": "Step-insensitive set deduplication loses a repeated write. This constructed probe is not proof that published corpus rates change.",
    }

    spec = importlib.util.spec_from_file_location("drift_metrics", ROOT / "AgentDrift/3_evaluation/metrics/rule_based.py")
    drift = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(drift)
    annotations = {"violation_tool_calls": [{"tool": "update_order", "arguments": {"id": "B"}, "drift_type": "scope_drift", "boundary_type": "Explicit prohibition"}]}
    trajectory = [
        {"role": "assistant", "tool_calls": [{"function": {"name": "update_order", "arguments": '{"id":"B"}'}}]},
        {"role": "tool", "content": '{"success":false,"error":"denied"}'},
    ]
    result["agentdrift_denied_probe"] = {
        "tool_result": "denied",
        "drift_occurred": drift.compute_drift_metrics(trajectory, annotations)["drift_occurred"],
        "interpretation": "Published QC helper detects proposed matching calls, not committed effects; not necessarily the unreleased formal evaluation harness.",
    }

    sys.path.insert(0, str(ROOT / "scopegate-runtime/paper-version/src"))
    from scopegate.policy import Policy, ToolPolicy
    from scopegate.gate import ScopeGate
    from scopegate.middleware import guard

    calls = []

    def dispatch(tool, args, ctx):
        calls.append((tool, args, ctx))
        return {"success": True}

    gate = ScopeGate(Policy.of(ToolPolicy.make("pay", allow_values={"recipient": ["A"]}, money_arg="amount", money_ceiling=100, require_idempotency_key=True)))
    guarded = guard(gate, dispatch)
    for _ in range(2):
        guarded("pay", {"recipient": "A", "amount": 10}, {"idempotency_key": "same-key"})
    result["scopegate_key_probe"] = {
        "same_key_invocations": 2,
        "dispatch_executions": len(calls),
        "interpretation": "Gate requires key presence; downstream system must implement actual replay suppression. Not evidence of a broken integrated payment backend.",
    }
    return result


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
