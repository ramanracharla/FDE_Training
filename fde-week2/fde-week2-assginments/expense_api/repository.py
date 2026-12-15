"""Database access functions for expenses."""

from typing import Any, Mapping

try:
    from .database import get_connection
except ImportError:
    from database import get_connection


ExpenseRecord = dict[str, Any]


def _expense_from_row(row: Mapping[str, Any]) -> ExpenseRecord:
    """Convert a database row into an API-friendly dictionary."""

    return {
        "id": row["id"],
        "employee": row["employee"],
        "category": row["category"],
        "amount": float(row["amount"]),
        "status": row["status"],
    }


def get_all_expenses() -> list[ExpenseRecord]:
    """Return every expense ordered by ID."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, employee, category, amount, status
                FROM expenses
                ORDER BY id
                """
            )
            return [_expense_from_row(row) for row in cursor.fetchall()]


def get_expense(expense_id: int) -> ExpenseRecord | None:
    """Return one expense, or None when its ID does not exist."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, employee, category, amount, status
                FROM expenses
                WHERE id = %s
                """,
                (expense_id,),
            )
            row = cursor.fetchone()
            return _expense_from_row(row) if row is not None else None


def add_expense(expense: ExpenseRecord) -> ExpenseRecord | None:
    """Insert an expense, returning None when the ID is already used."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO expenses
                    (id, employee, category, amount, status)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                RETURNING id, employee, category, amount, status
                """,
                (
                    expense["id"],
                    expense["employee"],
                    expense["category"],
                    expense["amount"],
                    expense["status"],
                ),
            )
            row = cursor.fetchone()
            return _expense_from_row(row) if row is not None else None


def update_expense(
    expense_id: int, expense: ExpenseRecord
) -> ExpenseRecord | None:
    """Replace an existing expense, or return None when it is missing."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE expenses
                SET employee = %s,
                    category = %s,
                    amount = %s,
                    status = %s
                WHERE id = %s
                RETURNING id, employee, category, amount, status
                """,
                (
                    expense["employee"],
                    expense["category"],
                    expense["amount"],
                    expense["status"],
                    expense_id,
                ),
            )
            row = cursor.fetchone()
            return _expense_from_row(row) if row is not None else None


def delete_expense(expense_id: int) -> bool:
    """Delete an expense and report whether a row was removed."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM expenses WHERE id = %s",
                (expense_id,),
            )
            return cursor.rowcount > 0
