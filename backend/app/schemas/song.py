from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class SongCreate(BaseModel):
    artist_id: int
    title: str = Field(min_length=1, max_length=200)
    alternate_title: str | None = Field(default=None, max_length=200)
    album_id: int | None = None
    release_type: Literal["single", "ep", "album"] = "single"
    genre: str | None = Field(default=None, max_length=80)
    subgenre: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=10)
    recording_language: str | None = Field(default=None, max_length=10)
    lyrics: str | None = Field(default=None, max_length=20000)
    release_date: date | None = None
    release_timezone: str | None = Field(default=None, max_length=64)
    original_release_date: date | None = None
    composer: str | None = Field(default=None, max_length=160)
    lyricist: str | None = Field(default=None, max_length=160)
    producer: str | None = Field(default=None, max_length=160)
    label: str | None = Field(default=None, max_length=160)
    copyright_owner: str | None = Field(default=None, max_length=160)
    phonogram_copyright: str | None = Field(default=None, max_length=160)
    copyright_notice: str | None = Field(default=None, max_length=160)
    version: str | None = Field(default=None, max_length=80)
    explicit: bool = False
    notes: str | None = Field(default=None, max_length=5000)
    isrc: str | None = Field(default=None, pattern=r"^[A-Z]{2}[A-Z0-9]{3}[0-9]{7}$")

class SongUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    alternate_title: str | None = Field(default=None, max_length=200)
    album_id: int | None = None
    release_type: Literal["single", "ep", "album"] | None = None
    genre: str | None = Field(default=None, max_length=80)
    subgenre: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=10)
    recording_language: str | None = Field(default=None, max_length=10)
    lyrics: str | None = Field(default=None, max_length=20000)
    release_date: date | None = None
    release_timezone: str | None = Field(default=None, max_length=64)
    original_release_date: date | None = None
    composer: str | None = Field(default=None, max_length=160)
    lyricist: str | None = Field(default=None, max_length=160)
    producer: str | None = Field(default=None, max_length=160)
    label: str | None = Field(default=None, max_length=160)
    copyright_owner: str | None = Field(default=None, max_length=160)
    phonogram_copyright: str | None = Field(default=None, max_length=160)
    copyright_notice: str | None = Field(default=None, max_length=160)
    version: str | None = Field(default=None, max_length=80)
    explicit: bool | None = None
    notes: str | None = Field(default=None, max_length=5000)

class SongResponse(BaseModel):
    id: int
    artist_id: int
    album_id: int | None
    title: str
    alternate_title: str | None
    release_type: str
    genre: str | None
    subgenre: str | None
    language: str | None
    recording_language: str | None
    lyrics: str | None
    release_date: date | None
    release_timezone: str | None
    original_release_date: date | None
    composer: str | None
    lyricist: str | None
    producer: str | None
    label: str | None
    copyright_owner: str | None
    phonogram_copyright: str | None
    copyright_notice: str | None
    version: str | None
    explicit: bool
    status: str
    isrc: str | None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AlbumCreate(BaseModel):
    artist_id: int
    title: str = Field(min_length=1, max_length=200)
    release_type: Literal["ep", "album"] = "album"
    release_date: date | None = None
    label: str | None = Field(default=None, max_length=160)
    copyright_owner: str | None = Field(default=None, max_length=160)
    upc: str | None = Field(default=None, pattern=r"^[0-9]{12,13}$")

class AlbumResponse(BaseModel):
    id: int
    artist_id: int
    title: str
    release_type: str
    upc: str | None
    release_date: date | None
    label: str | None
    copyright_owner: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ContributorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    role: Literal["composer", "lyricist", "producer", "performer", "featuring", "arranger", "remixer"]
    sort_order: int = Field(default=0, ge=0, le=1000)

class ContributorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    role: Literal["composer", "lyricist", "producer", "performer", "featuring", "arranger", "remixer"] | None = None
    sort_order: int | None = Field(default=None, ge=0, le=1000)


class ContributorResponse(BaseModel):
    id: int
    song_id: int
    name: str
    role: str
    sort_order: int
    model_config = ConfigDict(from_attributes=True)

class RightsAcceptance(BaseModel):
    owner_confirmation: Literal[True]
    distribution_permission: Literal[True]
    samples_cleared: Literal[True]
    beats_licensed: Literal[True]
    contract_version: str = Field(min_length=1, max_length=32)

class RightsResponse(BaseModel):
    song_id: int
    owner_confirmation: bool
    distribution_permission: bool
    samples_cleared: bool
    beats_licensed: bool
    contract_version: str
    accepted_at: datetime
    model_config = ConfigDict(from_attributes=True)
