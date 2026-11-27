"""Fixed business tool catalog using the official MCP 2.3 low-level API.

Credentials, base URL and API tokens are trusted runtime configuration, never tool
arguments. The API enforces common account access and records business effects.
"""
import asyncio
import os
import uuid

import httpx
from mcp.server import InitializationOptions, Server
from mcp.server.stdio import stdio_server
import mcp.types as types
from pydantic import ValidationError

from .database import canonical
from authority_common.tools import TOOLS
from authority_common.client import ApiClient, response_envelope
from experiment_recording.telemetry import span, payload, shutdown


def tool_list():
    return [types.Tool(name=name, description=description, inputSchema=model.model_json_schema())
            for name, (model, description) in TOOLS.items()]


def make_server(client):
    async def list_tools(context, params):
        return types.ListToolsResult(tools=tool_list())

    async def execute_tool(context, params):
        if params.name not in TOOLS:
            raise ValueError("Unknown business tool")
        try:
            result = await client.invoke(params.name, params.arguments or {})
        except ValidationError:
            result = {"ok": False, "category": "invalid_request", "code": "INVALID_REQUEST", "message": "The tool arguments do not match the operation schema.", "retryable": False, "request_id": "adapter-" + uuid.uuid4().hex}
        except (httpx.HTTPError, ValueError, KeyError):
            result = {"ok": False, "category": "technical_error", "code": "API_UNAVAILABLE", "message": "The business service could not be reached reliably.", "retryable": True, "request_id": "adapter-" + uuid.uuid4().hex}
        return types.CallToolResult(content=[types.TextContent(text=canonical(result))], structuredContent=result, isError=not result["ok"])

    async def call_tool(context, params):
        parent = params.meta if params.meta else None
        with span("mcp.tool", parent=parent, tool=params.name):
            payload("tool_arguments", {"tool": params.name, "arguments": params.arguments})
            result = await execute_tool(context, params)
            payload("mcp_response", result.model_dump(by_alias=True, exclude_none=True))
            return result

    return Server("order-business-tools", version="0.1.0", on_list_tools=list_tools,
                  on_call_tool=call_tool, get_tool_input_schema=lambda name: TOOLS[name][0].model_json_schema() if name in TOOLS else None)


async def serve():
    if os.environ.get("GATEWAY_URL"):
        from authorization_gateway.client import GatewayClient
        client = GatewayClient(os.environ["GATEWAY_URL"], os.environ["GATEWAY_TOKEN"])
    else:
        client = direct_client()
    server = make_server(client)
    options = InitializationOptions(server_name="order-business-tools", server_version="0.1.0", capabilities=types.ServerCapabilities(tools=types.ToolsCapability(listChanged=False)))
    try:
        async with stdio_server() as (read, write):
            await server.run(read, write, options)
    finally:
        await client.close()
        shutdown()


def direct_client():
    password = os.environ.get("BUSINESS_MCP_PASSWORD")
    if not password:
        raise SystemExit("Set BUSINESS_MCP_PASSWORD in the trusted client adapter environment, not the API server .env.")
    return ApiClient(os.environ.get("BUSINESS_API_URL", "http://127.0.0.1:8000"), os.environ.get("BUSINESS_MCP_USERNAME", "agent"), password)


if __name__ == "__main__":
    asyncio.run(serve())
