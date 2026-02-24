"""
SystemSetting model and helpers for global runtime configuration.

The table already exists in the base schema (`system_settings`) and stores
JSON values by stable setting keys.
"""

from __future__ import annotations

import math
from datetime import datetime

from sqlalchemy import JSON, BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app import db

DEFAULT_SYSTEM_SETTINGS = {
    "sla_response_hours_critical": 1,
    "sla_response_hours_high": 2,
    "sla_response_hours_medium": 4,
    "sla_response_hours_low": 8,
    "sla_resolution_hours_critical": 4,
    "sla_resolution_hours_high": 24,
    "sla_resolution_hours_medium": 48,
    "sla_resolution_hours_low": 72,
    "auto_assign_enabled": False,
    "notification_email_enabled": True,
    "session_timeout_minutes": 30,
    "session_timeout_hours": 1,
    "max_attachment_size_mb": 10,
}

PUBLIC_SYSTEM_SETTING_KEYS = {
    "max_attachment_size_mb",
    "session_timeout_hours",
}


def _sanitize_positive_int(value, fallback: int, minimum: int, maximum: int) -> int:
    """Safely coerce an integer setting into bounded range."""
    try:
        if isinstance(value, bool):
            raise ValueError("bool is not a valid integer setting")
        parsed = int(value)
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(parsed, maximum))


class SystemSetting(db.Model):
    """Global key-value system setting."""

    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    setting_key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    setting_value: Mapped[object] = mapped_column(JSON, nullable=False)
    updated_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    @classmethod
    def get_all_merged(cls) -> dict:
        """
        Return persisted settings merged with defaults and compatibility aliases.
        """
        settings = DEFAULT_SYSTEM_SETTINGS.copy()
        rows = cls.query.all()
        for row in rows:
            settings[row.setting_key] = row.setting_value

        timeout_minutes = settings.get("session_timeout_minutes")
        timeout_hours = settings.get("session_timeout_hours")

        has_minutes = timeout_minutes is not None and not isinstance(timeout_minutes, bool)
        has_hours = timeout_hours is not None and not isinstance(timeout_hours, bool)

        if has_minutes:
            timeout_minutes = _sanitize_positive_int(timeout_minutes, 30, 5, 10080)
        else:
            timeout_minutes = None

        if has_hours:
            timeout_hours = _sanitize_positive_int(timeout_hours, 1, 1, 168)
        else:
            timeout_hours = None

        if timeout_hours is None and timeout_minutes is None:
            timeout_minutes = DEFAULT_SYSTEM_SETTINGS["session_timeout_minutes"]
            timeout_hours = DEFAULT_SYSTEM_SETTINGS["session_timeout_hours"]
        elif timeout_hours is None:
            timeout_hours = max(1, math.ceil(timeout_minutes / 60))
        elif timeout_minutes is None:
            timeout_minutes = max(5, timeout_hours * 60)

        settings["session_timeout_minutes"] = timeout_minutes
        settings["session_timeout_hours"] = timeout_hours
        settings["max_attachment_size_mb"] = _sanitize_positive_int(
            settings.get("max_attachment_size_mb"), 10, 1, 100
        )

        return settings

    @classmethod
    def upsert_value(cls, key: str, value, updated_by: int | None = None) -> tuple[object, object]:
        """
        Create or update a setting and return `(old_value, new_value)`.
        """
        row = cls.query.filter_by(setting_key=key).first()
        old_value = row.setting_value if row else DEFAULT_SYSTEM_SETTINGS.get(key)

        if row:
            row.setting_value = value
            row.updated_by = updated_by
        else:
            db.session.add(
                cls(
                    setting_key=key,
                    setting_value=value,
                    updated_by=updated_by,
                )
            )

        return old_value, value

    @classmethod
    def get_public_settings(cls) -> dict:
        """Return only non-sensitive settings used by frontend clients."""
        settings = cls.get_all_merged()
        return {key: settings.get(key) for key in PUBLIC_SYSTEM_SETTING_KEYS}
