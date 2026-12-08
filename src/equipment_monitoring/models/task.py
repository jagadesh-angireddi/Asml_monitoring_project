
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from equipment_monitoring.db.base import Base


class Task(Base):

    __tablename__ = "tasks"

    __table_args__ = (
        CheckConstraint(
            "interval_minutes > 0",
            name="check_positive_interval"
        ),
        CheckConstraint(
            "stop_at > start_at",
            name="check_task_time_range"
        ),
        CheckConstraint(
            "last_processed_cursor >= 0",
            name="check_nonnegative_cursor"
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'PAUSED', 'COMPLETED', 'DELETED')",
            name="check_task_status"
        ),
        Index("ix_tasks_machine_id", "machine_id"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    machine_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ACTIVE"
    )

    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    stop_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    interval_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    last_processed_cursor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    last_scheduled_at: Mapped[datetime | None] = mapped_column(
    DateTime(timezone=True),
    nullable=True,
    )