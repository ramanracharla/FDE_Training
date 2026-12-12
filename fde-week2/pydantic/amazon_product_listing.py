from typing import Optional

from pydantic import BaseModel, Field, ValidationError, field_validator


class AmazonProductListing(BaseModel):
    """Pydantic model for validating Amazon product listing data."""

    product_id: int = Field(gt=0)
    amount: int = Field(gt=0)
    quantity: int = Field(gt=0)
    review_count: Optional[int] = Field(default=None, ge=1, le=5)
    description: str

    @field_validator("description")
    @classmethod
    def description_must_not_be_empty(cls, value: str) -> str:
        """Trim the description and reject whitespace-only text."""
        value = value.strip()
        if not value:
            raise ValueError("description must not be empty")
        return value


def test_good_data() -> None:
    """Validate a complete record and a record with no review count."""

    complete_listing = AmazonProductListing(
        product_id=101,
        amount=2500,
        quantity=10,
        review_count=5,
        description="Wireless headphones",
    )
    assert complete_listing.review_count == 5

    # review_count is optional, so it can be omitted.
    listing_without_review = AmazonProductListing(
        product_id=102,
        amount=1200,
        quantity=3,
        description="USB charging cable",
    )
    assert listing_without_review.review_count is None

    print("GOOD DATA: valid and optional-review-count cases passed")


def test_bad_data() -> None:
    """Confirm zero, negative, out-of-range, and empty values are rejected."""

    bad_cases = {
        "negative product_id": {
            "product_id": -101,
            "amount": 2500,
            "quantity": 10,
            "description": "Wireless headphones",
        },
        "zero amount": {
            "product_id": 101,
            "amount": 0,
            "quantity": 10,
            "description": "Wireless headphones",
        },
        "negative quantity": {
            "product_id": 101,
            "amount": 2500,
            "quantity": -10,
            "description": "Wireless headphones",
        },
        "review_count below range": {
            "product_id": 101,
            "amount": 2500,
            "quantity": 10,
            "review_count": 0,
            "description": "Wireless headphones",
        },
        "review_count above range": {
            "product_id": 101,
            "amount": 2500,
            "quantity": 10,
            "review_count": 6,
            "description": "Wireless headphones",
        },
        "empty description": {
            "product_id": 101,
            "amount": 2500,
            "quantity": 10,
            "description": "   ",
        },
    }

    for label, data in bad_cases.items():
        try:
            AmazonProductListing(**data)
        except ValidationError as error:
            print(f"{label}: BAD DATA rejected")
        else:
            raise AssertionError(f"{label}: expected validation to fail")


if __name__ == "__main__":
    test_good_data()
    test_bad_data()
