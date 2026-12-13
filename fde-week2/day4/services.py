"""Business rules for invoices."""

from typing import Any


def determine_approval(invoice: dict[str, Any]) -> str:
    """Return the approval category for an invoice."""

    vendor = invoice.get("vendor")
    if vendor is None or (isinstance(vendor, str) and not vendor.strip()):
        return "INVALID"

    amount = float(invoice["amount"])
    if amount > 100000:
        return "FINANCE_REVIEW"
    if amount >= 25000:
        return "MANAGER_REVIEW"
    return "STANDARD"


def find_invoice(
    invoices: list[dict[str, Any]], invoice_id: int
) -> dict[str, Any] | None:
    """Find an invoice by ID, or return None if it does not exist."""

    return next(
        (invoice for invoice in invoices if invoice["id"] == invoice_id),
        None,
    )
