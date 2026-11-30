from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

class ArtistProfileCreate(BaseModel):
    artist_id: int
    platform_code: str = Field(min_length=2, max_length=32)
    profile_url: HttpUrl
    platform_artist_id: str | None = Field(default=None, max_length=160)

class ArtistProfileUpdate(BaseModel):
    profile_url: HttpUrl | None = None
    platform_artist_id: str | None = Field(default=None, max_length=160)

class ArtistProfileResponse(BaseModel):
    id: int
    artist_id: int
    platform_id: int
    profile_url: str
    platform_artist_id: str | None
    verification_status: str
    last_updated: datetime
    created_at: datetime
    platform_code: str
    platform_name: str

class VerificationCreate(BaseModel):
    official_process_reference: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)

class VerificationResponse(BaseModel):
    id: int
    profile_id: int
    status: str
    request_reference: str | None
    notes: str | None
    requested_at: datetime
    reviewed_at: datetime | None
    model_config = ConfigDict(from_attributes=True)
