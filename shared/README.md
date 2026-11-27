# Shared contracts and helpers

`authority_common/` contains the schemas and helpers shared across process boundaries:

- `models.py` and `tools.py`: strict request schemas and the fixed eight-tool catalog.
- `client.py`: authenticated business HTTP transport and bounded technical retries.
- `serialization.py`: deterministic JSON, hashes and UTC timestamps.
- `preconditions.py`: generic optimistic projected-state digest.
- `effects.py`: positive-addition arithmetic, shared with business effect evidence.

This package contains no database access, account checks or task policy predicates.
The HTTP client uses recording hooks; the contracts and arithmetic remain pure.
Independent scoring must still use separately specified intended authority rather
than adopt gateway predicates or shared effect arithmetic as its scoring oracle.

The root `pyproject.toml` installs this package with the API, gateway and recorder.
One environment and pinned `requirements.txt` are sufficient for this MSc workspace;
separate dependency environments or distributions are not required for separate processes.
