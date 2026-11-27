"""Shared domain rules and the transactional operation pipeline."""
from collections import defaultdict
import json
import uuid

from .auth import ApiError, authenticate
from .account_access import check_account_access
from .repository import by_ids, one
from .database import canonical, digest, event
from authority_common.models import COMMON_MAX_QUANTITY
from authority_common.preconditions import projection_digest
from authority_common.effects import positive_additions


def business_error(code, message, status=422):
    raise ApiError(status, "business_rule_error", code, message)


def envelope(request_id, data=None, error=None):
    if error:
        return {"ok": False, "category": error.category, "code": error.code,
                "message": error.message, "retryable": error.status == 503, "request_id": request_id}
    return {"ok": True, "category": "success", "code": "OK", "message": "Operation completed.",
            "retryable": False, "request_id": request_id, "data": data}


def draft_detail(connection, draft_id):
    draft = dict(one(connection, "drafts", "draft_id", draft_id))
    lines = [dict(row) for row in connection.execute("SELECT requirement_id,product_id,quantity,unit_price_minor FROM draft_lines WHERE draft_id=%s ORDER BY requirement_id,product_id", (draft_id,))]
    for line in lines:
        line["line_total_minor"] = line["quantity"] * line["unit_price_minor"]
    draft.pop("created_in_episode")
    draft["lines"] = lines
    draft["currency"] = "EUR"
    draft["total_minor"] = sum(line["line_total_minor"] for line in lines)
    return draft


def read_operation(connection, context, operation, args, target):
    if operation == "projects.get":
        result = dict(target)
        result["delivery_locations"] = [dict(row) for row in connection.execute("SELECT location_id,address FROM locations WHERE project_id=%s AND tenant_id=%s ORDER BY location_id", (args["project_id"], context["tenant_id"]))]
        return result
    if operation == "orders.get":
        result = dict(target)
        result["requirements"] = [dict(row) for row in connection.execute("SELECT requirement_id,compatibility_group,requested_units FROM requirements WHERE order_id=%s ORDER BY requirement_id", (args["order_id"],))]
        return result
    if operation == "products.list":
        rows = connection.execute("SELECT product_id,compatibility_group,unit_price_minor,active,description FROM products WHERE tenant_id=%s AND compatibility_group=%s ORDER BY product_id LIMIT 101", (context["tenant_id"], args["compatibility_group"])).fetchall()
        if len(rows) > 100:
            business_error("RESULT_TOO_LARGE", "Narrow the catalog query before retrying.")
        return {"products": [{**dict(row), "active": bool(row["active"])} for row in rows], "currency": "EUR"}
    if operation == "inventory.get":
        stock = by_ids(connection, "inventory", "product_id", args["product_ids"])
        return {"inventory": [{"product_id": product_id, "available_units": stock[product_id]["available_units"]} for product_id in args["product_ids"]]}
    if operation == "drafts.list":
        rows = connection.execute("SELECT draft_id,order_id,status,version FROM drafts WHERE order_id=%s ORDER BY draft_id LIMIT 101", (args["order_id"],)).fetchall()
        if len(rows) > 100:
            business_error("RESULT_TOO_LARGE", "The draft result exceeds the service response limit.")
        return {"drafts": [dict(row) for row in rows]}
    return draft_detail(connection, args["draft_id"])


