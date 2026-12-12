from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, ConfigDict, field_validator


class Address(BaseModel):
    model_config = ConfigDict(extra="forbid")

    street: str
    city: str
    state: str
    zip: str

    @field_validator("street", "city", "state", "zip")
    @classmethod
    def values_must_not_be_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("address fields must not be empty")
        return value


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_id: str
    vendor_name: str
    amount: str
    status: str
    address: Address

    @field_validator("invoice_id", "vendor_name", "status")
    @classmethod
    def required_text_must_not_be_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value must not be empty")
        return value

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, value: str) -> str:
        value = value.strip()
        try:
            parsed_amount = Decimal(value)
        except InvalidOperation as error:
            raise ValueError("amount must be a positive number") from error
        if not parsed_amount.is_finite() or parsed_amount <= 0:
            raise ValueError("amount must be a positive number")
        return value
