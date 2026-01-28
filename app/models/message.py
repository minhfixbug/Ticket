"""
Message model for ticket conversation.

This module defines the Message SQLAlchemy model for communication
between customers and technicians within a ticket.
"""

from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class Message(db.Model):
    """
    Message model for ticket conversation thread.

    All messages are visible to both customer and technician
    (no internal-only notes per SOP).

    Attributes:
        id: Primary key
        company_id: FK to companies (tenant isolation)
        ticket_id: FK to tickets
        sender_id: FK to users (message author)
        content: Message text content
        created_at: Creation timestamp
    """

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("companies.id"), nullable=False, index=True
    )
    ticket_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tickets.id"), nullable=False, index=True
    )
    sender_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )

    # Relationships
    ticket = relationship("Ticket", back_populates="messages")
    sender = relationship("User", backref="sent_messages")
    attachments = relationship("Attachment", back_populates="message", lazy="dynamic")

    def to_dict(self, include_attachments: bool = False) -> dict:
        """
        Serialize message to dictionary.

        Args:
            include_attachments: Whether to include attachment list

        Returns:
            Message data dictionary
        """
        data = {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "content": self.content,
            "sender": {
                "id": self.sender.id,
                "full_name": self.sender.full_name,
                "role": self.sender.role.value,
            } if self.sender else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

        if include_attachments:
            data["attachments"] = [
                att.to_dict() for att in self.attachments.all()
            ]

        return data

    def __repr__(self) -> str:
        return f"<Message {self.id} on Ticket #{self.ticket_id}>"
