"""
Page routes blueprint for HTML views.

Endpoints:
- GET / - Home/redirect
- GET /login - Login page
- GET /register - Registration page
- GET /dashboard - Customer dashboard
- GET /tickets - My tickets list
- GET /tickets/{id} - Ticket detail
"""

import json

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import OperationalError, ProgrammingError

from app import db
from app.models.audit_log import AuditLog, AuditVisibility
from app.models.system_setting import SystemSetting
from app.models.user_preference import UserPreference
from app.models.user import UserRole

pages_bp = Blueprint("pages", __name__)

DEFAULT_USER_PREFERENCES = {
    "theme": "light",
    "inAppNotif": True,
    "emailNotif": False,
    "ticketNotif": True,
}

PREFERENCE_KEY_ALIASES = {
    "in_app_notifications": "inAppNotif",
    "email_notifications": "emailNotif",
    "ticket_updates": "ticketNotif",
}

ALLOWED_THEMES = {"light", "dark"}


def _safe_return_to(default_url: str) -> str:
    """Allow only local absolute paths for return navigation."""
    return_to = request.args.get("return_to", "")
    if return_to.startswith("/") and not return_to.startswith("//"):
        return return_to
    return default_url


def _normalize_preference_key(raw_key: str) -> str:
    """
    Normalize incoming preference key names to canonical keys.

    Args:
        raw_key: Raw key from client payload

    Returns:
        Canonical preference key
    """
    key = (raw_key or "").strip()
    return PREFERENCE_KEY_ALIASES.get(key, key)


def _validate_preference_value(key: str, value) -> tuple[bool, object]:
    """
    Validate and normalize a single preference value.

    Args:
        key: Canonical preference key
        value: Incoming preference value

    Returns:
        Tuple of (is_valid, normalized_value_or_error_message)
    """
    if key == "theme":
        if not isinstance(value, str):
            return False, "theme must be a string"
        normalized_theme = value.strip().lower()
        if normalized_theme not in ALLOWED_THEMES:
            return False, "theme must be one of: light, dark"
        return True, normalized_theme

    if key in {"inAppNotif", "emailNotif", "ticketNotif"}:
        if not isinstance(value, bool):
            return False, f"{key} must be a boolean"
        return True, value

    return False, f"Unsupported preference key: {key}"


def _load_preferences_for_user(user_id: int) -> dict:
    """
    Load user preferences merged with defaults.

    Args:
        user_id: User ID

    Returns:
        Preference dictionary with defaults applied
    """
    preferences = DEFAULT_USER_PREFERENCES.copy()
    rows = UserPreference.query.filter_by(user_id=user_id).all()

    for row in rows:
        if row.preference_key not in DEFAULT_USER_PREFERENCES:
            continue
        try:
            preferences[row.preference_key] = json.loads(row.preference_value)
        except (json.JSONDecodeError, TypeError):
            # Ignore malformed legacy values and keep default.
            continue

    return preferences


def _upsert_preference(user_id: int, key: str, value) -> None:
    """
    Create or update a user preference row.

    Args:
        user_id: User ID
        key: Canonical preference key
        value: Preference value to persist
    """
    row = UserPreference.query.filter_by(user_id=user_id, preference_key=key).first()
    serialized_value = json.dumps(value)
    if row:
        row.preference_value = serialized_value
    else:
        db.session.add(
            UserPreference(
                user_id=user_id,
                preference_key=key,
                preference_value=serialized_value,
            )
        )


def _create_preferences_audit_log(actor_id: int, old_values: dict, new_values: dict) -> None:
    """
    Create an audit log record for settings preference updates.

    Args:
        actor_id: Acting user ID
        old_values: Previous preference values
        new_values: New preference values
    """
    db.session.add(
        AuditLog(
            actor_id=actor_id,
            visibility=AuditVisibility.ADMIN,
            action="settings.preferences.updated",
            target_type="user",
            target_id=actor_id,
            old_values=json.dumps(old_values),
            new_values=json.dumps(new_values),
        )
    )


def get_dashboard_url():
    """Get the appropriate dashboard URL based on user role."""
    if not current_user.is_authenticated:
        return url_for("pages.login")

    role = current_user.role
    if role == UserRole.CUSTOMER:
        return url_for("pages.customer_dashboard")
    elif role == UserRole.TECHNICIAN:
        return url_for("pages.technician_dashboard")
    elif role == UserRole.SERVICE_MANAGER:
        return url_for("pages.manager_dashboard")
    elif role == UserRole.SYSTEM_ADMIN:
        return url_for("pages.admin_dashboard")
    return url_for("pages.login")


@pages_bp.get("/")
def index():
    """
    Home page - redirect based on auth state.

    Returns:
        Redirect to login if not authenticated
        Redirect to role-based dashboard if authenticated
    """
    return redirect(get_dashboard_url())


@pages_bp.get("/login")
def login():
    """
    Render login page.

    Returns:
        Login template, or redirect if already logged in
    """
    if current_user.is_authenticated:
        return redirect(get_dashboard_url())
    return render_template("auth/login.html")


