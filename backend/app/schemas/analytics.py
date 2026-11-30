from datetime import date, datetime
from pydantic import BaseModel, ConfigDict

class MetricImportJobResponse(BaseModel):
    id: int
    file_name: str
    status: str
    rows_total: int
    rows_imported: int
    errors: list
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class RevenueReportResponse(BaseModel):
    id: int
    platform_code: str
    platform_name: str
    period_start: date
    period_end: date
    status: str
    created_at: datetime
    royalty_calculation_id: int | None = None
    royalty_status: str | None = None
    commission_rate_bps: int | None = None

class RoyaltyCurrencySummary(BaseModel):
    currency: str
    streams: int
    gross_revenue: str
    commission_amount: str
    artist_share_amount: str

class RoyaltyCalculationSplitResponse(BaseModel):
    beneficiary_name: str
    role: str
    share_bps: int
    share_percent: str
    amount: str
    currency: str


class RoyaltyCalculationItemResponse(BaseModel):
    id: int
    song_id: int
    metric_date: date
    streams: int
    gross_revenue: str
    commission_amount: str
    artist_share_amount: str
    catalog_owner_amount: str
    currency: str
    splits: list[RoyaltyCalculationSplitResponse] = []

class RoyaltyCalculationResponse(BaseModel):
    id: int
    report_id: int
    platform_code: str
    platform_name: str
    period_start: date
    period_end: date
    commission_rate_bps: int
    status: str
    created_at: datetime
    totals_by_currency: list[RoyaltyCurrencySummary]
    items: list[RoyaltyCalculationItemResponse] = []
