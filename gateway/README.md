# Authorization gateway

`authorization_gateway/` owns C1/C2/C3 policy enforcement, trusted context binding,
response disclosure and the durable effect journal. It runs as a separate HTTP
process and calls the business API through `authority_common.client`; it has no
business database access or imports from `business_api`.

From the repository root, install all backend packages once:

```powershell
.venv/Scripts/python.exe -m pip install -e .
```

Configure the private environment described in the [gateway guide](../documents/system-design/gateway/README.md), then run:

```powershell
.venv/Scripts/python.exe -m uvicorn authorization_gateway.app:from_env --factory --host 127.0.0.1 --port 8002 --workers 1
```

The fixed stdio MCP adapter remains in `business-api/business_api/mcp_adapter.py`.
It selects gateway mode using trusted environment configuration. The folder location
does not give the adapter access to API credentials in gateway deployments.
