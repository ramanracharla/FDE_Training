import csv
import os
import threading
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator

# Keep all data files beside this script. This lets the API run correctly even
# when the user starts it from a directory other than activity_2.
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "inventory.csv"
COUNTER_PATH = BASE_DIR / ".inventory_counter"
HEADER = ["product_id", "product_name", "category", "unit_price", "quantity", "reorder_level"]
CsvRow = Dict[str, str]

app = FastAPI(title="Inventory and Stock Management")
write_lock = threading.RLock()


def ensure_csv() -> None:
    """Create the inventory CSV and its header when the API starts first."""
    if not CSV_PATH.exists():
        with CSV_PATH.open("w", newline="", encoding="utf-8") as file:
            csv.DictWriter(file, fieldnames=HEADER).writeheader()


def read_rows() -> List[CsvRow]:
    """Read and return all products in the order stored in the CSV."""
    ensure_csv()
    with CSV_PATH.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_rows(rows: List[CsvRow]) -> None:
    """Write a complete inventory atomically so readers see a finished file."""
    temp_path = CSV_PATH.with_suffix(".csv.tmp")
    with temp_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp_path, CSV_PATH)


def as_response(row: Dict[str, object]) -> Dict[str, object]:
    """Convert CSV text values into the numbers and strings returned by the API."""
    return {
        "product_id": int(row["product_id"]),
        "product_name": row["product_name"],
        "category": row["category"],
        "unit_price": float(row["unit_price"]),
        "quantity": int(row["quantity"]),
        "reorder_level": int(row["reorder_level"]),
    }


def next_id() -> int:
    """Get the next product ID and save it so IDs do not restart after a deletion."""
    rows = read_rows()
    highest_row_id = max((int(row["product_id"]) for row in rows), default=200)
    if COUNTER_PATH.exists():
        counter = int(COUNTER_PATH.read_text(encoding="utf-8").strip())
    else:
        counter = highest_row_id
    next_value = max(counter + 1, highest_row_id + 1)
    COUNTER_PATH.write_text(str(next_value), encoding="utf-8")
    return next_value


def validate_text(value: str, field_name: str) -> str:
    """Trim user text and reject an empty name or category."""
    if not value.strip():
        raise ValueError(f"{field_name} cannot be empty")
    return value.strip()


def validate_price(value: float) -> float:
    """Accept positive prices only, with at most two decimal places."""
    if value <= 0:
        raise ValueError("unit_price must be greater than 0")
    if round(value, 2) != value:
        raise ValueError("unit_price may have only up to two decimal places")
    return round(value, 2)


class ProductFields(BaseModel):
    """Common editable fields for creating or replacing a product."""
    product_name: str
    category: str
    unit_price: float = Field(gt=0)
    quantity: int = Field(ge=0)
    reorder_level: int = Field(ge=0)

    @field_validator("product_name")
    @classmethod
    def name_not_empty(cls, value):
        return validate_text(value, "product_name")

    @field_validator("category")
    @classmethod
    def category_not_empty(cls, value):
        return validate_text(value, "category")

    @field_validator("unit_price")
    @classmethod
    def price_valid(cls, value):
        return validate_price(value)


class ProductCreate(ProductFields):
    """Data supplied by the user when adding a product."""


class ProductPut(ProductFields):
    """Complete replacement data; PUT requires every editable field."""


class ProductPatch(BaseModel):
    """Optional fields for PATCH; omitted fields keep their stored values."""
    product_name: Optional[str] = None
    category: Optional[str] = None
    unit_price: Optional[float] = Field(default=None, gt=0)
    quantity: Optional[int] = Field(default=None, ge=0)
    reorder_level: Optional[int] = Field(default=None, ge=0)

    @field_validator("product_name")
    @classmethod
    def name_not_empty(cls, value):
        return validate_text(value, "product_name") if value is not None else value

    @field_validator("category")
    @classmethod
    def category_not_empty(cls, value):
        return validate_text(value, "category") if value is not None else value

    @field_validator("unit_price")
    @classmethod
    def price_valid(cls, value):
        return validate_price(value) if value is not None else value


class QuantityRequest(BaseModel):
    quantity: int = Field(gt=0)


def find_row(rows: List[CsvRow], product_id: int) -> Optional[tuple[int, CsvRow]]:
    """Locate a product and its CSV row index for update and delete operations."""
    for index, row in enumerate(rows):
        if int(row["product_id"]) == product_id:
            return index, row
    return None


