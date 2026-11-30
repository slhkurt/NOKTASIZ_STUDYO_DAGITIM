from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl

class SmartLinkCreate(BaseModel):
    song_id: int
    slug: str | None = Field(default=None, min_length=3, max_length=64, pattern=r"^[a-z0-9-]+$")
    destinations: dict[str, HttpUrl] = Field(min_length=1, max_length=5)

class SmartLinkResponse(BaseModel):
    id: int
    song_id: int
    slug: str
    is_active: bool
    click_count: int
    public_url: str
    destinations: list[dict]
    created_at: datetime
