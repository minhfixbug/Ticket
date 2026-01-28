"""Models package initialization."""

from app.models.company import Company
from app.models.user import User, UserRole
from app.models.category import Category, PriorityDefault
from app.models.ticket import (
    Ticket,
    TicketStatus,
    TicketPriority,
    ResolutionType,
    OnHoldReason,
)
from app.models.message import Message
from app.models.attachment import Attachment, AttachmentType
from app.models.notification import Notification
from app.models.audit_log import AuditLog, AuditVisibility

__all__ = [
    "Company",
    "User",
    "UserRole",
    "Category",
    "PriorityDefault",
    "Ticket",
    "TicketStatus",
    "TicketPriority",
    "ResolutionType",
    "OnHoldReason",
    "Message",
    "Attachment",
    "AttachmentType",
    "Notification",
    "AuditLog",
    "AuditVisibility",
]

