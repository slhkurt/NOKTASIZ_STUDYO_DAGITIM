from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

class CommissionRuleCreate(BaseModel):
    rate: Decimal = Field(ge=Decimal("0"), le=Decimal("1"))
    effective_from: date
    effective_to: date | None = None

class StatementCreate(BaseModel):
    user_id: int
    artist_id: int
    period_start: date
    period_end: date
    currency: str = Field(min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    partner_deductions: Decimal = Field(ge=Decimal("0"))
    taxes: Decimal = Field(ge=Decimal("0"))

class BankAccountCreate(BaseModel):
    account_holder: str = Field(min_length=2, max_length=160)
    bank_name: str | None = Field(default=None, max_length=120)
    iban: str = Field(min_length=15, max_length=34)

class PayoutRequestCreate(BaseModel):
    artist_id: int
    bank_account_id: int
    amount: Decimal = Field(gt=Decimal("0"))
    currency: str = Field(min_length=3, max_length=3, pattern="^[A-Z]{3}$")

class PayoutReject(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)

class PayoutMarkPaid(BaseModel):
    external_reference: str = Field(min_length=3, max_length=160)
    receipt_url: HttpUrl | None = None

class RoyaltyStatementResponse(BaseModel):
    id: int
    artist_id: int
    period_start: date
    period_end: date
    currency: str
    gross_revenue: Decimal
    partner_deductions: Decimal
    taxes: Decimal
    distributable_net: Decimal
    commission_rate: Decimal
    commission_amount: Decimal
    artist_share: Decimal
    status: str
    created_at: datetime
    approved_at: datetime | None
    model_config = ConfigDict(from_attributes=True)

class PayoutRequestResponse(BaseModel):
    id: int
    artist_id: int
    bank_account_id: int
    amount: Decimal
    currency: str
    status: str
    rejection_reason: str | None
    requested_at: datetime
    reviewed_at: datetime | None
    model_config = ConfigDict(from_attributes=True)
