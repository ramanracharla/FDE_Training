"""JSON file storage for invoices.

This is the only layer that reads or writes the invoices JSON file.
"""

import json
from pathlib import Path
from typing import Any


INVOICES_PATH = Path(__file__).resolve().parent / "data" / "invoices.json"


def load_invoices() -> list[dict[str, Any]]:
    """Load all invoices, or return an empty list when the file is missing."""

    if not INVOICES_PATH.exists():
        return []

    with INVOICES_PATH.open("r", encoding="utf-8") as invoices_file:
        data = json.load(invoices_file)

    if not isinstance(data, list):
        raise ValueError("invoices.json must contain a JSON array")
    return data


def save_invoices(invoices: list[dict[str, Any]]) -> None:
    """Save the complete invoice list as formatted JSON."""

    INVOICES_PATH.parent.mkdir(parents=True, exist_ok=True)
    with INVOICES_PATH.open("w", encoding="utf-8") as invoices_file:
        json.dump(invoices, invoices_file, indent=2)