@pages_bp.get("/register")
def register():
    """
    Render registration page.

    Returns:
        Register template, or redirect if already logged in
    """
    if current_user.is_authenticated:
        return redirect(get_dashboard_url())
    return render_template("auth/register.html")


@pages_bp.get("/forgot-password")
def forgot_password_page():
    """
    Render forgot password page.

    Returns:
        Forgot password template
    """
    return render_template("auth/forgot_password.html")


@pages_bp.get("/reset-password/<token>")
def reset_password_page(token: str):
    """
    Render reset password page.

    Args:
        token: Signed password reset token

    Returns:
        Reset password template
    """
    return render_template("auth/reset_password.html", token=token)


@pages_bp.get("/terms")
def terms():
    """Render Terms of Service page."""
    return render_template("auth/terms.html")


@pages_bp.get("/privacy")
def privacy():
    """Render Privacy Policy page."""
    return render_template("auth/privacy.html")


@pages_bp.get("/dashboard")
@login_required
def customer_dashboard():
    """
    Customer dashboard page.

    Returns:
        Dashboard template with user stats
    """
    # BUG-004 FIX: Redirect non-customers to their appropriate dashboard
    if current_user.role != UserRole.CUSTOMER:
        return redirect(get_dashboard_url())
    return render_template("customer/dashboard.html")


@pages_bp.get("/tickets")
@login_required
def tickets_list():
    """
    My tickets list page - Customer only.
    Other roles should use their dedicated portals.

    Returns:
        Tickets list template for customers only
    """
    # Only customers can access /tickets - other roles have their own dashboards
    if current_user.role != UserRole.CUSTOMER:
        return redirect(get_dashboard_url())
    return render_template("customer/tickets.html")


@pages_bp.get("/tickets/<int:ticket_id>")
@login_required
def ticket_detail(ticket_id: int):
    """
    Ticket detail page.

    Args:
        ticket_id: Ticket ID

    Returns:
        Ticket detail template
    """
    return render_template("customer/ticket_detail.html", ticket_id=ticket_id)


@pages_bp.get("/profile")
@login_required
def profile():
    """
    User profile page - role-aware.

    Returns:
        Profile template based on user role
    """
    role = current_user.role
    if role == UserRole.SYSTEM_ADMIN:
        return render_template("admin/profile.html")
    elif role == UserRole.SERVICE_MANAGER:
        return render_template("manager/profile.html")
    elif role == UserRole.TECHNICIAN:
        return render_template("technician/profile.html")
    else:  # CUSTOMER
        return render_template("customer/profile.html")


@pages_bp.get("/settings")
@login_required
def settings():
    """
    User settings page - role-aware.

    Returns:
        Settings template based on user role
    """
    role = current_user.role
    if role == UserRole.SYSTEM_ADMIN:
        return render_template("admin/settings.html")
    elif role == UserRole.SERVICE_MANAGER:
        return render_template("manager/settings.html")
    elif role == UserRole.TECHNICIAN:
        return render_template("technician/settings.html")
    else:  # CUSTOMER
        return render_template("customer/settings.html")


@pages_bp.get("/api/settings/preferences")
@login_required
def get_user_preferences():
    """
    Get current user's saved preferences.

    Returns:
        200: Preference values merged with defaults
    """
    try:
        preferences = _load_preferences_for_user(current_user.id)
    except (OperationalError, ProgrammingError):
        db.session.rollback()
        current_app.logger.warning("Preferences table unavailable; returning defaults")
        return jsonify({"preferences": DEFAULT_USER_PREFERENCES.copy()}), 200

    return jsonify({"preferences": preferences}), 200


@pages_bp.put("/api/settings/preferences")
@login_required
def update_user_preferences():
    """
    Update current user's preferences.

    Request JSON:
        {
            "preferences": {
                "theme": "dark",
                "inAppNotif": true,
                "emailNotif": false,
                "ticketNotif": true
            }
        }

    Returns:
        200: Updated preferences
        400: Validation error
    """
    payload = request.get_json(silent=True) or {}
    incoming_preferences = payload.get("preferences")

    if not isinstance(incoming_preferences, dict):
        return jsonify({"error": "preferences must be an object"}), 400

    normalized_updates = {}
    for raw_key, raw_value in incoming_preferences.items():
        canonical_key = _normalize_preference_key(str(raw_key))

        if canonical_key not in DEFAULT_USER_PREFERENCES:
            return jsonify({"error": f"Unsupported preference key: {raw_key}"}), 400

        is_valid, normalized_value_or_error = _validate_preference_value(
            canonical_key, raw_value
        )
        if not is_valid:
            return jsonify({"error": normalized_value_or_error}), 400

        normalized_updates[canonical_key] = normalized_value_or_error

    if not normalized_updates:
        return jsonify({"error": "No preferences to update"}), 400

    try:
        old_preferences = _load_preferences_for_user(current_user.id)
        old_values = {}
        new_values = {}

        for key, value in normalized_updates.items():
            old_values[key] = old_preferences.get(key)
            new_values[key] = value
            _upsert_preference(current_user.id, key, value)

        if old_values != new_values:
            _create_preferences_audit_log(current_user.id, old_values, new_values)

        db.session.commit()
    except (OperationalError, ProgrammingError):
        db.session.rollback()
        current_app.logger.warning("Preferences storage unavailable; update rejected")
        return jsonify({"error": "Preferences storage unavailable. Please run migration 012."}), 503

    return (
        jsonify(
            {
                "message": "Preferences updated successfully",
                "preferences": _load_preferences_for_user(current_user.id),
            }
        ),
        200,
    )


