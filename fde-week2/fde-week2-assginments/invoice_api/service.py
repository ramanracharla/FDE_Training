"""Business rules for invoices.

This file contains only business logic. It does not read files or use FastAPI.
"""

from typing import Any


FINANCE_REVIEW_LIMIT = 100000
MANAGER_REVIEW_LIMIT = 25000


def determine_approval(invoice: dict[str, Any]) -> str:
    """Return the approval category for one invoice."""

    # Check missing vendors first because an invalid vendor takes priority.
    vendor = invoice.get("vendor")
    if vendor is None or (isinstance(vendor, str) and not vendor.strip()):
        return "INVALID"

    amount = float(invoice["amount"])
    if amount > FINANCE_REVIEW_LIMIT:
        return "FINANCE_REVIEW"
    if amount >= MANAGER_REVIEW_LIMIT:
        return "MANAGER_REVIEW"
    return "STANDARD"


def find_invoice(
    invoices: list[dict[str, Any]], invoice_id: int
) -> dict[str, Any] | None:
    """Find an invoice by ID, or return None when it does not exist."""

    for invoice in invoices:
        if invoice["id"] == invoice_id:
            return invoice
    return None
