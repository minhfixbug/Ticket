"""
UserPreference model for per-user settings persistence.

Stores key-value settings for each user so settings changes can be saved
across sessions and devices.
"""

import json
from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app import db


class UserPreference(db.Model):
    """
    Persisted preference key-value pair for a user.

    Attributes:
        id: Primary key
        user_id: FK to users
        preference_key: Stable preference key
        preference_value: JSON-serialized value
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "user_preferences"
    __table_args__ = (
        UniqueConstraint("user_id", "preference_key", name="uk_user_preference_key"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    preference_key: Mapped[str] = mapped_column(String(100), nullable=False)
    preference_value: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def to_dict(self) -> dict:
        """
        Serialize preference row into a key-value object.

        Returns:
            Dictionary with key and parsed value.
        """
        try:
            parsed_value = json.loads(self.preference_value)
        except (json.JSONDecodeError, TypeError):
            parsed_value = self.preference_value
        return {"key": self.preference_key, "value": parsed_value}

