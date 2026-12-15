"""Business rules and summaries for expense claims."""

from typing import Any


def determine_approval(expense: dict[str, Any]) -> str:
    """Apply the approval rules in priority order."""

    employee = expense.get("employee")
    if employee is None or (isinstance(employee, str) and not employee.strip()):
        return "INVALID"

    amount = float(expense["amount"])
    if amount > 50000:
        return "FINANCE_REVIEW"
    if amount >= 10000:
        return "MANAGER_REVIEW"
    if expense.get("category") == "EQUIPMENT" and amount >= 5000:
        return "MANAGER_REVIEW"
    return "AUTO_APPROVE"


def with_approval(expense: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of an expense with its approval category."""

    return {**expense, "approval": determine_approval(expense)}


def summarize(expenses: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculate claim totals and approval/category totals."""

    by_approval = {
        "AUTO_APPROVE": 0,
        "MANAGER_REVIEW": 0,
        "FINANCE_REVIEW": 0,
        "INVALID": 0,
    }
    by_category: dict[str, float] = {}
    total_amount = 0.0

    for expense in expenses:
        amount = float(expense["amount"])
        total_amount += amount
        approval = determine_approval(expense)
        by_approval[approval] += 1

        category = expense["category"]
        by_category[category] = round(by_category.get(category, 0.0) + amount, 2)

    return {
        "total_claims": len(expenses),
        "total_amount": round(total_amount, 2),
        "by_approval": by_approval,
        "by_category": by_category,
    }
