from datetime import date, datetime
from pydantic import BaseModel, ConfigDict

class MetricImportJobResponse(BaseModel):
    id: int
    file_name: str
    status: str
    rows_total: int
    rows_imported: int
    errors: list
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