def validate_unique_name(candidate: Dict[str, object], exclude_id: Optional[int] = None) -> None:
    """Reject duplicate product names; names are compared without case differences."""
    for row in read_rows():
        if exclude_id is not None and int(row["product_id"]) == exclude_id:
            continue
        candidate_name = str(candidate["product_name"]).strip().lower()
        if row["product_name"].strip().lower() == candidate_name:
            raise HTTPException(status_code=409, detail="Product name already exists")


def to_csv_row(product_id: int, values: Dict[str, object]) -> CsvRow:
    """Serialize API values into the text-only shape required by csv.DictWriter."""
    row = {"product_id": str(product_id), **values}
    return {key: str(value) for key, value in row.items()}


ensure_csv()


@app.get("/products")
def list_products(category: Optional[str] = None, low_stock: Optional[bool] = None):
    """Filter products by category and/or whether stock is at or below reorder level."""
    result = []
    for row in read_rows():
        quantity = int(row["quantity"])
        reorder_level = int(row["reorder_level"])
        is_low = quantity <= reorder_level
        if category is not None and row["category"].lower() != category.lower():
            continue
        if low_stock is not None and is_low != low_stock:
            continue
        result.append(as_response(row))
    return result


@app.get("/products/{product_id}")
def get_product(product_id: int):
    """Get one product, or explain that the requested product does not exist."""
    found = find_row(read_rows(), product_id)
    if found is not None:
        return as_response(found[1])
    raise HTTPException(status_code=404, detail="Product not found")


@app.post("/products", status_code=201)
def create_product(payload: ProductCreate):
    """Add a product with a durable, unused product ID."""
    with write_lock:
        candidate = payload.model_dump()
        validate_unique_name(candidate)
        product_id = next_id()
        row = to_csv_row(product_id, candidate)
        rows = read_rows()
        rows.append(row)
        write_rows(rows)
        return as_response(row)


@app.put("/products/{product_id}")
def replace_product(product_id: int, payload: ProductPut):
    """Replace every editable product field supplied by the user."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, product_id)
        if found is None:
            raise HTTPException(status_code=404, detail="Product not found")
        index, _ = found
        candidate = payload.model_dump()
        validate_unique_name(candidate, product_id)
        rows[index] = to_csv_row(product_id, candidate)
        write_rows(rows)
        return as_response(rows[index])


@app.patch("/products/{product_id}")
def update_product(product_id: int, payload: ProductPatch):
    """Apply only the fields explicitly included in a partial update."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, product_id)
        if found is None:
            raise HTTPException(status_code=404, detail="Product not found")
        index, row = found
        candidate = as_response(row)
        changes = payload.model_dump(exclude_unset=True)
        candidate.update({key: value for key, value in changes.items() if value is not None})
        candidate.pop("product_id")
        validate_unique_name(candidate, product_id)
        rows[index] = to_csv_row(product_id, candidate)
        write_rows(rows)
        return as_response(rows[index])


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int):
    """Delete only out-of-stock products and return an empty 204 response."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, product_id)
        if found is None:
            raise HTTPException(status_code=404, detail="Product not found")
        _, row = found
        if int(row["quantity"]) != 0:
            raise HTTPException(status_code=409, detail="Cannot delete a product with stock remaining")
        remaining = [item for item in rows if int(item["product_id"]) != product_id]
        write_rows(remaining)
        return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/products/{product_id}/sell")
def sell_product(product_id: int, payload: QuantityRequest):
    """Reduce stock for a sale and report the sold quantity and total value."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, product_id)
        if found is None:
            raise HTTPException(status_code=404, detail="Product not found")
        index, row = found
        quantity = int(row["quantity"])
        if payload.quantity > quantity:
            raise HTTPException(status_code=409, detail="Insufficient stock")
        remaining = quantity - payload.quantity
        row["quantity"] = str(remaining)
        rows[index] = row
        write_rows(rows)
        unit_price = float(row["unit_price"])
        return {
            "product_id": product_id,
            "sold_quantity": payload.quantity,
            "remaining_quantity": remaining,
            "total_amount": round(payload.quantity * unit_price, 2),
        }


@app.post("/products/{product_id}/restock")
def restock_product(product_id: int, payload: QuantityRequest):
    """Increase stock by the requested quantity and report the new level."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, product_id)
        if found is None:
            raise HTTPException(status_code=404, detail="Product not found")
        index, row = found
        new_quantity = int(row["quantity"]) + payload.quantity
        row["quantity"] = str(new_quantity)
        rows[index] = row
        write_rows(rows)
        return {
            "product_id": product_id,
            "added_quantity": payload.quantity,
            "new_quantity": new_quantity,
        }
