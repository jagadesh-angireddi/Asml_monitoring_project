
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Integer,
    String,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from equipment_monitoring.db.base import Base


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        UniqueConstraint(
            "machine_id",
            "cursor",
            name="uq_event_machine_cursor",
        ),
        Index(
            "ix_events_machine_timestamp",
            "machine_id",
            "timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    machine_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    cursor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    event_code: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
