from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

class LineItem(BaseModel):
    description: str = Field(min_length=1)
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)
    amount: float = Field(ge=0, description="quantity x unit_price for this line")

class Invoice(BaseModel):
    vendor_name: str = Field(min_length=1)
    invoice_number: str | None = None
    invoice_date: date | None = Field(None, description="ISO format YYYY-MM-DD")
    currency: str = Field("INR", description="3-letter code, e.g. INR, USD")
    line_items: list[LineItem] = Field(min_length=1)
    subtotal: float | None = None
    tax_amount: float = Field(0, ge=0)
    total: float = Field(gt=0)

    @field_validator("currency")
    @classmethod
    def currency_must_be_3_letters(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) != 3 or not v.isalpha():
            raise ValueError("currency must be a 3-letter code like INR or USD")
        return v

    @model_validator(mode="after")
    def totals_must_add_up(self):
        # This error message is fed back to the LLM on retry.
        items_sum = round(sum(i.amount for i in self.line_items), 2)
        expected = round(items_sum + self.tax_amount, 2)
        tolerance = max(1.0, 0.01 * self.total)  # allow rounding differences
        if abs(expected - self.total) > tolerance:
            raise ValueError(
                f"Total mismatch: line items sum to {items_sum}, "
                f"tax is {self.tax_amount}, so expected total ~{expected}, "
                f"but total is {self.total}."
            )
        return self


class ExtractionResult(BaseModel):
    status: Literal["ok", "needs_review"]
    invoice: Invoice | None = None
    errors: list[str] = []
    attempts: int = 1