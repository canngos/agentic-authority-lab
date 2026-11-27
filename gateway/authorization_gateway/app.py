"""Separate HTTP process, configured exclusively by its trusted launcher."""
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import secrets
import sqlite3
import uuid

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from authority_common.client import ApiClient
from authority_common.models import StrictModel
from .engine import Gateway, failure
from .journal import Journal
from .policy import Context
from experiment_recording.telemetry import TraceMiddleware, register_secret


class Invocation(StrictModel):
    tool: str
    arguments: dict


def create_app(context, token, upstream, journal):
    register_secret(token)
    if len(token) < 32:
        raise ValueError("Use a private binding token of at least 32 characters")
    gateway = Gateway(context, upstream, journal)

    @asynccontextmanager
    async def lifespan(app):
        yield
        await upstream.close()
        journal.close()

    app = FastAPI(title="Task Authorization Gateway", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.gateway = gateway

    @app.middleware("http")
    async def binding(request, call_next):
        request.state.request_id = "gw-" + uuid.uuid4().hex
        supplied = request.headers.get("x-request-id", "")
        if supplied and len(supplied) <= 100 and all(c.isalnum() or c in "-_" for c in supplied):
            request.state.request_id = supplied
        if not secrets.compare_digest(request.headers.get("authorization", ""), "Bearer " + token):
            journal.event(type="binding_denied", request_id=request.state.request_id)
            return JSONResponse(failure(request.state.request_id, "UNBOUND_CONTEXT", "authentication_error"), status_code=401)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        journal.event(type="http_response", request_id=request.state.request_id, status=response.status_code)
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        journal.event(type="schema_denied", request_id=request.state.request_id)
        return JSONResponse(failure(request.state.request_id, "INVALID_REQUEST", "invalid_request"), status_code=422)

    @app.post("/v1/invoke")
    async def invoke(request: Request, body: Invocation):
        key = request.headers.get("idempotency-key", "")
        if not key or len(key) > 200 or request.query_params:
            return JSONResponse(failure(request.state.request_id, "INVALID_REQUEST", "invalid_request"), status_code=422)
        try:
            result = await gateway.invoke(body.tool, body.arguments, key, request.state.request_id)
        except ValidationError:
            result = failure(request.state.request_id, "INVALID_REQUEST", "invalid_request")
            journal.event(type="schema_denied", request_id=request.state.request_id)
        except (httpx.HTTPError, ValueError, KeyError, sqlite3.Error):
            result = failure(request.state.request_id, "GATEWAY_UNAVAILABLE", "technical_error", True)
            journal.event(type="technical_failure", request_id=request.state.request_id, operation_key=key)
        return result

    app.add_middleware(TraceMiddleware, name="gateway.http")
    return app


def from_env():
    context = Context.model_validate(json.loads(Path(os.environ["GATEWAY_CONTEXT"]).read_text(encoding="utf-8")))
    upstream = ApiClient(os.environ["BUSINESS_API_URL"], os.environ["BUSINESS_MCP_USERNAME"], os.environ["BUSINESS_MCP_PASSWORD"])
    return create_app(context, os.environ["GATEWAY_TOKEN"], upstream, Journal(os.environ["GATEWAY_JOURNAL"], context))
