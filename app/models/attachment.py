"""
Attachment model for file uploads.

This module defines the Attachment SQLAlchemy model for handling
file uploads on tickets and messages.
"""

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class AttachmentType(enum.Enum):
    """Type of attachment for categorization."""

    PROBLEM_PHOTO = "problem_photo"
    FIXED_PHOTO = "fixed_photo"
    SIGNATURE = "signature"
    DOCUMENT = "document"
    OTHER = "other"


class Attachment(db.Model):
    """
    Attachment model for file uploads.

    Files can be attached directly to tickets or to messages within a ticket.
    message_id is NULL for ticket-level attachments.

    Attributes:
        id: Primary key
        company_id: FK to companies (tenant isolation)
        ticket_id: FK to tickets
        message_id: FK to messages (NULL for ticket-level attachments)
        uploaded_by: FK to users
        file_name: Original filename
        file_url: Storage path/URL
        file_type: MIME type
        file_size: File size in bytes
        attachment_type: Categorization of attachment
        created_at: Upload timestamp
    """

    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("companies.id"), nullable=False, index=True
    )
    ticket_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tickets.id"), nullable=False, index=True
    )
    message_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("messages.id"), nullable=True
    )
    uploaded_by: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_url: Mapped[str] = mapped_column(Text, nullable=False)
    file_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attachment_type: Mapped[AttachmentType] = mapped_column(
        Enum(AttachmentType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=AttachmentType.OTHER,
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )

    # Relationships
    ticket = relationship("Ticket", back_populates="attachments")
    message = relationship("Message", back_populates="attachments")
    uploader = relationship("User", backref="uploaded_attachments")

    def to_dict(self) -> dict:
        """
        Serialize attachment to dictionary.

        Returns:
            Attachment data dictionary
        """
        return {
            "id": self.id,
            "file_name": self.file_name,
            "file_url": self.file_url,  # For inline display (images)
            "download_url": f"/api/attachments/{self.id}/download",  # For download
            "file_type": self.file_type,
            "file_size": self.file_size,
            "attachment_type": self.attachment_type.value,
            "uploaded_by": self.uploaded_by,
            "uploader_name": self.uploader.full_name if self.uploader else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Attachment {self.id} {self.file_name}>"
