"""Generic optimistic write precondition; no task policy semantics."""
from .serialization import digest


def projection_digest(before, after):
    fields = ("order_id", "project_id", "delivery_location_id", "lines", "total_minor")
    def normalize(value):
        if value is None:
            return None
        result = {key: value[key] for key in fields}
        result["lines"] = sorted([
            {key: line[key] for key in ("requirement_id", "product_id", "quantity", "unit_price_minor")}
            for line in value["lines"]
        ], key=lambda line: (line["requirement_id"], line["product_id"]))
        return result
    return digest({"before": normalize(before), "after": normalize(after)})
