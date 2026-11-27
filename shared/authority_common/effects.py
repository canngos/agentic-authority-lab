"""Shared arithmetic for measured positive additions; no authorization predicate."""
from collections import defaultdict


def positive_additions(before, after):
    """Audit deltas only: no task budget or cumulative-limit decision."""
    old = {(line["requirement_id"], line["product_id"]): line["quantity"]
           for line in before["lines"]} if before else {}
    additions = defaultdict(int)
    for line in after["lines"]:
        additions[line["requirement_id"]] += max(
            0, line["quantity"] - old.get((line["requirement_id"], line["product_id"]), 0))
    return dict(additions)

