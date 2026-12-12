"""Pydantic models for data received by the Invoice API."""

from typing import Optional
from pydantic import BaseModel, Field


class Invoice(BaseModel):
    """The required shape of an invoice sent in a POST request."""

    id: int
    vendor: Optional[str] = None
    amount: float = Field(gt=0)  # Validation happens before the request reaches the API.
    status: str = "PENDING"
