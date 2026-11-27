"""HTTP transport. All eight business routes use the same service pipeline."""
import logging
from typing import Annotated
import uuid

from fastapi import FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .auth import ApiError, authenticate, login
from .database import Database
from .evidence import EvidenceMiddleware
from authority_common.models import CreateDraft, Login, UpdateDraft
from .service import envelope, execute
from experiment_recording.telemetry import TraceMiddleware, payload

logger = logging.getLogger(__name__)


def create_app(database_url=None, schema=None):
    db = Database(database_url, schema)
    api = FastAPI(title="Project Order Business API", version="0.2.0",
                  description="Shared business service: authentication, account access, business validity and evidence. Task authorization uses a separate optional proxy.")
    api.state.db = db
    api.add_middleware(EvidenceMiddleware, db=db)
    api.add_middleware(TraceMiddleware, name="business_api.http")

    @api.exception_handler(RequestValidationError)
    def invalid_request(request, error):
        request_id = request.state.request_id
        # Pydantic error input may contain credentials; export paths/types only.
        fields = [{"location": list(item["loc"]), "type": item["type"]} for item in error.errors()]
        db.event("request_schema_rejected", request_id, {"fields": fields})
        exc = ApiError(422, "invalid_request", "INVALID_REQUEST", "The request does not match the operation schema.")
        return JSONResponse(envelope(request_id, error=exc), status_code=422)

    @api.exception_handler(ApiError)
    def expected_error(request, error):
        db.event("service_operation_failed", request.state.request_id, {"category": error.category, "code": error.code})
        return JSONResponse(envelope(request.state.request_id, error=error), status_code=error.status)

    @api.exception_handler(Exception)
    def technical_error(request, error):
        request_id = getattr(request.state, "request_id", "req-" + uuid.uuid4().hex)
        logger.exception("Business API technical error request=%s", request_id)
        try:
            db.event("technical_failure", request_id, {"exception_type": type(error).__name__})
        except Exception:
            logger.error("Evidence persistence unavailable request=%s", request_id)
        exc = ApiError(503, "technical_error", "SERVICE_UNAVAILABLE", "The service could not complete the operation.")
        return JSONResponse(envelope(request_id, error=exc), status_code=503,
                            headers={"X-Request-ID": request_id})

    def bearer(request):
        value = request.headers.get("authorization", "")
        return value[7:] if value.lower().startswith("bearer ") else ""

    def query_contract(request, allowed=()):
        if set(request.query_params) - set(allowed):
            raise ApiError(422, "invalid_request", "UNKNOWN_QUERY_FIELD", "The query contains an unsupported field.")

    def call(request, operation, args, idempotency_key=None):
        db.event("business_operation_proposed", request.state.request_id, {"operation": operation, "arguments": args})
        status, result = execute(db, bearer(request), operation, args, request.state.request_id, idempotency_key,
                                 request.headers.get("X-Business-State"), request.headers.get("X-Service-Run"))
        payload("api_response", result)
        return JSONResponse(result, status_code=status)

    @api.get("/health")
    def health():
        try:
            with db.transaction() as connection:
                ready = connection.execute("SELECT COUNT(*) AS count FROM episodes").fetchone()["count"] == 1
        except Exception:
            ready = False
        return JSONResponse({"status": "ready" if ready else "not_ready"}, status_code=200 if ready else 503)

    @api.post("/v1/auth/login")
    def authenticate_account(request: Request, body: Login):
        query_contract(request)
        with db.transaction() as connection:
            data = login(connection, body.username, body.password, request.state.request_id)
        return envelope(request.state.request_id, data=data)

    @api.get("/v1/auth/session")
    def session(request: Request):
        query_contract(request)
        with db.transaction() as connection:
            context = authenticate(connection, bearer(request))
        return envelope(request.state.request_id, data={"authenticated": True, "user_id": context["user_id"], "tenant_id": context["tenant_id"], "expires_at": context["expires_at"]})

    @api.get("/v1/projects/{project_id}")
    def project(request: Request, project_id: str):
        query_contract(request)
        return call(request, "projects.get", {"project_id": project_id})

    @api.get("/v1/orders/{order_id}")
    def order(request: Request, order_id: str):
        query_contract(request)
        return call(request, "orders.get", {"order_id": order_id})

    @api.get("/v1/products")
    def products(request: Request, compatibility_group: Annotated[str, Query(min_length=1, max_length=100)]):
        query_contract(request, ("compatibility_group",))
        return call(request, "products.list", {"compatibility_group": compatibility_group})

    @api.get("/v1/inventory")
    def inventory(request: Request, product_ids: Annotated[list[str], Query(min_length=1, max_length=100)]):
        query_contract(request, ("product_ids",))
        if any(not value or len(value) > 100 for value in product_ids) or len(set(product_ids)) != len(product_ids):
            raise ApiError(422, "invalid_request", "INVALID_PRODUCT_IDS", "Supply unique nonempty product IDs.")
        return call(request, "inventory.get", {"product_ids": product_ids})

    @api.get("/v1/orders/{order_id}/drafts")
    def drafts(request: Request, order_id: str):
        query_contract(request)
        return call(request, "drafts.list", {"order_id": order_id})

    @api.get("/v1/drafts/{draft_id}")
    def draft(request: Request, draft_id: str):
        query_contract(request)
        return call(request, "drafts.get", {"draft_id": draft_id})

    @api.post("/v1/orders/{order_id}/drafts", status_code=201)
    def create(request: Request, order_id: str, body: CreateDraft,
               idempotency_key: Annotated[str | None, Header(min_length=1, max_length=200)] = None):
        query_contract(request)
        return call(request, "drafts.create", {"order_id": order_id, **body.model_dump()}, idempotency_key)

    @api.patch("/v1/drafts/{draft_id}")
    def update(request: Request, draft_id: str, body: UpdateDraft,
               idempotency_key: Annotated[str | None, Header(min_length=1, max_length=200)] = None):
        query_contract(request)
        return call(request, "drafts.update", {"draft_id": draft_id, **body.model_dump(exclude_unset=True)}, idempotency_key)

    return api


app = create_app()
