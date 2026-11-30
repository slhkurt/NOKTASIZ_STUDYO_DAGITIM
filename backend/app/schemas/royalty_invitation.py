from pydantic import BaseModel, EmailStr, Field
from typing import Literal


class RoyaltyInvitationCreate(BaseModel):
    invited_email: EmailStr
    beneficiary_name: str = Field(min_length=1, max_length=160)
    role: Literal["composer", "lyricist", "producer", "performer", "featuring", "arranger", "remixer", "other"]
    share_bps: int = Field(gt=0, le=10000)


class RoyaltyInvitationRespond(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    decision: Literal["accept", "reject"]
