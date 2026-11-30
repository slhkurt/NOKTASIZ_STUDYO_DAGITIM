from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class DistributionRequestCreate(BaseModel):
    artist_id: int
    song_id: int
    platform_codes: list[str] = Field(min_length=1, max_length=5)
    idempotency_key: str = Field(min_length=8, max_length=64)

class DistributionItemResponse(BaseModel):
    id: int
    platform_id: int
    status: str
    message: str
    external_release_id: str | None
    platform_url: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class DistributionRequestResponse(BaseModel):
    id: int
    artist_id: int
    song_id: int
    provider_id: int
    status: str
    mode: str
    is_demo: bool
    idempotency_key: str
    created_at: datetime
    items: list[DistributionItemResponse]
    model_config = ConfigDict(from_attributes=True)
