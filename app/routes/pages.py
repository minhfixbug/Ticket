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

from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.models.user import UserRole

pages_bp = Blueprint("pages", __name__)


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
        return url_for("pages.technician_dashboard")  # TODO: manager portal
    elif role == UserRole.SYSTEM_ADMIN:
        return url_for("pages.technician_dashboard")  # TODO: admin portal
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
    My tickets list page.

    Returns:
        Tickets list template
    """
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
    User profile page.

    Returns:
        Profile template
    """
    return render_template("customer/profile.html")


@pages_bp.get("/settings")
@login_required
def settings():
    """
    User settings page.

    Returns:
        Settings template
    """
    return render_template("customer/settings.html")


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
    return render_template("technician/ticket_detail.html", ticket_id=ticket_id)

