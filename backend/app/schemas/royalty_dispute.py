from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class RoyaltyDisputeCreate(BaseModel):
    split_id: int | None = Field(default=None, gt=0)
    subject: str = Field(min_length=4, max_length=160)
    description: str = Field(min_length=10, max_length=5000)


class RoyaltyDisputeMessage(BaseModel):
    message: str = Field(min_length=2, max_length=5000)


class RoyaltyDisputeResolve(BaseModel):
    resolution: str = Field(min_length=10, max_length=5000)


class RoyaltyDisputeEventResponse(BaseModel):
    id: int
    actor_id: int
    event_type: str
    message: str | None
    created_at: str
    model_config = ConfigDict(from_attributes=True)


class RoyaltyDisputeResponse(BaseModel):
    id: int
    song_id: int
    split_id: int | None
    opened_by: int
    respondent_id: int | None
    subject: str
    description: str
    status: Literal["open", "responded", "resolved", "withdrawn"]
    resolution: str | None
    created_at: str
    updated_at: str
    resolved_at: str | None
