from datetime import datetime
from pydantic import BaseModel, ConfigDict


class EventResponse(BaseModel):
    id: int
    machine_id: str
    cursor: int
    timestamp: datetime
    event_code: str
    severity: str

    model_config = ConfigDict(from_attributes=True)


class PaginatedEventsResponse(BaseModel):
    total_count: int
    page: int
    page_size: int
    events: list[EventResponse]