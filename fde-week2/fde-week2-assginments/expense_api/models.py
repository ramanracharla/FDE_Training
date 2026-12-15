"""Pydantic request models for expense claims."""

from typing import Literal

from pydantic import BaseModel, Field


Category = Literal["TRAVEL", "MEALS", "EQUIPMENT", "TRAINING"]


class Expense(BaseModel):
    """A valid expense claim sent to the API."""

    id: int
    employee: str | None = None
    category: Category
    amount: float = Field(gt=0)
    status: str = "PENDING"
