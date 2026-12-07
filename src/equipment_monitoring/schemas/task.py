
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class TaskCreate(BaseModel):
    machine_id: str = Field(min_length=1, max_length=50)
    start_at: datetime
    stop_at: datetime
    interval_minutes: int = Field(gt=0)

    @field_validator("machine_id")
    @classmethod
    def normalize_machine_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Machine ID cannot be empty")

        return value

    @field_validator("start_at", "stop_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Datetime must include a timezone")

        return value

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.stop_at <= self.start_at:
            raise ValueError("stop_at must be later than start_at")

        return self


class TaskResponse(BaseModel):
    task_id: int = Field(validation_alias="id")
    machine_id: str
    status: str
    start_at: datetime
    stop_at: datetime
    interval_minutes: int
    last_processed_cursor: int

    model_config = ConfigDict(from_attributes=True)


class TaskExecutionResponse(BaseModel):
    execution_id: int = Field(validation_alias="id")
    task_id: int
    status: str
    started_at: datetime
    finished_at: datetime | None
    file_name: str | None
    start_cursor: int | None
    end_cursor: int | None
    records_downloaded: int = Field(
        validation_alias="downloaded_count"
    )
    matching_events_stored: int = Field(
        validation_alias="matched_count"
    )
    error_message: str | None

    model_config = ConfigDict(from_attributes=True)
