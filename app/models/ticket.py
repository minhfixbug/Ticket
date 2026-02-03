"""
Ticket model for service request management.

This module defines the Ticket SQLAlchemy model with status transitions,
priority levels, and relationships to support the full ticket lifecycle.
"""

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class TicketStatus(enum.Enum):
    """Ticket status enum matching SOP workflow."""

    NEW = "new"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    PENDING_SIGNOFF = "pending_signoff"
    CLOSED = "closed"
    CANCELED = "canceled"


class TicketPriority(enum.Enum):
    """Ticket priority levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ResolutionType(enum.Enum):
    """Resolution type for closed tickets."""

    REMOTE = "remote"
    ONSITE = "onsite"


class OnHoldReason(enum.Enum):
    """Reason for putting ticket on hold."""

    WAITING_CUSTOMER_REPLY = "WAITING_CUSTOMER_REPLY"
    WAITING_PARTS = "WAITING_PARTS"
    SCHEDULING = "SCHEDULING"
    OTHER = "OTHER"


class Ticket(db.Model):
    """
    Ticket model for service requests.

    Represents a customer service request with full lifecycle management
    from creation through closure.

    Attributes:
        id: Primary key
        company_id: FK to companies (tenant isolation)
        customer_id: FK to users (ticket creator)
        category_id: FK to categories
        assigned_to: FK to users (technician)
        subject: Brief issue description
        description: Detailed issue description
        status: Current ticket status
        priority: Ticket priority level
        resolution_type: How ticket was resolved (remote/onsite)
        location_address: Service location
        site_area: Site area/building
        contact_phone: Contact phone number
        on_hold_reason: Reason if status is on_hold
        work_summary: Summary of work performed
        response_due_at: SLA response deadline
        resolution_due_at: SLA resolution deadline
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("companies.id"), nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("categories.id"), nullable=False
    )
    assigned_to: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=TicketStatus.NEW,
        index=True,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        Enum(TicketPriority, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=TicketPriority.MEDIUM,
    )
    resolution_type: Mapped[ResolutionType | None] = mapped_column(
        Enum(ResolutionType, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )
    location_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    site_area: Mapped[str | None] = mapped_column(String(100), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    on_hold_reason: Mapped[OnHoldReason | None] = mapped_column(
        Enum(OnHoldReason, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )
    work_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolution_due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    company = relationship("Company", backref="tickets")
    customer = relationship("User", foreign_keys=[customer_id], backref="created_tickets")
    technician = relationship("User", foreign_keys=[assigned_to], backref="assigned_tickets")
    category = relationship("Category", back_populates="tickets")
    messages = relationship("Message", back_populates="ticket", lazy="dynamic")
    attachments = relationship(
        "Attachment",
        back_populates="ticket",
        lazy="dynamic",
        primaryjoin="and_(Ticket.id==Attachment.ticket_id, Attachment.message_id==None)",
    )

    def to_dict(self, include_relations: bool = False) -> dict:
        """
        Serialize ticket to dictionary.

        Args:
            include_relations: Whether to include related objects

        Returns:
            Ticket data dictionary
        """
        data = {
            "id": self.id,
            "company_id": self.company_id,
            "customer_id": self.customer_id,
            "category_id": self.category_id,
            "assigned_to": self.assigned_to,
            "subject": self.subject,
            "description": self.description,
            "status": self.status.value,
            "priority": self.priority.value,
            "resolution_type": self.resolution_type.value if self.resolution_type else None,
            "location_address": self.location_address,
            "site_area": self.site_area,
            "contact_phone": self.contact_phone,
            "on_hold_reason": self.on_hold_reason.value if self.on_hold_reason else None,
            "work_summary": self.work_summary,
            "response_due_at": self.response_due_at.isoformat() + "Z" if self.response_due_at else None,
            "resolution_due_at": self.resolution_due_at.isoformat() + "Z" if self.resolution_due_at else None,
            "closed_at": self.closed_at.isoformat() + "Z" if self.closed_at else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "updated_at": self.updated_at.isoformat() + "Z" if self.updated_at else None,
        }

        if include_relations:
            data["category"] = self.category.to_dict() if self.category else None
            data["customer"] = {
                "id": self.customer.id,
                "full_name": self.customer.full_name,
                "email": self.customer.email,
                "phone": self.customer.phone,
            } if self.customer else None
            data["technician"] = {
                "id": self.technician.id,
                "full_name": self.technician.full_name,
                "email": self.technician.email,
                "phone": self.technician.phone,
            } if self.technician else None

        return data

    def to_preview_dict(self) -> dict:
        """
        Serialize ticket to preview dictionary (limited fields for unassigned pool).

        Returns:
            Ticket preview data dictionary
        """
        return {
            "id": self.id,
            "subject": self.subject,
            "priority": self.priority.value,
            "category": self.category.to_dict() if self.category else None,
            "site_area": self.site_area,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "attachments_count": self.attachments.count() if self.attachments else 0,
        }

    def __repr__(self) -> str:
        return f"<Ticket #{self.id} {self.subject[:30]}>"
