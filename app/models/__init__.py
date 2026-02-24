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
from app.models.ticket_hold_interval import TicketHoldInterval
from app.models.message import Message
from app.models.attachment import Attachment, AttachmentType
from app.models.notification import Notification
from app.models.audit_log import AuditLog, AuditVisibility
from app.models.user_preference import UserPreference
from app.models.system_setting import SystemSetting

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
    "TicketHoldInterval",
    "Message",
    "Attachment",
    "AttachmentType",
    "Notification",
    "AuditLog",
    "AuditVisibility",
    "UserPreference",
    "SystemSetting",
]

