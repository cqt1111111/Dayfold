from datetime import UTC, datetime

from sqlalchemy import DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ClosureSession(Base):
    __tablename__ = "closure_sessions"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    brain_dump: Mapped[str] = mapped_column(Text, nullable=False)
    current_time: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_sleep_time: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_json: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="planned")
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
