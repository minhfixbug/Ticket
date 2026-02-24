"""
TicketHoldInterval model for tracking hold periods.

This module tracks when tickets are placed on hold and resumed,
enabling accurate SLA calculation by excluding hold time.
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.ticket import OnHoldReason


class TicketHoldInterval(db.Model):
    """
    Track hold intervals for tickets.

    Each record represents a period when a ticket was on hold.
    Used to calculate effective SLA time by excluding hold duration.

    Attributes:
        id: Primary key
        ticket_id: FK to tickets
        started_at: When ticket was put on hold
        ended_at: When ticket was resumed (null if still on hold)
        reason: Why ticket was put on hold
        duration_seconds: Calculated duration (set when ended)
        created_at: Record creation timestamp
    """

    __tablename__ = "ticket_hold_intervals"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reason: Mapped[OnHoldReason | None] = mapped_column(
        Enum(OnHoldReason, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    # Relationships
    ticket = relationship("Ticket", back_populates="hold_intervals")

    def __repr__(self) -> str:
        status = "open" if self.ended_at is None else "closed"
        return f"<TicketHoldInterval ticket={self.ticket_id} {status}>"
