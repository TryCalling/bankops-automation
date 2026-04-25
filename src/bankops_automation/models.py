from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_serializer, field_validator

ProcessingStatus = Literal["validated", "processed", "rejected", "skipped_duplicate"]


class TransactionRecord(BaseModel):
    transaction_id: str = Field(min_length=1)
    account_no: str = Field(min_length=4)
    amount: Decimal
    currency: str = Field(min_length=3, max_length=3)
    transaction_date: date
    status: Literal["SUCCESS", "FAILED", "PENDING"]

    @field_validator("transaction_id", "account_no")
    @classmethod
    def strip_strings(cls, value: str) -> str:
        return value.strip()

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: Decimal) -> Decimal:
        if value <= 0:
            raise ValueError("amount must be greater than zero")
        return value


class ProcessingSummary(BaseModel):
    source_file: str
    checksum: str
    status: ProcessingStatus
    processed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    row_count: int = 0
    success_count: int = 0
    failed_count: int = 0
    pending_count: int = 0
    total_amount: Decimal = Decimal("0")
    manifest_path: str | None = None
    destination_path: str | None = None
    errors: list[str] = Field(default_factory=list)

    @field_serializer("processed_at")
    def serialize_processed_at(self, value: datetime) -> str:
        return value.isoformat()

    @field_serializer("total_amount")
    def serialize_total_amount(self, value: Decimal) -> str:
        return str(value)
