"""FastAPI entry point for the Invoice API.

The waiter validates HTTP requests and delegates:
- storage to repository.py
- approval rules to service.py
- request/response shape to models.py
"""

from typing import Any

from fastapi import FastAPI, HTTPException, Query

try:
    from .models import Invoice
    from .repository import load_invoices, save_invoices
    from .service import determine_approval, find_invoice
except ImportError:
    from models import Invoice
    from repository import load_invoices, save_invoices
    from service import determine_approval, find_invoice


app = FastAPI(title="Invoice Approval API")


def add_approval(invoice: dict[str, Any]) -> dict[str, Any]:
    """Copy an invoice and add the calculated approval field."""

    return {**invoice, "approval": determine_approval(invoice)}


@app.get("/invoices")
def get_invoices(
    approval: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    # Load JSON data, then let the chef calculate approval for every row.
    invoices = [add_approval(invoice) for invoice in load_invoices()]
    if approval is not None:
        return [invoice for invoice in invoices if invoice["approval"] == approval]
    return invoices


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int) -> dict[str, Any]:
    invoice = find_invoice(load_invoices(), invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return add_approval(invoice)


@app.post("/invoices")
def create_invoice(invoice: Invoice) -> dict[str, Any]:
    invoices = load_invoices()
    # A duplicate ID is a bad request, while Pydantic handles malformed bodies.
    if find_invoice(invoices, invoice.id) is not None:
        raise HTTPException(status_code=400, detail="Invoice ID already exists")

    invoice_data = invoice.model_dump()
    invoices.append(invoice_data)
    save_invoices(invoices)
    return add_approval(invoice_data)


@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int) -> dict[str, Any]:
    invoices = load_invoices()
    invoice = find_invoice(invoices, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # Remove the matching dictionary and save the complete updated list.
    invoices.remove(invoice)
    save_invoices(invoices)
    return add_approval(invoice)


@app.get("/summary")
def get_summary() -> dict[str, int]:
    """Count invoices in each approval category."""

    summary = {
        "INVALID": 0,
        "STANDARD": 0,
        "MANAGER_REVIEW": 0,
        "FINANCE_REVIEW": 0,
    }
    for invoice in load_invoices():
        approval = determine_approval(invoice)
        summary[approval] += 1
    return summary
