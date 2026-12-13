"""Database operations for Day 4 invoices."""

from typing import Any, Mapping

from psycopg.rows import dict_row

try:
    from .database import get_connection
except ImportError:
    from database import get_connection

InvoiceRecord = dict[str, Any]


def _invoice_from_row(row: Mapping[str, Any]) -> InvoiceRecord:
    return {
        "id": row["id"],
        "vendor": row["vendor"],
        "amount": float(row["amount"]),
        "status": row["status"],
    }


def load_invoices() -> list[InvoiceRecord]:
    """Return all invoices ordered by ID."""

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT id, vendor, amount, status
                FROM fde_week2_day4.invoices
                ORDER BY id;
                """
            )
            return [_invoice_from_row(row) for row in cur.fetchall()]


def get_invoice(invoice_id: int) -> InvoiceRecord | None:
    """Return an invoice by ID, or None if it does not exist."""

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT id, vendor, amount, status
                FROM fde_week2_day4.invoices
                WHERE id = %s;
                """,
                (invoice_id,),
            )
            row = cur.fetchone()
            return _invoice_from_row(row) if row is not None else None


def create_invoice(invoice: InvoiceRecord) -> InvoiceRecord | None:
    """Insert an invoice; return None if its ID already exists."""

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                INSERT INTO fde_week2_day4.invoices (id, vendor, amount, status)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                RETURNING id, vendor, amount, status;
                """,
                (
                    invoice["id"],
                    invoice["vendor"],
                    invoice["amount"],
                    invoice["status"],
                ),
            )
            row = cur.fetchone()
            return _invoice_from_row(row) if row is not None else None


def update_invoice(
    invoice_id: int, invoice: InvoiceRecord
) -> InvoiceRecord | None:
    """Replace an existing invoice; return None if it does not exist."""

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                UPDATE fde_week2_day4.invoices
                SET vendor = %s, amount = %s, status = %s
                WHERE id = %s
                RETURNING id, vendor, amount, status;
                """,
                (
                    invoice["vendor"],
                    invoice["amount"],
                    invoice["status"],
                    invoice_id,
                ),
            )
            row = cur.fetchone()
            return _invoice_from_row(row) if row is not None else None


def delete_invoice(invoice_id: int) -> InvoiceRecord | None:
    """Delete an invoice and return it, or None if it does not exist."""

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                DELETE FROM fde_week2_day4.invoices
                WHERE id = %s
                RETURNING id, vendor, amount, status;
                """,
                (invoice_id,),
            )
            row = cur.fetchone()
            return _invoice_from_row(row) if row is not None else None
