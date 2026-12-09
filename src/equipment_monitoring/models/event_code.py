
from datetime import datetime, timezone
from sqlalchemy import Index, text

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from equipment_monitoring.db.base import Base


class EventCodeRule(Base):

    __tablename__ = "event_code_rules"

    __table_args__ = (
        CheckConstraint(
            "severity IN ('INFO', 'WARNING', 'CRITICAL')",
            name="check_event_severity"
        ),
        Index(
            "uq_active_event_code",
            "event_code",
            unique=True,
            postgresql_where=text("is_active = true"),
            sqlite_where=text("is_active = 1"),
        ),
    )

    
    id:Mapped[str]=mapped_column(
        Integer,
        primary_key=True,
        index=True

    )

    event_code: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    event_description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="INFO"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
