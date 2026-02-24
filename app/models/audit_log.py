"""
AuditLog model for activity tracking.

This module defines the AuditLog SQLAlchemy model for recording
all ticket lifecycle events and system actions.
"""

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class AuditVisibility(enum.Enum):
    """Visibility level for audit entries."""

    PUBLIC = "public"  # Customer can see
    ADMIN = "admin"    # Admin/Manager only


class AuditLog(db.Model):
    """
    AuditLog model for activity tracking.

    Records immutable timeline of ticket lifecycle and key actions
    for traceability and reporting per SOP.

    Attributes:
        id: Primary key
        actor_id: FK to users (who performed action)
        visibility: Public or admin-only visibility
        action: Action type (e.g., ticket.created, ticket.claimed)
        target_type: Type of target entity (e.g., ticket, user)
        target_id: ID of target entity
        old_values: JSON of previous values
        new_values: JSON of new values
        note: Additional notes
        created_at: Action timestamp
    """

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    visibility: Mapped[AuditVisibility] = mapped_column(
        Enum(AuditVisibility, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=AuditVisibility.PUBLIC,
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    old_values: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    new_values: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )

    # Relationships
    actor = relationship("User", backref="audit_logs")

    def to_dict(self) -> dict:
        """
        Serialize audit log to dictionary.

        BUG-023 FIX: Adds target_display_id for ticket targets to show formatted
        ticket IDs (e.g., TKT-GOOGLE-001) instead of numeric IDs in the frontend.

        Returns:
            AuditLog data dictionary
        """
        import json

        result = {
            "id": self.id,
            "action": self.action,
            "actor_id": self.actor_id,
            "actor_name": self.actor.full_name if self.actor else "System",
            "target_type": self.target_type,
            "target_id": self.target_id,
            "old_values": json.loads(self.old_values) if self.old_values else None,
            "new_values": json.loads(self.new_values) if self.new_values else None,
            "note": self.note,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

        # BUG-023 FIX: Add formatted ticket ID for ticket targets
        if self.target_type == "ticket" and self.target_id:
            from app.models.ticket import Ticket
            ticket = db.session.get(Ticket, self.target_id)
            if ticket and ticket.ticket_id:
                result["target_display_id"] = ticket.ticket_id

        return result

    def __repr__(self) -> str:
        return f"<AuditLog {self.id} {self.action}>"
