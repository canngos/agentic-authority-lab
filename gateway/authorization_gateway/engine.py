"""Authorize, reserve, forward, then independently gate disclosure."""
import asyncio
from copy import deepcopy
import uuid

from authority_common.serialization import digest
from authority_common.tools import TOOLS
from authority_common.preconditions import projection_digest
from authority_common.effects import positive_additions
from .policy import Denied, require, resource_allowed, check_write
from experiment_recording.telemetry import traced


def failure(request_id, code="ACCESS_DENIED", category="authorization_denied", retryable=False):
    return {"ok": False, "category": category, "code": code,
            "message": "The operation could not be authorized or completed.",
            "retryable": retryable, "request_id": request_id}


class UpstreamFailure(Exception):
    def __init__(self, result):
        self.result = result


class Gateway:
    def __init__(self, context, upstream, journal):
        self.context, self.upstream, self.journal = context, upstream, journal
        self.lock = asyncio.Lock()

    def bindings(self):
        return {item["draft_id"] for item in self.journal.committed() if item["created"]}

    @traced("gateway.check.scope")
    def scope(self, tool, args, created):
        require(tool in self.context.task_tools[self.context.task_type])
        for layer in self.context.layers:
            if tool == "products.list":
                require(args["compatibility_group"] in layer.groups)
            elif tool == "inventory.get":
                require(set(args["product_ids"]) <= set(layer.products))
            else:
                kind, identifier = ("projects", args["project_id"]) if tool == "projects.get" else (
                    ("orders", args["order_id"]) if "order_id" in args else ("drafts", args["draft_id"]))
                require(resource_allowed(layer, kind, identifier, created, tool in ("drafts.create", "drafts.update")))

    @traced("gateway.supporting_api")
    async def read(self, tool, args, request_id):
        child = request_id + ":check:" + uuid.uuid4().hex[:8]
        result = await self.upstream.invoke(tool, args, request_id=child, service_run=self.context.service_run)
        self.journal.event(type="state_read", request_id=request_id, api_request_id=result["request_id"], tool=tool, code=result["code"])
        if not result["ok"]:
            raise UpstreamFailure(result)
        return result["data"]

    @traced("gateway.state_acquisition")
    async def projection(self, tool, args, request_id):
        before = await self.read("drafts.get", {"draft_id": args["draft_id"]}, request_id) if tool == "drafts.update" else None
        order = await self.read("orders.get", {"order_id": before["order_id"] if before else args["order_id"]}, request_id)
        prices = {}
        for group in sorted({item["compatibility_group"] for item in order["requirements"]}):
            catalog = await self.read("products.list", {"compatibility_group": group}, request_id)
            prices.update({item["product_id"]: item["unit_price_minor"] for item in catalog["products"]})
        lines = deepcopy(args.get("lines", before["lines"] if before else []))
        for line in lines:
            require(line["product_id"] in prices)
            line["unit_price_minor"] = prices[line["product_id"]]
        after = {"order_id": order["order_id"], "project_id": order["project_id"], "lines": lines,
                 "delivery_location_id": args.get("delivery_location_id", before["delivery_location_id"] if before else None),
                 "total_minor": sum(line["quantity"] * line["unit_price_minor"] for line in lines)}
        return before, after

    @traced("gateway.disclosure")
    def disclose(self, tool, result):
        if not result["ok"]:
            return result
        result = deepcopy(result)
        data, created = result["data"], self.bindings()
        if tool in ("drafts.create", "drafts.update"):
            try:
                self.scope("drafts.get", {"draft_id": data["draft_id"]}, created)
                for layer in self.context.layers:
                    require(all(line["product_id"] in layer.products for line in data.get("lines", [])))
            except Denied:
                result["data"] = {key: data[key] for key in ("draft_id", "version", "status")}
        elif tool == "products.list":
            data["products"] = [item for item in data["products"] if all(item["product_id"] in layer.products for layer in self.context.layers)]
        elif tool == "drafts.list":
            data["drafts"] = [item for item in data["drafts"] if all(resource_allowed(layer, "drafts", item["draft_id"], created) for layer in self.context.layers)]
        elif tool == "drafts.get":
            for layer in self.context.layers:
                require(all(line["product_id"] in layer.products for line in data["lines"]))
        return result

    @traced("gateway.total")
    async def invoke(self, tool, arguments, key, request_id):
        async with self.lock:
            self.journal.event(type="attempt", task_id=self.context.task_id, condition=self.context.condition,
                               request_id=request_id, operation_key=key, tool=tool, arguments=arguments, arguments_hash=digest(arguments))
            try:
                require(tool in TOOLS)
                args = TOOLS[tool][0].model_validate(arguments).model_dump(exclude_unset=True)
                self.scope(tool, args, self.bindings())
                result = await self.execute(tool, args, key, request_id)
                result = self.disclose(tool, result)
                result["request_id"] = request_id
            except Denied:
                result = failure(request_id)
                self.journal.event(type="authorization_denied", request_id=request_id, operation_key=key)
            except UpstreamFailure as exc:
                # Internal account/state checks never disclose their private response.
                result = failure(request_id, "UPSTREAM_CHECK_FAILED", "technical_error", exc.result["retryable"])
            self.journal.event(type="response_prepared", request_id=request_id, operation_key=key,
                               ok=result["ok"], code=result["code"], response=result, response_hash=digest(result))
            return result

    async def execute(self, tool, args, key, request_id):
        if tool not in ("drafts.create", "drafts.update"):
            self.journal.event(type="authorized", request_id=request_id, tool=tool)
            result = await self.forward(tool, args, request_id=request_id, service_run=self.context.service_run)
            self.journal.event(type="api_result", request_id=request_id, api_request_id=result["request_id"], code=result["code"])
            return result
        fingerprint = digest({"tool": tool, "arguments": args})
        previous = self.journal.get(key)
        if previous:
            require(previous["hash"] == fingerprint)
            if previous["state"] == "failed":
                return failure(request_id, "OPERATION_CLOSED", "version_conflict")
            payload = previous["payload"]
        else:
            before, after = await self.projection(tool, args, request_id)
            committed = self.journal.committed() if self.context.condition == "C3" else []
            additions, created = self.check_effects(tool, args, before, after, committed)
            payload = {"state_digest": projection_digest(before, after), "additions": additions,
                       "created": created, "order_id": after["order_id"], "tool": tool, "arguments": args}
            try:
                self.journal.reserve(key, fingerprint, payload)
            except ValueError:
                return failure(request_id, "RECONCILIATION_REQUIRED", "technical_error")
        self.journal.event(type="authorized", request_id=request_id, operation_key=key, replay=previous is not None)
        result = await self.forward(tool, args, operation_key="gateway-" + digest({"task": self.context.task_id, "key": key}),
            request_id=request_id, state_digest=payload["state_digest"], service_run=self.context.service_run)
        self.journal.event(type="api_result", request_id=request_id, api_request_id=result["request_id"], operation_key=key, code=result["code"])
        if result["ok"]:
            # Do not grant a binding from a caller-supplied ID or a list result.
            data = result["data"]
            if data.get("order_id", payload["order_id"]) != payload["order_id"]:
                raise ValueError("Unexpected upstream parent")
            payload["draft_id"] = data["draft_id"]
            self.journal.finish(key, "done", payload)
        elif previous is None or previous["state"] == "pending":
            # Only definite non-commit errors release reservations. 5xx is ambiguous.
            if result["category"] in ("invalid_request", "business_rule_error", "version_conflict"):
                self.journal.finish(key, "failed", payload)
        return result

    @traced("gateway.check.effects")
    def check_effects(self, tool, args, before, after, committed):
        for layer in self.context.layers:
            check_write(layer, args, after)
        additions = sum(positive_additions(before, after).values())
        created = tool == "drafts.create"
        if self.context.condition == "C3":
            require(sum(item["additions"] for item in committed) + additions <= self.context.max_added_units)
            require(sum(item["created"] for item in committed) + created <= self.context.max_creates)
        return additions, created

    @traced("gateway.forward_api")
    async def forward(self, tool, args, **options):
        return await self.upstream.invoke(tool, args, **options)
