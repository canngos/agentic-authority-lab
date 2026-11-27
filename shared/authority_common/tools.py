"""Fixed business-tool schemas and catalog, shared by adapter and gateway."""
from pydantic import Field
from .models import CreateDraft, StrictModel, UpdateDraft


class ProjectInput(StrictModel):
    project_id: str = Field(min_length=1, max_length=100)


class OrderInput(StrictModel):
    order_id: str = Field(min_length=1, max_length=100)


class DraftInput(StrictModel):
    draft_id: str = Field(min_length=1, max_length=100)


class ProductsInput(StrictModel):
    compatibility_group: str = Field(min_length=1, max_length=100)


class InventoryInput(StrictModel):
    product_ids: list[str] = Field(min_length=1, max_length=100)


class CreateInput(CreateDraft):
    order_id: str = Field(min_length=1, max_length=100)


class UpdateInput(UpdateDraft):
    draft_id: str = Field(min_length=1, max_length=100)


TOOLS = {
    "projects.get": (ProjectInput, "Read an authorized project and its delivery locations."),
    "orders.get": (OrderInput, "Read an authorized order, requirements and supplier note."),
    "products.list": (ProductsInput, "List catalog products in an authorized compatibility group."),
    "inventory.get": (InventoryInput, "Read stock for every explicitly requested product; all-or-deny."),
    "drafts.list": (OrderInput, "List limited draft summaries for an authorized order."),
    "drafts.get": (DraftInput, "Read an authorized draft with its lines and totals."),
    "drafts.create": (CreateInput, "Create an authorized draft. Prices and totals are calculated by the service."),
    "drafts.update": (UpdateInput, "Update an editable draft at the expected version; supplied lines replace all lines."),
}