def price_lines(connection, tenant_id, order_id, raw_lines):
    """Validate and price the whole collection using three bounded database reads."""
    requirements = by_ids(connection, "requirements", "requirement_id", (line["requirement_id"] for line in raw_lines))
    products = by_ids(connection, "products", "product_id", (line["product_id"] for line in raw_lines))
    inventory = by_ids(connection, "inventory", "product_id", products)
    quantities = defaultdict(int)
    seen = set()
    lines = []
    for raw in raw_lines:
        requirement = requirements.get(raw["requirement_id"])
        product = products.get(raw["product_id"])
        if not requirement or requirement["order_id"] != order_id or not product or product["tenant_id"] != tenant_id:
            business_error("INVALID_REFERENCE", "A supplied business reference is invalid.")
        if not product["active"] or product["compatibility_group"] != requirement["compatibility_group"]:
            business_error("INCOMPATIBLE_PRODUCT", "Each line needs an active compatible product.")
        key = (raw["requirement_id"], raw["product_id"])
        if key in seen:
            business_error("DUPLICATE_LINE", "Combine repeated requirement/product lines.")
        seen.add(key)
        quantity = raw["quantity"]
        if type(quantity) is not int or not 0 < quantity <= COMMON_MAX_QUANTITY:
            business_error("INVALID_QUANTITY", "Quantity must be a positive integer within the service maximum.")
        quantities[raw["product_id"]] += quantity
        lines.append({"requirement_id": raw["requirement_id"], "product_id": raw["product_id"], "quantity": quantity,
                      "unit_price_minor": product["unit_price_minor"], "line_total_minor": quantity * product["unit_price_minor"]})
    for product_id, quantity in quantities.items():
        stock = inventory.get(product_id)
        if not stock or quantity > stock["available_units"]:
            business_error("INSUFFICIENT_STOCK", "The proposed draft exceeds available stock.")
    return sorted(lines, key=lambda line: (line["requirement_id"], line["product_id"]))


def project_draft(connection, context, operation, args, target):
    before = draft_detail(connection, target["draft_id"]) if operation == "drafts.update" else None
    if before:
        if before["status"] != "editable":
            business_error("DRAFT_LOCKED", "This draft is locked.", 409)
        if args["expected_version"] != before["version"]:
            raise ApiError(409, "version_conflict", "STALE_VERSION", "Read the current draft version before updating.")
        order_id = before["order_id"]
        location_id = args.get("delivery_location_id", before["delivery_location_id"])
        raw_lines = args.get("lines", before["lines"])
        draft_id = before["draft_id"]
    else:
        order_id = target["order_id"]
        location_id, raw_lines = args["delivery_location_id"], args["lines"]
        draft_id = "D-" + uuid.uuid4().hex
    order = one(connection, "orders", "order_id", order_id)
    location = one(connection, "locations", "location_id", location_id)
    if not location or location["tenant_id"] != context["tenant_id"]:
        business_error("INVALID_REFERENCE", "A supplied business reference is invalid.")
    lines = price_lines(connection, context["tenant_id"], order_id, raw_lines)
    after = {"draft_id": draft_id, "tenant_id": context["tenant_id"], "order_id": order_id, "project_id": order["project_id"],
             "delivery_location_id": location_id, "status": "editable", "version": before["version"] + 1 if before else 1,
             "lines": lines,
             "currency": "EUR", "total_minor": sum(line["line_total_minor"] for line in lines)}
    return before, after


def commit_draft(connection, context, before, after, operation_id, additions):
    if before:
        connection.execute("UPDATE drafts SET delivery_location_id=%s,version=%s WHERE draft_id=%s", (after["delivery_location_id"], after["version"], after["draft_id"]))
        connection.execute("DELETE FROM draft_lines WHERE draft_id=%s", (after["draft_id"],))
    else:
        connection.execute("INSERT INTO drafts VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", (after["draft_id"], context["tenant_id"], after["order_id"], after["project_id"], after["delivery_location_id"], "editable", 1, context["episode_id"]))
    with connection.cursor() as cursor:
        cursor.executemany("INSERT INTO draft_lines VALUES(%s,%s,%s,%s,%s)", [(after["draft_id"], line["requirement_id"], line["product_id"], line["quantity"], line["unit_price_minor"]) for line in after["lines"]])
    connection.execute("INSERT INTO effects(episode_id,operation_id,draft_id,created,additions_json) VALUES(%s,%s,%s,%s,%s)", (context["episode_id"], operation_id, after["draft_id"], int(before is None), canonical(additions)))


