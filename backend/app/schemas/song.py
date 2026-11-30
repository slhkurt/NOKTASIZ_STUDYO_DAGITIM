from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class SongCreate(BaseModel):
    artist_id: int
    title: str = Field(min_length=1, max_length=200)
    release_type: Literal["single", "ep", "album"] = "single"
    genre: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=10)
    release_date: date | None = None
    explicit: bool = False
    notes: str | None = Field(default=None, max_length=5000)

class SongUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    release_type: Literal["single", "ep", "album"] | None = None
    genre: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=10)
    release_date: date | None = None
    explicit: bool | None = None
    notes: str | None = Field(default=None, max_length=5000)

class SongResponse(BaseModel):
    id: int
    artist_id: int
    title: str
    release_type: str
    genre: str | None
    language: str | None
    release_date: date | None
    explicit: bool
    status: str
    isrc: str | None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
