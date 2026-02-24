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
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str | None] = mapped_column(String(50), nullable=True, unique=True, index=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_info: Mapped[str | None] = mapped_column(Text, nullable=True)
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
            "code": self.code,
            "address": self.address,
            "contact_info": self.contact_info,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Company {self.name}>"

    @staticmethod
    def generate_code(name: str) -> str:
        """
        Generate company code from name (first word, uppercase).

        Args:
            name: Company name

        Returns:
            Company code (e.g., 'Google Inc.' -> 'GOOGLE')
        """
        if not name:
            return "UNKNOWN"
        first_word = name.split()[0].upper()
        # Remove non-alphanumeric characters
        code = ''.join(c for c in first_word if c.isalnum())
        return code or "COMPANY"

    def get_next_ticket_sequence(self) -> int:
        """
        Get next ticket sequence number for this company.

        Returns:
            Next sequence number (1-based)
        """
        from app.models.ticket import Ticket
        max_seq = Ticket.query.filter_by(company_id=self.id).count()
        return max_seq + 1
