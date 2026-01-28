"""
Category model for problem classification.

This module defines the Category SQLAlchemy model for ticket categorization
with default priority assignment.
"""

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class PriorityDefault(enum.Enum):
    """Default priority levels for categories."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Category(db.Model):
    """
    Category model for problem classification.

    Categories define the type of service request (Equipment Failure,
    Maintenance, etc.) and suggest a default priority level.

    Attributes:
        id: Primary key
        name: Category display name
        description: Detailed description
        priority_default: Suggested priority for this category
        sort_order: Display order in UI
        is_active: Active status flag
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority_default: Mapped[PriorityDefault] = mapped_column(
        Enum(PriorityDefault, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=PriorityDefault.MEDIUM,
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tickets = relationship("Ticket", back_populates="category", lazy="dynamic")

    def to_dict(self) -> dict:
        """
        Serialize category to dictionary.

        Returns:
            Category data dictionary
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "priority_default": self.priority_default.value,
            "sort_order": self.sort_order,
            "is_active": self.is_active,
        }

    def __repr__(self) -> str:
        return f"<Category {self.name}>"
