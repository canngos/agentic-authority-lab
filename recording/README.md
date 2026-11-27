# Experiment recording

`experiment_recording/` contains shared telemetry, runtime recording hooks, archive
inspection and the scripted full-stack probe. The telemetry module is independent
of the API and gateway. Only the development smoke launcher imports API fixture and
administration helpers to create an isolated test schema.

Install from the repository root with `.venv/Scripts/python.exe -m pip install -e .`.
With a private `TEST_DATABASE_URL`, run:

```powershell
.venv/Scripts/python.exe -m experiment_recording smoke --condition C3 --output .runtime/experiments/my-run
.venv/Scripts/python.exe -m experiment_recording inspect .runtime/experiments/my-run
```

See [tracing setup and evidence semantics](../documents/system-design/tracing/README.md). Existing archives
under `business-api/.runtime/experiments/` remain where they were created; the layout
change does not rewrite their source hashes, manifests or evidence.
