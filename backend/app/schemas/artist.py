from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class ArtistCreate(BaseModel):
    stage_name: str = Field(min_length=1, max_length=120)
    biography: str | None = Field(default=None, max_length=5000)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    language: str | None = Field(default=None, max_length=10)
    genre: str | None = Field(default=None, max_length=80)

class ArtistUpdate(BaseModel):
    stage_name: str | None = Field(default=None, min_length=1, max_length=120)
    biography: str | None = Field(default=None, max_length=5000)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    language: str | None = Field(default=None, max_length=10)
    genre: str | None = Field(default=None, max_length=80)

class ArtistResponse(BaseModel):
    id: int
    user_id: int
    stage_name: str
    biography: str | None
    country: str | None
    language: str | None
    genre: str | None
    image_url: str | None = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
