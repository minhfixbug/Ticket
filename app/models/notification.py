"""
Notification model for in-app alerts.

This module defines the Notification SQLAlchemy model for
user notifications about ticket events.
"""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class Notification(db.Model):
    """
    Notification model for in-app alerts.

    Notifications are created for ticket events like status changes,
    new messages, technician assignment, etc.

    Attributes:
        id: Primary key
        company_id: FK to companies (tenant isolation)
        user_id: FK to users (notification recipient)
        ticket_id: FK to tickets (optional, for ticket-related notifications)
        type: Notification type for categorization
        title: Short notification title
        message: Notification message content
        is_read: Read status flag
        created_at: Creation timestamp
    """

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("companies.id"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False, index=True
    )
    ticket_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("tickets.id"), nullable=True
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )

    # Relationships
    user = relationship("User", backref="notifications")
    ticket = relationship("Ticket", backref="notifications")

    def to_dict(self) -> dict:
        """
        Serialize notification to dictionary.

        Returns:
            Notification data dictionary
        """
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "type": self.type,
            "title": self.title,
            "message": self.message,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Notification {self.id} for User {self.user_id}>"
