
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from equipment_monitoring.db.dependencies import get_db
from equipment_monitoring.models.event_code import EventCodeRule
from equipment_monitoring.schemas.event_code import (
    EventCodeCreate,
    EventCodeResponse,
)

router = APIRouter(
    prefix="/v1/event-codes",
    tags=["Event Codes"],
)


@router.post(
    "",
    response_model=EventCodeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event_code(
    payload: EventCodeCreate,
    db: Session = Depends(get_db),
):
    existing_rule = db.scalar(
        select(EventCodeRule).where(
            EventCodeRule.event_code == payload.event_code,
            EventCodeRule.is_active.is_(True),
        )
    )

    if existing_rule:
        raise HTTPException(
            status_code=409,
            detail="Event code is already registered",
        )

    rule = EventCodeRule(
        event_code=payload.event_code,
        event_description=payload.event_description,
        severity=payload.severity,
        is_active=True,
    )

    db.add(rule)

    try:
        db.commit()
        db.refresh(rule)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Event code is already registered",
        )

    return rule


@router.get(
    "",
    response_model=list[EventCodeResponse],
)
def get_event_codes(
    db: Session = Depends(get_db),
):
    statement = (
        select(EventCodeRule)
        .where(EventCodeRule.is_active.is_(True))
        .order_by(EventCodeRule.id)
    )

    return db.scalars(statement).all()


@router.delete(
    "/{event_code}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_event_code(
    event_code: str,
    db: Session = Depends(get_db),
):
    event_code = event_code.strip().upper()

    rule = db.scalar(
        select(EventCodeRule).where(
            EventCodeRule.event_code == event_code,
            EventCodeRule.is_active.is_(True),
        )
    )

    if rule is None:
        raise HTTPException(
            status_code=404,
            detail="Event code not found",
        )

    # Soft delete: retain the database row.
    rule.is_active = False

    db.commit()

    return None
