"""FastAPI routes for the expense claims API."""

from fastapi import FastAPI, HTTPException, Query

try:
    from .models import Expense
    from .repository import (
        add_expense,
        delete_expense,
        get_all_expenses,
        get_expense,
        update_expense,
    )
    from .service import summarize, with_approval
except ImportError:
    from models import Expense
    from repository import (
        add_expense,
        delete_expense,
        get_all_expenses,
        get_expense,
        update_expense,
    )
    from service import summarize, with_approval


app = FastAPI(title="Expense Claims API")


@app.get("/expenses")
def get_expenses(
    approval: str | None = Query(
        default=None,
        description="Optional approval filter",
    ),
) -> list[dict]:
    """Return all expenses, optionally filtered by approval category."""

    expenses = [with_approval(expense) for expense in get_all_expenses()]
    if approval is not None:
        expenses = [
            expense
            for expense in expenses
            if expense["approval"] == approval
        ]
    return expenses


@app.get("/expenses/{expense_id}")
def get_one_expense(expense_id: int) -> dict:
    """Return one expense with its approval, or 404 if missing."""

    expense = get_expense(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return with_approval(expense)


@app.post("/expenses")
def post_expense(expense: Expense) -> dict:
    """Create a new expense; reject an ID that already exists."""

    created = add_expense(expense.model_dump())
    if created is None:
        raise HTTPException(status_code=400, detail="Expense ID already exists")
    return with_approval(created)


@app.put("/expenses/{expense_id}")
def put_expense(expense_id: int, expense: Expense) -> dict:
    """Update an existing expense and return it with its approval."""

    if expense.id != expense_id:
        raise HTTPException(
            status_code=400,
            detail="Expense ID in the body must match the URL",
        )

    updated = update_expense(expense_id, expense.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return with_approval(updated)


@app.delete("/expenses/{expense_id}")
def remove_expense(expense_id: int) -> dict:
    """Delete an expense, or 404 if it does not exist."""

    if not delete_expense(expense_id):
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"deleted": expense_id}


@app.get("/summary")
def get_summary() -> dict:
    """Return totals calculated by the business service."""

    return summarize(get_all_expenses())
