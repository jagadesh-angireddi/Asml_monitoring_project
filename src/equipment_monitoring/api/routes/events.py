
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from equipment_monitoring.db.dependencies import get_db
from equipment_monitoring.models.event import Event
from equipment_monitoring.schemas.event import PaginatedEventsResponse


router = APIRouter(
    prefix="/v1/events",
    tags=["Events"],
)


@router.get("", response_model=PaginatedEventsResponse)
def get_events(
    machine_id: str | None = None,
    event_code: str | None = None,
    severity: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    # Validate timestamp timezone information
    if start_time and start_time.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail="start_time must include a timezone",
        )

    if end_time and end_time.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail="end_time must include a timezone",
        )

    # Validate timestamp range
    if start_time and end_time and start_time > end_time:
        raise HTTPException(
            status_code=422,
            detail="start_time cannot be later than end_time",
        )

    # Build filters dynamically
    filters = []

    if machine_id:
        filters.append(Event.machine_id == machine_id.strip())

    if event_code:
        filters.append(
            Event.event_code == event_code.strip().upper()
        )

    if severity:
        severity = severity.strip().upper()

        if severity not in ["INFO", "WARNING", "CRITICAL"]:
            raise HTTPException(
                status_code=422,
                detail="Invalid severity. Use INFO, WARNING, or CRITICAL",
            )

        filters.append(Event.severity == severity)

    # Inclusive timestamp filtering
    if start_time:
        filters.append(Event.timestamp >= start_time)

    if end_time:
        filters.append(Event.timestamp <= end_time)

    # Count matching records BEFORE pagination
    count_statement = (
        select(func.count())
        .select_from(Event)
        .where(*filters)
    )

    total_count = db.scalar(count_statement)

    # Calculate pagination offset
    offset = (page - 1) * page_size

    # Fetch paginated events
    statement = (
        select(Event)
        .where(*filters)
        .order_by(
            Event.timestamp.desc(),
            Event.id.desc(),
        )
        .offset(offset)
        .limit(page_size)
    )

    events = db.scalars(statement).all()

    return PaginatedEventsResponse(
        total_count=total_count,
        page=page,
        page_size=page_size,
        events=events,
    )
