"""PostgreSQL connection and Day 4 invoice table initialization."""

import json
import os
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parent.parent / "db" / ".env")

INVOICES_TABLE = "fde_week2_day4.invoices"
INITIAL_DATA_PATH = Path(__file__).resolve().parent / "data" / "invoices.json"


def get_connection() -> psycopg.Connection[Any]:
    """Open a PostgreSQL connection using the fde-week2/db/.env settings."""

    setting_names = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [name for name in setting_names if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            f"Missing database configuration: {', '.join(missing)}"
        )

    try:
        port = int(os.environ["DB_PORT"])
    except ValueError as error:
        raise RuntimeError("DB_PORT must be an integer") from error

    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=port,
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def _load_initial_invoices() -> list[dict[str, Any]]:
    if not INITIAL_DATA_PATH.exists():
        return []

    with INITIAL_DATA_PATH.open("r", encoding="utf-8") as data_file:
        invoices = json.load(data_file)

    if not isinstance(invoices, list) or not all(
        isinstance(invoice, dict) for invoice in invoices
    ):
        raise ValueError("Day 4 invoices.json must contain an array of invoice objects")
    return invoices


def initialize_database() -> None:
    """Create the Day 4 table and import JSON data only when creating it."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS fde_week2_day4;")
            cur.execute("SELECT to_regclass(%s)", (INVOICES_TABLE,))
            is_new_table = cur.fetchone()[0] is None

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS fde_week2_day4.invoices (
                    id INTEGER PRIMARY KEY,
                    vendor TEXT,
                    amount NUMERIC NOT NULL CHECK (amount > 0),
                    status TEXT NOT NULL DEFAULT 'PENDING'
                );
                """
            )

            if is_new_table:
                invoices = _load_initial_invoices()
                cur.executemany(
                    """
                    INSERT INTO fde_week2_day4.invoices
                        (id, vendor, amount, status)
                    VALUES (%s, %s, %s, %s);
                    """,
                    [
                        (
                            invoice["id"],
                            invoice.get("vendor"),
                            invoice["amount"],
                            invoice.get("status", "PENDING"),
                        )
                        for invoice in invoices
                    ],
                )
