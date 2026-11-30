from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class SongRoyaltySplitCreate(BaseModel):
    beneficiary_name: str = Field(min_length=1, max_length=160)
    role: Literal["composer", "lyricist", "producer", "performer", "featuring", "arranger", "remixer", "other"]
    share_bps: int = Field(gt=0, le=10000)


class SongRoyaltySplitResponse(BaseModel):
    id: int
    song_id: int
    beneficiary_name: str
    role: str
    share_bps: int
    share_percent: str
    model_config = ConfigDict(from_attributes=True)
