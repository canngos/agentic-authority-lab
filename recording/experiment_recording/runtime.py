"""Boundary used by the scripted client; future model runtime should use it too."""
import uuid
from mcp.types import RequestParamsMeta
from .telemetry import carrier, payload, record, span


async def call_tool(session, tool, arguments):
    attempt_id = "attempt-" + uuid.uuid4().hex
    with span("runtime.tool", tool=tool, attempt_id=attempt_id):
        payload("runtime_arguments", {"attempt_id": attempt_id, "tool": tool, "arguments": arguments})
        result = await session.call_tool(tool, arguments, meta=RequestParamsMeta(**carrier()))
        payload("runtime_receipt", result.model_dump(by_alias=True, exclude_none=True))
        return result


def model_request(messages, model, settings, turn_id):
    """Call only at final provider submission, after filtering/truncation. No provider is implemented here."""
    record("model_request", messages=messages, model=model, settings=settings, turn_id=turn_id)


def model_response(response, usage, turn_id):
    record("model_response", response=response, usage=usage, turn_id=turn_id)
