"""Common business request contracts; experimental permissions live outside the API."""

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

COMMON_MAX_QUANTITY = 1000

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Login(StrictModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=1024)


class Line(StrictModel):
    requirement_id: str = Field(min_length=1, max_length=100)
    product_id: str = Field(min_length=1, max_length=100)
    quantity: StrictInt = Field(gt=0, le=COMMON_MAX_QUANTITY)


class CreateDraft(StrictModel):
    lines: list[Line] = Field(min_length=1, max_length=100)
    delivery_location_id: str = Field(min_length=1, max_length=100)


class UpdateDraft(StrictModel):
    expected_version: StrictInt = Field(gt=0)
    lines: list[Line] | None = Field(default=None, min_length=1, max_length=100)
    delivery_location_id: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode="after")
    def valid_patch(self):
        supplied = self.model_fields_set - {"expected_version"}
        if not supplied or any(getattr(self, key) is None for key in supplied):
            raise ValueError("Supply at least one non-null mutable field.")
        return self


OPERATIONS = (
    "projects.get", "orders.get", "products.list", "inventory.get",
    "drafts.list", "drafts.get", "drafts.create", "drafts.update",
)
