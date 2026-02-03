"""
Company model for multi-tenant organization management.

This module defines the Company SQLAlchemy model matching the 'companies' table schema.
"""

from datetime import datetime

from sqlalchemy import BigInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class Company(db.Model):
    """
    Company model for customer organizations.

    Each customer belongs to a company, which provides tenant isolation.
    Companies are created during customer self-registration.

    Attributes:
        id: Primary key
        name: Company display name
        address: Physical address
        contact_info: General contact (email/phone)
        service_type: Contract type ('software' or 'hardware')
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    service_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    users = relationship("User", backref="company", lazy="dynamic")

    def to_dict(self) -> dict:
        """
        Serialize company to dictionary.

        Returns:
            Company data dictionary
        """
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "contact_info": self.contact_info,
            "service_type": self.service_type,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Company {self.name}>"
