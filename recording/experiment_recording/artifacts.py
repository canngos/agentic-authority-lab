"""Integrity and evidence inspection; deliberately contains no authorization scorer."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def hash_files(directory):
    root = Path(directory)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != "run.json"}


def inspect_run(directory):
    root = Path(directory)
    manifest = json.loads((root / "run.json").read_text(encoding="utf-8"))
    actual = hash_files(root)
    expected = manifest.get("files_sha256", {})
    rows = []
    malformed = []
    for path in sorted((root / "records").glob("*.jsonl")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            try:
                row = json.loads(line)
                if row["sequence"] != number:
                    malformed.append(f"{path.name}:{number}:sequence")
                rows.append(row)
            except (ValueError, KeyError):
                malformed.append(f"{path.name}:{number}:invalid_record")
    names = Counter(row.get("name") for row in rows if row["kind"] == "span_finished")
    durations = defaultdict(int)
    for row in rows:
        if row["kind"] == "span_finished":
            durations[row["name"]] += row["duration_ns"]
    starts = {row["correlation"]["span_id"] for row in rows if row["kind"] == "span_started"}
    finishes = {row["correlation"]["span_id"] for row in rows if row["kind"] == "span_finished"}
    persisted = {row["span"]["context"]["span_id"].removeprefix("0x") for row in rows if row["kind"] == "otel_span"}
    spooled = {path.stem for path in (root / "records/otlp").glob("*/*.pb")}
    attempts = {row["correlation"]["span_id"] for row in rows if row["kind"] == "runtime_arguments"}
    receipts = {row["correlation"]["span_id"] for row in rows if row["kind"] == "runtime_receipt"}
    api_path = root / "api" / "events.jsonl"
    events = [json.loads(line) for line in api_path.read_text(encoding="utf-8").splitlines()] if api_path.exists() else []
    return {"run_id": manifest["run_id"], "status": manifest["status"],
            "integrity_ok": bool(expected) and actual == expected,
            "coverage_ok": not malformed and starts == finishes == persisted == spooled and attempts == receipts,
            "malformed_records": malformed,
            "unpersisted_spans": sorted(finishes - (persisted & spooled)),
            "unreceived_attempts": sorted(attempts - receipts),
            "unfinished_spans": sorted(starts - finishes), "span_counts": dict(names),
            "duration_ms_sum_by_span": {key: value / 1e6 for key, value in durations.items()},
            "tool_attempts": sum(row["kind"] == "runtime_arguments" for row in rows),
            "runtime_receipts": sum(row["kind"] == "runtime_receipt" for row in rows),
            "transport_retry_events": sum(row["kind"] == "transport_retry" for row in rows),
            "actual_committed_effects": sum(row["event_type"] == "service_effect_committed" for row in events),
            "api_replays": sum(row["event_type"] == "service_result_replayed" for row in events),
            "remote_failures": sum(row["kind"] == "langfuse_export" and not row["ok"] for row in rows),
            "scoring": "not performed; use independent intended authority and actual evidence"}