@pages_bp.get("/api/settings/system")
@login_required
def get_system_settings_for_client():
    """
    Get non-sensitive global settings used by portal clients.

    Returns:
        200: Public system settings
    """
    try:
        settings = SystemSetting.get_public_settings()
    except (OperationalError, ProgrammingError):
        db.session.rollback()
        current_app.logger.warning("System settings table unavailable; using defaults")
        settings = {
            "max_attachment_size_mb": 10,
            "session_timeout_hours": 1,
        }

    return jsonify({"settings": settings}), 200


# ========================
# TECHNICIAN PORTAL ROUTES
# ========================

@pages_bp.get("/technician")
@login_required
def technician_dashboard():
    """
    Technician dashboard page.

    Returns:
        Technician dashboard template
    """
    if current_user.role not in [UserRole.TECHNICIAN, UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return redirect(url_for("pages.customer_dashboard"))
    return render_template("technician/dashboard.html")


@pages_bp.get("/technician/tickets/<int:ticket_id>")
@login_required
def technician_ticket_detail(ticket_id: int):
    """
    Technician ticket detail page.

    Args:
        ticket_id: Ticket ID

    Returns:
        Technician ticket detail template
    """
    if current_user.role not in [UserRole.TECHNICIAN, UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return redirect(url_for("pages.customer_dashboard"))
    back_url = _safe_return_to(url_for("pages.technician_dashboard"))
    return render_template("technician/ticket_detail.html", ticket_id=ticket_id, back_url=back_url)


# ========================
# ADMIN PORTAL ROUTES
# ========================


@pages_bp.get("/admin")
@login_required
def admin_dashboard():
    """
    System Admin dashboard page.

    Returns:
        Admin dashboard template
    """
    if current_user.role != UserRole.SYSTEM_ADMIN:
        return redirect(get_dashboard_url())
    return render_template("admin/dashboard.html")


@pages_bp.get("/admin/tickets")
@login_required
def admin_all_tickets():
    """
    All Tickets page for System Admin.

    Returns:
        All tickets template with admin API context
    """
    if current_user.role != UserRole.SYSTEM_ADMIN:
        return redirect(get_dashboard_url())
    return render_template(
        "manager/all_tickets.html",
        tickets_api_endpoint=url_for("admin.list_all_tickets_admin"),
        tickets_page_path=url_for("pages.admin_all_tickets"),
        ticket_detail_base_path="/admin/tickets",
    )


@pages_bp.get("/admin/tickets/<int:ticket_id>")
@login_required
def admin_ticket_detail(ticket_id: int):
    """
    Ticket detail view for System Admin context.

    Args:
        ticket_id: Ticket ID

    Returns:
        Shared ticket detail template
    """
    if current_user.role != UserRole.SYSTEM_ADMIN:
        return redirect(get_dashboard_url())
    back_url = _safe_return_to(url_for("pages.admin_all_tickets"))
    return render_template("technician/ticket_detail.html", ticket_id=ticket_id, back_url=back_url)


# ========================
# MANAGER PORTAL ROUTES
# ========================


@pages_bp.get("/manager")
@login_required
def manager_dashboard():
    """
    Service Manager dashboard page.

    Returns:
        Manager dashboard template
    """
    if current_user.role not in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return redirect(get_dashboard_url())
    return render_template("manager/dashboard.html")


@pages_bp.get("/manager/tickets")
@login_required
def manager_all_tickets():
    """
    All Tickets page for Service Manager/Admin.

    Returns:
        All tickets template
    """
    if current_user.role not in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return redirect(get_dashboard_url())
    return render_template(
        "manager/all_tickets.html",
        tickets_api_endpoint=url_for("manager.list_all_tickets"),
        tickets_page_path=url_for("pages.manager_all_tickets"),
        ticket_detail_base_path="/manager/tickets",
    )


@pages_bp.get("/manager/tickets/<int:ticket_id>")
@login_required
def manager_ticket_detail(ticket_id: int):
    """
    Shared ticket detail for manager/admin context.

    Args:
        ticket_id: Ticket ID

    Returns:
        Technician ticket detail template with role-appropriate back URL
    """
    if current_user.role not in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return redirect(get_dashboard_url())
    back_url = _safe_return_to(url_for("pages.manager_all_tickets"))
    return render_template("technician/ticket_detail.html", ticket_id=ticket_id, back_url=back_url)
