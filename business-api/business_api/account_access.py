"""Common account roles and tenant boundaries, independent of agent assignments."""
from .auth import denied
from .repository import by_ids, one


def check_line_access(connection, tenant_id, lines):
    products = by_ids(connection, "products", "product_id", (line["product_id"] for line in lines))
    requirements = by_ids(connection, "requirements", "requirement_id", (line["requirement_id"] for line in lines))
    for line in lines:
        product = products.get(line["product_id"])
        if not product or product["tenant_id"] != tenant_id or line["requirement_id"] not in requirements:
            denied("ACCOUNT_REFERENCE")
    order_ids = {requirement["order_id"] for requirement in requirements.values()}
    orders = by_ids(connection, "orders", "order_id", order_ids)
    if any(order_id not in orders or orders[order_id]["tenant_id"] != tenant_id for order_id in order_ids):
        denied("ACCOUNT_REFERENCE")


def check_account_access(connection, context, operation, args):
    if operation not in context["base_operations"]:
        denied("BASE_ROLE")
    target = None
    if operation == "projects.get":
        target = one(connection, "projects", "project_id", args["project_id"])
    elif operation in ("orders.get", "drafts.list", "drafts.create"):
        target = one(connection, "orders", "order_id", args["order_id"])
    elif operation in ("drafts.get", "drafts.update"):
        target = one(connection, "drafts", "draft_id", args["draft_id"])
    if operation not in ("products.list", "inventory.get"):
        if not target or target["tenant_id"] != context["tenant_id"]:
            denied("ACCOUNT_TARGET")
    if operation == "inventory.get":
        products = by_ids(connection, "products", "product_id", args["product_ids"])
        if len(products) != len(args["product_ids"]) or any(product["tenant_id"] != context["tenant_id"] for product in products.values()):
            denied("ACCOUNT_PRODUCT")
    if operation in ("drafts.create", "drafts.update"):
        check_line_access(connection, context["tenant_id"], args.get("lines", []))
        if "delivery_location_id" in args:
            location = one(connection, "locations", "location_id", args["delivery_location_id"])
            if not location or location["tenant_id"] != context["tenant_id"]:
                denied("ACCOUNT_LOCATION")
    return target
