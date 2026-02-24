"""
Helpers for user notification preference checks.

This module centralizes logic used by routes before creating ticket-activity
notifications.
"""

import json

from app.models.user_preference import UserPreference

_DEFAULT_PREFS = {
    "inAppNotif": True,
    "ticketNotif": True,
}


def _parse_bool_pref(raw_value: str | None, default: bool) -> bool:
    """Parse a persisted preference payload into a boolean."""
    if raw_value is None:
        return default

    parsed = raw_value
    try:
        parsed = json.loads(raw_value)
    except (TypeError, json.JSONDecodeError):
        parsed = raw_value

    if isinstance(parsed, bool):
        return parsed

    if isinstance(parsed, (int, float)):
        return bool(parsed)

    if isinstance(parsed, str):
        normalized = parsed.strip().lower()
        if normalized in {"true", "1", "yes", "on"}:
            return True
        if normalized in {"false", "0", "no", "off"}:
            return False

    return default


def get_ticket_notification_preferences(user_id: int | None) -> dict[str, bool]:
    """
    Read ticket-related in-app notification preferences for a user.

    Returns defaults when no rows exist.
    """
    prefs = dict(_DEFAULT_PREFS)
    if not user_id:
        return prefs

    rows = UserPreference.query.filter(
        UserPreference.user_id == user_id,
        UserPreference.preference_key.in_(tuple(_DEFAULT_PREFS.keys())),
    ).all()

    for row in rows:
        if row.preference_key not in prefs:
            continue
        prefs[row.preference_key] = _parse_bool_pref(
            row.preference_value, prefs[row.preference_key]
        )

    return prefs


def should_send_ticket_activity_notification(user_id: int | None) -> bool:
    """
    Whether a user should receive ticket activity notifications in-app.

    `inAppNotif` is the global in-app switch and `ticketNotif` is the
    ticket-specific switch. Both must be enabled.
    """
    prefs = get_ticket_notification_preferences(user_id)
    return bool(prefs.get("inAppNotif", True) and prefs.get("ticketNotif", True))