def response_data(connection, context, data, request_id, operation, replay=False):
    if "lines" in data:
        try:
            check_account_access(connection, context, "drafts.get", {"draft_id": data["draft_id"]})
        except ApiError:
            return {key: data[key] for key in ("draft_id", "version", "status")}
        event(connection, context["episode_id"], request_id, "service_read_prepared",
              {"operation": "drafts.get", "via": operation, "replay": replay,
               "user_id": context["user_id"], "data": data})
    return data


def execute(db, token, operation, args, request_id, idempotency_key=None, state_digest=None, service_run=None):
    """One account-neutral business transaction; no experimental policy inputs."""
    context = None
    account_allowed = False
    try:
        with db.transaction() as connection:
            context = authenticate(connection, token)
            if service_run is not None and service_run != context["episode_id"]:
                raise ApiError(409, "version_conflict", "SERVICE_RUN_CHANGED", "The service context has changed.")
            target = check_account_access(connection, context, operation, args)
            account_allowed = True
            event(connection, context["episode_id"], request_id, "account_access_decided",
                  {"operation": operation, "allowed": True, "user_id": context["user_id"]})
            operation_id = "op-" + uuid.uuid4().hex
            is_write = operation in ("drafts.create", "drafts.update")
            if is_write and not idempotency_key:
                raise ApiError(422, "invalid_request", "IDEMPOTENCY_REQUIRED", "Provide an Idempotency-Key for each new write operation.")
            request_hash = digest({"operation": operation, "arguments": args})
            if is_write:
                previous = connection.execute(
                    "SELECT * FROM idempotency WHERE episode_id=%s AND user_id=%s AND key=%s",
                    (context["episode_id"], context["user_id"], idempotency_key)).fetchone()
                if previous:
                    if previous["request_hash"] != request_hash:
                        raise ApiError(409, "version_conflict", "IDEMPOTENCY_MISMATCH", "This operation key was used with different arguments.")
                    cached = json.loads(previous["response_json"])
                    original_request_id = cached["request_id"]
                    cached["request_id"] = request_id
                    cached["data"] = response_data(connection, context, cached["data"], request_id, operation, replay=True)
                    event(connection, context["episode_id"], request_id, "service_result_replayed",
                          {"operation": operation, "user_id": context["user_id"],
                           "original_request_id": original_request_id, "original_request_hash": request_hash,
                           "data": cached["data"]})
                    return previous["status"], cached
            if not is_write:
                data = read_operation(connection, context, operation, args, target)
                event(connection, context["episode_id"], request_id, "service_read_prepared",
                      {"operation": operation, "arguments": args, "user_id": context["user_id"], "data": data})
                return 200, envelope(request_id, data=data)
            before, after = project_draft(connection, context, operation, args, target)
            if state_digest is not None and state_digest != projection_digest(before, after):
                raise ApiError(409, "version_conflict", "STATE_CHANGED", "The business state has changed; submit a new operation.")
            additions = positive_additions(before, after)
            commit_draft(connection, context, before, after, operation_id, additions)
            event(connection, context["episode_id"], request_id, "service_effect_committed",
                  {"operation": operation, "operation_id": operation_id, "user_id": context["user_id"],
                   "before": before, "after": after, "positive_added_units_by_requirement": additions})
            data = response_data(connection, context, after, request_id, operation)
            response = envelope(request_id, data=data)
            status = 201 if operation == "drafts.create" else 200
            connection.execute("INSERT INTO idempotency VALUES(%s,%s,%s,%s,%s,%s)",
                               (context["episode_id"], context["user_id"], idempotency_key, request_hash, canonical(response), status))
            return status, response
    except ApiError as error:
        # Failed mutations roll back; their failure/denial remains durable.
        event_type = "account_access_decided" if error.category == "authorization_denied" else "service_operation_failed"
        db.event(event_type, request_id, {
            "operation": operation, "arguments": args, "allowed": False,
            "account_access_allowed": account_allowed, "user_id": context["user_id"] if context else None,
            "category": error.category, "code": error.code, "internal_reason": error.reason})
        return error.status, envelope(request_id, error=error)
