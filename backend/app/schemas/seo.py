from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class SeoGenerateRequest(BaseModel):
    song_id: int
    language: str = Field(default="tr", pattern="^(tr|en)$")

class PromotionalContentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

class PromotionalContentResponse(BaseModel):
    id: int
    song_id: int
    seo_plan_id: int
    channel: str
    content_type: str
    body: str
    generation_mode: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
