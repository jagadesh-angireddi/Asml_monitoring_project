
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class EventCodeCreate(BaseModel):
    event_code: str
    event_description: str
    severity: Literal["INFO", "WARNING", "CRITICAL"]

    @field_validator("event_code")
    @classmethod
    def normalize_event_code(cls, value):
        return value.strip().upper()

    @field_validator("severity", mode="before")
    @classmethod
    def normalize_severity(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class EventCodeResponse(BaseModel):
    id: int
    event_code: str
    event_description: str
    severity: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
