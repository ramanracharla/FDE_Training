"""Load expenses.json into PostgreSQL."""

import json
from pathlib import Path
from typing import Any

try:
    from .database import get_connection
except ImportError:
    from database import get_connection


DATA_PATH = Path(__file__).resolve().parent / "data" / "expenses.json"


def seed_expenses() -> int:
    """Clear and reseed the expense table; return the number inserted."""

    with DATA_PATH.open("r", encoding="utf-8") as data_file:
        expenses: list[dict[str, Any]] = json.load(data_file)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY,
                    employee VARCHAR(100),
                    category VARCHAR(30) NOT NULL,
                    amount NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
                    status VARCHAR(30) NOT NULL DEFAULT 'PENDING'
                )
                """
            )
            cursor.execute("DELETE FROM expenses")
            cursor.executemany(
                """
                INSERT INTO expenses
                    (id, employee, category, amount, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (
                        expense["id"],
                        expense["employee"],
                        expense["category"],
                        expense["amount"],
                        expense["status"],
                    )
                    for expense in expenses
                ],
            )
    return len(expenses)


if __name__ == "__main__":
    print(f"Inserted {seed_expenses()} expenses")
