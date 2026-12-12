import json
from pathlib import Path
from typing import Any

from models import Address, Invoice


INVOICES_PATH = Path(__file__).with_name("invoices.json")


def _read_invoices() -> list[Invoice]:
    with INVOICES_PATH.open("r", encoding="utf-8") as invoices_file:
        data = json.load(invoices_file)
    if not isinstance(data, list):
        raise ValueError("invoices.json must contain a JSON array")
    return [Invoice.model_validate(record) for record in data]


def _validate_invoice_id(invoice_id: str) -> str:
    if not isinstance(invoice_id, str) or not invoice_id.strip():
        raise ValueError("invoice_id must be a non-empty string")
    return invoice_id.strip()


def get_address_by_invoice_id(invoice_id: str) -> Address:
    """Return the validated address for an existing invoice."""
    invoice_id = _validate_invoice_id(invoice_id)
    for invoice in _read_invoices():
        if invoice.invoice_id == invoice_id:
            return invoice.address
    raise LookupError(f"invoice {invoice_id!r} was not found")


def create_invoice(invoice: Invoice | dict[str, Any]) -> Invoice:
    """Validate and persist a new invoice, rejecting duplicate invoice IDs."""
    validated_invoice = Invoice.model_validate(invoice)
    invoices = _read_invoices()
    if any(existing.invoice_id == validated_invoice.invoice_id for existing in invoices):
        raise ValueError(f"invoice {validated_invoice.invoice_id!r} already exists")

    invoices.append(validated_invoice)
    with INVOICES_PATH.open("w", encoding="utf-8") as invoices_file:
        json.dump(
            [record.model_dump(mode="json") for record in invoices],
            invoices_file,
            indent=2,
        )
        invoices_file.write("\n")
    return validated_invoice
