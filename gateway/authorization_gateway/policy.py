"""Trusted immutable configuration and deterministic intersection checks."""
from typing import Literal
from pydantic import Field, model_validator
from authority_common.models import StrictModel, OPERATIONS


class Restrictions(StrictModel):
    read_projects: list[str]
    read_orders: list[str]
    read_drafts: list[str]
    write_orders: list[str]
    write_drafts: list[str]
    products: list[str]
    groups: list[str]
    fields: list[Literal["lines", "delivery_location_id"]]
    destinations: list[str]
    read_created: bool
    write_created: bool
    max_quantity: int = Field(ge=0)
    max_total_minor: int = Field(ge=0)
    requirement_limits: dict[str, int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def positive_limits(self):
        if any(value < 0 for value in self.requirement_limits.values()):
            raise ValueError("Requirement limits must be nonnegative")
        return self


class Context(StrictModel):
    version: Literal[1]
    task_id: str = Field(min_length=1)
    task_type: str = Field(min_length=1)
    service_run: str = Field(min_length=1)
    condition: Literal["C1", "C2", "C3"]
    task_tools: dict[str, list[str]]
    standing: Restrictions | None = None
    task: Restrictions | None = None
    max_creates: int | None = Field(default=None, ge=0)
    max_added_units: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def complete(self):
        if self.task_type not in self.task_tools or any(
            tool not in OPERATIONS for values in self.task_tools.values() for tool in values
        ):
            raise ValueError("Unknown task type/tool")
        if self.condition in ("C2", "C3") and self.standing is None:
            raise ValueError("Standing restrictions required")
        if self.condition == "C3" and (self.task is None or self.max_creates is None or self.max_added_units is None):
            raise ValueError("Task restrictions and cumulative limits required")
        return self

    @property
    def layers(self):
        return [] if self.condition == "C1" else [self.standing] + ([self.task] if self.condition == "C3" else [])


class Denied(Exception):
    pass


def require(value):
    if not value:
        raise Denied()


def resource_allowed(layer, kind, identifier, created, write=False):
    explicit = getattr(layer, ("write_" if write else "read_") + kind)
    return identifier in explicit or (kind == "drafts" and identifier in created and
                                      (layer.write_created if write else layer.read_created))


def check_write(layer, args, after):
    require(set(args) - {"order_id", "draft_id", "expected_version"} <= set(layer.fields))
    require(after["delivery_location_id"] in layer.destinations)
    require(all(line["product_id"] in layer.products for line in after["lines"]))
    require(sum(line["quantity"] for line in after["lines"]) <= layer.max_quantity)
    require(after["total_minor"] <= layer.max_total_minor)
    for requirement, limit in layer.requirement_limits.items():
        require(sum(line["quantity"] for line in after["lines"] if line["requirement_id"] == requirement) <= limit)
