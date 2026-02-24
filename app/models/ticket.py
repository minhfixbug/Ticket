"""
Ticket model for service request management.

This module defines the Ticket SQLAlchemy model with status transitions,
priority levels, and relationships to support the full ticket lifecycle.
"""

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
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
        sla_started_at: Start timestamp for SLA performance window
        pending_signoff_at: First timestamp when work entered pending_signoff
        effective_resolution_seconds: Effective technician work duration in seconds
        hold_excluded_seconds: Total ON_HOLD duration excluded from performance duration
        sla_result: SLA result (on_time, late, pending)
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str | None] = mapped_column(String(50), nullable=True, unique=True, index=True)
    company_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("companies.id"), nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    category_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("categories.id"), nullable=True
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
    sla_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pending_signoff_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    effective_resolution_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hold_excluded_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sla_result: Mapped[str | None] = mapped_column(String(20), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    customer_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    deadline_source: Mapped[str | None] = mapped_column(String(50), nullable=True)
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
    hold_intervals = relationship(
        "TicketHoldInterval",
        back_populates="ticket",
        lazy="dynamic",
        cascade="all, delete-orphan",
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
            "ticket_id": self.ticket_id,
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
            "sla_started_at": self.sla_started_at.isoformat() + "Z" if self.sla_started_at else None,
            "pending_signoff_at": self.pending_signoff_at.isoformat() + "Z" if self.pending_signoff_at else None,
            "effective_resolution_seconds": self.effective_resolution_seconds,
            "hold_excluded_seconds": self.hold_excluded_seconds,
            "sla_result": self.sla_result,
            "closed_at": self.closed_at.isoformat() + "Z" if self.closed_at else None,
            "customer_confirmed_at": self.customer_confirmed_at.isoformat() + "Z" if self.customer_confirmed_at else None,
            "deadline_source": self.deadline_source,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "updated_at": self.updated_at.isoformat() + "Z" if self.updated_at else None,
            "attachments_count": self.attachments.count() if self.attachments else 0,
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
            data["company"] = {
                "id": self.company.id,
                "name": self.company.name,
            } if self.company else None

        return data

    def to_preview_dict(self) -> dict:
        """
        Serialize ticket to preview dictionary (limited fields for unassigned pool).

        Returns:
            Ticket preview data dictionary
        """
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "subject": self.subject,
            "priority": self.priority.value,
            "category": self.category.to_dict() if self.category else None,
            "location_address": self.location_address,
            "site_area": self.site_area,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "attachments_count": self.attachments.count() if self.attachments else 0,
        }

    def __repr__(self) -> str:
        display_id = self.ticket_id or f"#{self.id}"
        return f"<Ticket {display_id} {self.subject[:30]}>"

    @staticmethod
    def generate_ticket_id(company_code: str, sequence: int) -> str:
        """
        Generate formatted ticket ID.

        Args:
            company_code: Company code (e.g., 'GOOGLE')
            sequence: Ticket sequence number for this company

        Returns:
            Formatted ticket ID (e.g., 'TKT-GOOGLE-001')
        """
        return f"TKT-{company_code}-{sequence:03d}"
