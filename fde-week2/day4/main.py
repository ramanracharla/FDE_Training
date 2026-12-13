"""FastAPI routes for creating, reading, updating, and deleting invoices."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException

try:
    from .database import initialize_database
    from .models import Invoice
    from .repository import (
        create_invoice as insert_invoice,
        delete_invoice as remove_invoice,
        get_invoice as fetch_invoice,
        load_invoices,
        update_invoice as replace_invoice,
    )
    from .services import determine_approval
except ImportError:
    from database import initialize_database
    from models import Invoice
    from repository import (
        create_invoice as insert_invoice,
        delete_invoice as remove_invoice,
        get_invoice as fetch_invoice,
        load_invoices,
        update_invoice as replace_invoice,
    )
    from services import determine_approval


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    initialize_database()
    yield


app = FastAPI(title="Day 4 Invoice API", lifespan=lifespan)


def with_approval(invoice: dict[str, Any]) -> dict[str, Any]:
    """Return an invoice with its calculated approval category."""

    return {**invoice, "approval": determine_approval(invoice)}


@app.get("/invoices")
def get_invoices() -> list[dict[str, Any]]:
    """Return all invoices with their approval categories."""

    return [with_approval(invoice) for invoice in load_invoices()]


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int) -> dict[str, Any]:
    """Return one invoice, or 404 if it does not exist."""

    invoice = fetch_invoice(invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return with_approval(invoice)


@app.post("/invoices")
def create_invoice(invoice: Invoice) -> dict[str, Any]:
    """Add an invoice and persist it to PostgreSQL."""

    invoice_data = invoice.model_dump()
    created_invoice = insert_invoice(invoice_data)
    if created_invoice is None:
        raise HTTPException(status_code=400, detail="Invoice ID already exists")

    return with_approval(created_invoice)


@app.put("/invoices/{invoice_id}")
def update_invoice(invoice_id: int, invoice: Invoice) -> dict[str, Any]:
    """Replace an existing invoice and persist the updated record."""

    if invoice.id != invoice_id:
        raise HTTPException(
            status_code=400,
            detail="Invoice ID in the body must match the URL",
        )

    updated_invoice = replace_invoice(invoice_id, invoice.model_dump())
    if updated_invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return with_approval(updated_invoice)


@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int) -> dict[str, Any]:
    """Remove an invoice from PostgreSQL."""

    invoice = remove_invoice(invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return with_approval(invoice)
