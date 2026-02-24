"""
User model with Flask-Login integration.

This module defines the User SQLAlchemy model matching the 'users' table schema,
with bcrypt password verification and Flask-Login user loader.
"""

import enum
from datetime import datetime

import bcrypt
from flask_login import UserMixin
from sqlalchemy import BigInteger, Boolean, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class UserRole(enum.Enum):
    """User role enum matching database ENUM values."""

    CUSTOMER = "customer"
    TECHNICIAN = "technician"
    SERVICE_MANAGER = "service_manager"
    SYSTEM_ADMIN = "system_admin"


class User(UserMixin, db.Model):
    """
    User model for all system users.

    Attributes:
        id: Primary key
        company_id: FK to companies (NULL only for system_admin)
        email: Unique login email
        password_hash: bcrypt hashed password
        full_name: Display name
        phone: Contact phone (optional)
        role: User role enum
        is_active: Soft delete / suspend flag
        email_verified: Soft email verification flag
        verification_token: Pending verification token (nullable)
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("companies.id"), nullable=True
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    phones_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of all phones
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=UserRole.CUSTOMER,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verification_token: Mapped[str | None] = mapped_column(
        String(64), nullable=True, unique=True, index=True
    )
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def verify_password(self, password: str) -> bool:
        """
        Verify a plaintext password against stored hash.

        Args:
            password: Plaintext password to verify

        Returns:
            True if password matches, False otherwise
        """
        if not self.password_hash:
            return False
        return bcrypt.checkpw(
            password.encode("utf-8"), self.password_hash.encode("utf-8")
        )

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Generate bcrypt hash for a plaintext password.

        Args:
            password: Plaintext password to hash

        Returns:
            Bcrypt hash string
        """
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    def to_dict(self, include_company: bool = False) -> dict:
        """
        Serialize user to dictionary (excludes password_hash).

        Args:
            include_company: Whether to include company info

        Returns:
            User data dictionary
        """
        data = {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "phone": self.phone,
            "phones": self._get_phones_list(),
            "role": self.role.value,
            "address": self.address,
            "bio": self.bio,
            "company_id": self.company_id,
            "is_active": self.is_active,
            "email_verified": self.email_verified,
            "avatar_url": self.avatar_url,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }
        return data

    def _get_phones_list(self) -> list:
        """Parse phones_json to list."""
        if not self.phones_json:
            return [self.phone] if self.phone else []
        import json
        try:
            return json.loads(self.phones_json)
        except (json.JSONDecodeError, TypeError):
            return [self.phone] if self.phone else []

    def __repr__(self) -> str:
        return f"<User {self.email}>"
