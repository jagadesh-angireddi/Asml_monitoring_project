
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventCodeCreate(BaseModel):
    event_code: str = Field(min_length=1, max_length=100)
    event_description: str | None = Field(
        default=None,
        max_length=500,
    )
    severity: Literal["INFO", "WARNING", "CRITICAL"] = "INFO"

    @field_validator("event_code")
    @classmethod
    def normalize_event_code(cls, value: str) -> str:
        value = value.strip().upper()

        if not value:
            raise ValueError("Event code cannot be empty")

        return value

    @field_validator("severity", mode="before")
    @classmethod
    def normalize_severity(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class EventCodeResponse(BaseModel):
    id: int
    event_code: str
    event_description: str | None
    severity: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
