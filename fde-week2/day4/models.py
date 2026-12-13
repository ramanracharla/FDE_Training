"""Pydantic models for invoice API requests."""

from typing import Optional

from pydantic import BaseModel, Field


class Invoice(BaseModel):
    """Invoice payload accepted when creating or replacing an invoice."""

    id: int
    vendor: Optional[str] = None
    amount: float = Field(gt=0)
    status: str = "PENDING"
