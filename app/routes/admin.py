"""
Admin API routes blueprint.

Endpoints:
- GET /api/admin/stats - Dashboard statistics
- GET /api/admin/companies - List companies
- POST /api/admin/companies - Create company
- GET /api/admin/companies/:id - Get company
- PUT /api/admin/companies/:id - Update company
- PUT /api/admin/companies/:id/status - Update company status
- GET /api/admin/users - List users
- POST /api/admin/users - Create user
- GET /api/admin/users/:id - Get user
- PUT /api/admin/users/:id - Update user
- DELETE /api/admin/users/:id - Deactivate user
- GET /api/admin/categories - List categories
- POST /api/admin/categories - Create category
- PUT /api/admin/categories/:id - Update category
- DELETE /api/admin/categories/:id - Delete category
- GET /api/admin/audit-logs - List audit logs
"""

import json
from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from werkzeug.security import generate_password_hash

from app import db
from app.models.audit_log import AuditLog, AuditVisibility
from app.models.category import Category, PriorityDefault
from app.models.company import Company
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User, UserRole
from app.routes.socket_events import (
    broadcast_company_updated,
    broadcast_user_updated,
    broadcast_category_updated,
    broadcast_admin_stats_updated,
    broadcast_audit_log,
)

admin_bp = Blueprint("admin", __name__)


def admin_required(f):
    """Decorator to require system_admin role."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"error": "Unauthorized"}), 401
        if current_user.role != UserRole.SYSTEM_ADMIN:
            return jsonify({"error": "Forbidden - Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated_function


def create_audit_log(
    actor_id: int,
    action: str,
    target_type: str,
    target_id: int,
    old_values: dict = None,
    new_values: dict = None,
    note: str = None,
) -> AuditLog:
    """Create an audit log entry and broadcast to admin dashboards."""
    audit = AuditLog(
        actor_id=actor_id,
        visibility=AuditVisibility.ADMIN,
        action=action,
        target_type=target_type,
        target_id=target_id,
        old_values=json.dumps(old_values) if old_values else None,
        new_values=json.dumps(new_values) if new_values else None,
        note=note,
    )
    db.session.add(audit)
    db.session.flush()  # Get the ID immediately
    
    # Broadcast real-time update to admin dashboard
    broadcast_audit_log(audit.to_dict())
    
    return audit


# ====================
# DASHBOARD STATS
# ====================


@admin_bp.get("/stats")
@login_required
@admin_required
def get_stats():
    """
    Get dashboard statistics.

    Returns:
        200: Dashboard stats
    """
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_companies = Company.query.count()
    active_companies = Company.query.filter_by(is_active=True).count()
    total_tickets = Ticket.query.count()
    open_tickets = Ticket.query.filter(
        Ticket.status.in_([
            TicketStatus.NEW,
            TicketStatus.ASSIGNED,
            TicketStatus.IN_PROGRESS,
            TicketStatus.ON_HOLD,
            TicketStatus.PENDING_SIGNOFF
        ])
    ).count()
    closed_tickets = Ticket.query.filter_by(status=TicketStatus.CLOSED).count()
    total_categories = Category.query.count()
    active_categories = Category.query.filter_by(is_active=True).count()

    # Users by role
    users_by_role = {}
    for role in UserRole:
        users_by_role[role.value] = User.query.filter_by(role=role).count()

    # Tickets by status
    tickets_by_status = {}
    for status in TicketStatus:
        tickets_by_status[status.value] = Ticket.query.filter_by(status=status).count()

    # Tickets by priority - ACTIVE tickets only (excluding closed/canceled)
    from app.models.ticket import TicketPriority
    open_statuses = [
        TicketStatus.NEW,
        TicketStatus.ASSIGNED,
        TicketStatus.IN_PROGRESS,
        TicketStatus.ON_HOLD,
        TicketStatus.PENDING_SIGNOFF
    ]
    tickets_by_priority = {}
    for priority in TicketPriority:
        tickets_by_priority[priority.value] = Ticket.query.filter(
            Ticket.priority == priority,
            Ticket.status.in_(open_statuses)
        ).count()

    return jsonify({
        "users": {
            "total": total_users,
            "active": active_users,
            "by_role": users_by_role
        },
        "companies": {
            "total": total_companies,
            "active": active_companies
        },
        "tickets": {
            "total": total_tickets,
            "active": open_tickets,
            "open": open_tickets,
            "closed": closed_tickets,
            "by_status": tickets_by_status
        },
        "by_status": tickets_by_status,
        "by_priority": tickets_by_priority,
        "categories": {
            "total": total_categories,
            "active": active_categories
        }
    }), 200


# ====================
# COMPANIES CRUD
# ====================


@admin_bp.get("/companies")
@login_required
@admin_required
def list_companies():
    """
    List all companies with pagination.

    Query Parameters:
        page: Page number (default: 1)
        limit: Items per page (default: 20)
        search: Search by name
        status: Filter by status (active/inactive)
    """
    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 20)), 100)
    search = request.args.get("search", "")
    status = request.args.get("status", "")

    query = Company.query

    if search:
        query = query.filter(Company.name.ilike(f"%{search}%"))

    if status == "active":
        query = query.filter_by(is_active=True)
    elif status == "inactive":
        query = query.filter_by(is_active=False)

    total = query.count()
    companies = query.order_by(Company.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    # Build response with users_count and tickets_count
    companies_data = []
    for c in companies:
        company_dict = c.to_dict()
        company_dict["users_count"] = User.query.filter_by(company_id=c.id).count()
        company_dict["tickets_count"] = Ticket.query.filter_by(
            company_id=c.id,
            status=TicketStatus.CLOSED
        ).count()
        companies_data.append(company_dict)

    return jsonify({
        "data": companies_data,
        "total": total,
        "page": page,
        "limit": limit
    }), 200


@admin_bp.post("/companies")
@login_required
@admin_required
def create_company():
    """
    Create a new company.

    Request JSON:
        {
            "name": "Acme Corporation",
            "service_type": "software|hardware",
            "address": "123 Main St",
            "contact_info": "Phone: +1234567890"
        }
    """
    data = request.get_json()

    if not data.get("name"):
        return jsonify({"error": "Company name is required"}), 400

    if not data.get("service_type") or data["service_type"] not in ["software", "hardware"]:
        return jsonify({"error": "Valid service_type is required (software or hardware)"}), 400

    # Check for duplicate name
    existing = Company.query.filter(Company.name.ilike(data["name"])).first()
    if existing:
        return jsonify({"error": "Company with this name already exists"}), 409

    company = Company(
        name=data["name"],
        service_type=data["service_type"],
        address=data.get("address", ""),
        contact_info=data.get("contact_info", ""),
        is_active=True
    )
    db.session.add(company)
    db.session.flush()

    create_audit_log(
        actor_id=current_user.id,
        action="company.created",
        target_type="company",
        target_id=company.id,
        new_values={"name": company.name, "service_type": company.service_type}
    )

    db.session.commit()

    # Broadcast real-time update to admin dashboards
    broadcast_company_updated()
    broadcast_admin_stats_updated()

    return jsonify(company.to_dict()), 201


@admin_bp.get("/companies/<int:company_id>")
@login_required
@admin_required
def get_company(company_id: int):
    """Get company details with stats."""
    company = Company.query.get(company_id)
    if not company:
        return jsonify({"error": "Company not found"}), 404

    result = company.to_dict()
    result["stats"] = {
        "users": User.query.filter_by(company_id=company_id).count(),
        "active_users": User.query.filter_by(company_id=company_id, is_active=True).count(),
        "tickets": Ticket.query.filter_by(company_id=company_id).count(),
        "open_tickets": Ticket.query.filter(
            Ticket.company_id == company_id,
            Ticket.status.in_([TicketStatus.NEW, TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS])
        ).count()
    }

    return jsonify(result), 200


@admin_bp.put("/companies/<int:company_id>")
@login_required
@admin_required
def update_company(company_id: int):
    """Update company details."""
    company = Company.query.get(company_id)
    if not company:
        return jsonify({"error": "Company not found"}), 404

    data = request.get_json()
    old_values = {}
    new_values = {}

    if "name" in data and data["name"] != company.name:
        old_values["name"] = company.name
        company.name = data["name"]
        new_values["name"] = data["name"]

    if "service_type" in data and data["service_type"] in ["software", "hardware"]:
        if data["service_type"] != company.service_type:
            old_values["service_type"] = company.service_type
            company.service_type = data["service_type"]
            new_values["service_type"] = data["service_type"]

    if "address" in data:
        old_values["address"] = company.address
        company.address = data["address"]
        new_values["address"] = data["address"]

    if "contact_info" in data:
        old_values["contact_info"] = company.contact_info
        company.contact_info = data["contact_info"]
        new_values["contact_info"] = data["contact_info"]

    if old_values:
        create_audit_log(
            actor_id=current_user.id,
            action="company.updated",
            target_type="company",
            target_id=company.id,
            old_values=old_values,
            new_values=new_values
        )

    db.session.commit()
    return jsonify(company.to_dict()), 200


@admin_bp.put("/companies/<int:company_id>/status")
@login_required
@admin_required
def update_company_status(company_id: int):
    """
    Suspend or activate a company.

    Request JSON:
        {
            "is_active": true|false,
            "reason": "Optional reason for suspension"
        }
    """
    company = Company.query.get(company_id)
    if not company:
        return jsonify({"error": "Company not found"}), 404

    data = request.get_json()
    if "is_active" not in data:
        return jsonify({"error": "is_active field is required"}), 400

    old_status = company.is_active
    new_status = bool(data["is_active"])

    if old_status != new_status:
        company.is_active = new_status

        action = "company.activated" if new_status else "company.suspended"
        create_audit_log(
            actor_id=current_user.id,
            action=action,
            target_type="company",
            target_id=company.id,
            old_values={"is_active": old_status},
            new_values={"is_active": new_status},
            note=data.get("reason", "")
        )

        db.session.commit()

        # Broadcast real-time update to admin dashboards
        broadcast_company_updated()
        broadcast_admin_stats_updated()

    return jsonify({
        "id": company.id,
        "name": company.name,
        "is_active": company.is_active,
        "message": f"Company {'activated' if new_status else 'suspended'} successfully"
    }), 200

    # Note: broadcast is called before return above due to indentation



@admin_bp.get("/companies/<int:company_id>/tickets/stats")
@login_required
@admin_required
def get_company_ticket_stats(company_id: int):
    """
    Get detailed ticket statistics for a specific company.

    Returns ticket counts by status, average resolution time,
    and recent ticket activity.

    Args:
        company_id: Company ID

    Returns:
        200: Detailed ticket stats for the company
        404: Company not found
    """
    from datetime import datetime, timedelta
    from sqlalchemy import func

    company = Company.query.get(company_id)
    if not company:
        return jsonify({"error": "Company not found"}), 404

    # Total tickets
    total_tickets = Ticket.query.filter_by(company_id=company_id).count()

    # Tickets by status
    tickets_by_status = {}
    for status in TicketStatus:
        tickets_by_status[status.value] = Ticket.query.filter_by(
            company_id=company_id, status=status
        ).count()

    # Open tickets (excluding closed/canceled)
    open_statuses = [
        TicketStatus.NEW,
        TicketStatus.ASSIGNED,
        TicketStatus.IN_PROGRESS,
        TicketStatus.ON_HOLD,
        TicketStatus.PENDING_SIGNOFF,
    ]
    open_tickets = Ticket.query.filter(
        Ticket.company_id == company_id,
        Ticket.status.in_(open_statuses)
    ).count()

    # Closed/Canceled tickets
    closed_tickets = tickets_by_status.get("closed", 0)
    canceled_tickets = tickets_by_status.get("canceled", 0)

    # Recent activity (last 7 days)
    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_tickets = Ticket.query.filter(
        Ticket.company_id == company_id,
        Ticket.created_at >= week_ago
    ).count()

    # Average handle time for closed tickets (in hours)
    closed_tickets_data = Ticket.query.filter(
        Ticket.company_id == company_id,
        Ticket.status == TicketStatus.CLOSED
    ).all()

    avg_handle_time = None
    if closed_tickets_data:
        handle_times = []
        for t in closed_tickets_data:
            if t.updated_at and t.created_at:
                diff = (t.updated_at - t.created_at).total_seconds() / 3600
                handle_times.append(diff)
        if handle_times:
            avg_handle_time = round(sum(handle_times) / len(handle_times), 2)

    return jsonify({
        "company_id": company_id,
        "company_name": company.name,
        "stats": {
            "total": total_tickets,
            "open": open_tickets,
            "closed": closed_tickets,
            "canceled": canceled_tickets,
            "by_status": tickets_by_status,
            "recent_7_days": recent_tickets,
            "avg_handle_time_hours": avg_handle_time,
        }
    }), 200


# ====================
# USERS CRUD
# ====================


@admin_bp.get("/users")
@login_required
@admin_required
def list_users():
    """
    List all users with pagination.

    Query Parameters:
        page: Page number (default: 1)
        limit: Items per page (default: 20)
        search: Search by name or email
        role: Filter by role
        status: Filter by status (active/inactive)
        company_id: Filter by company
    """
    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 20)), 100)
    search = request.args.get("search", "")
    role = request.args.get("role", "")
    status = request.args.get("status", "")
    company_id = request.args.get("company_id", "")

    query = User.query

    if search:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )

    if role:
        try:
            query = query.filter_by(role=UserRole(role))
        except ValueError:
            pass

    if status == "active":
        query = query.filter_by(is_active=True)
    elif status == "inactive":
        query = query.filter_by(is_active=False)

    if company_id:
        query = query.filter_by(company_id=int(company_id))

    total = query.count()
    users = query.order_by(User.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    # Build response with company_name
    users_data = []
    for u in users:
        user_dict = u.to_dict()
        if u.company_id:
            company = Company.query.get(u.company_id)
            user_dict["company_name"] = company.name if company else None
        else:
            user_dict["company_name"] = None
        users_data.append(user_dict)

    return jsonify({
        "data": users_data,
        "total": total,
        "page": page,
        "limit": limit
    }), 200


@admin_bp.post("/users")
@login_required
@admin_required
def create_user():
    """
    Create a new user.

    Request JSON:
        {
            "full_name": "John Doe",
            "email": "john@example.com",
            "password": "SecurePass123",
            "role": "customer|technician|service_manager|system_admin",
            "company_id": 1,
            "phone": "+1234567890"
        }
    """
    data = request.get_json()

    required = ["full_name", "email", "password", "role", "company_id"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"Missing required field: {field}"}), 400

    # Validate role
    try:
        role = UserRole(data["role"])
    except ValueError:
        return jsonify({"error": "Invalid role"}), 400

    # Check email uniqueness
    existing = User.query.filter_by(email=data["email"].lower()).first()
    if existing:
        return jsonify({"error": "Email already registered"}), 409

    # Verify company exists
    company = Company.query.get(data["company_id"])
    if not company:
        return jsonify({"error": "Company not found"}), 404

    user = User(
        full_name=data["full_name"],
        email=data["email"].lower(),
        password_hash=generate_password_hash(data["password"]),
        role=role,
        company_id=data["company_id"],
        phone=data.get("phone", ""),
        is_active=True
    )
    db.session.add(user)
    db.session.flush()

    create_audit_log(
        actor_id=current_user.id,
        action="user.created",
        target_type="user",
        target_id=user.id,
        new_values={"email": user.email, "role": role.value, "company_id": user.company_id}
    )

    db.session.commit()

    # Broadcast real-time update to admin dashboards
    broadcast_user_updated()
    broadcast_admin_stats_updated()

    return jsonify(user.to_dict()), 201


@admin_bp.get("/users/<int:user_id>")
@login_required
@admin_required
def get_user(user_id: int):
    """Get user details."""
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    result = user.to_dict()

    # Add stats for technicians
    if user.role == UserRole.TECHNICIAN:
        result["stats"] = {
            "assigned_tickets": Ticket.query.filter_by(assigned_to=user_id).count(),
            "active_tickets": Ticket.query.filter(
                Ticket.assigned_to == user_id,
                Ticket.status.in_([TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD])
            ).count(),
            "completed_tickets": Ticket.query.filter(
                Ticket.assigned_to == user_id,
                Ticket.status == TicketStatus.CLOSED
            ).count()
        }

    return jsonify(result), 200


@admin_bp.put("/users/<int:user_id>")
@login_required
@admin_required
def update_user(user_id: int):
    """
    Update user details.

    Request JSON:
        {
            "full_name": "New Name",
            "role": "technician",
            "company_id": 2,
            "phone": "+1234567890",
            "is_active": true
        }
    """
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json()
    old_values = {}
    new_values = {}

    if "full_name" in data and data["full_name"] != user.full_name:
        old_values["full_name"] = user.full_name
        user.full_name = data["full_name"]
        new_values["full_name"] = data["full_name"]

    if "role" in data:
        try:
            new_role = UserRole(data["role"])
            if new_role != user.role:
                old_values["role"] = user.role.value
                user.role = new_role
                new_values["role"] = new_role.value
        except ValueError:
            pass

    if "company_id" in data and data["company_id"] != user.company_id:
        company = Company.query.get(data["company_id"])
        if company:
            old_values["company_id"] = user.company_id
            user.company_id = data["company_id"]
            new_values["company_id"] = data["company_id"]

    if "phone" in data:
        old_values["phone"] = user.phone
        user.phone = data["phone"]
        new_values["phone"] = data["phone"]

    if "is_active" in data:
        old_active = user.is_active
        new_active = bool(data["is_active"])
        if old_active != new_active:
            old_values["is_active"] = old_active
            user.is_active = new_active
            new_values["is_active"] = new_active

    if old_values:
        create_audit_log(
            actor_id=current_user.id,
            action="user.updated",
            target_type="user",
            target_id=user.id,
            old_values=old_values,
            new_values=new_values
        )

    db.session.commit()
    return jsonify(user.to_dict()), 200


@admin_bp.delete("/users/<int:user_id>")
@login_required
@admin_required
def deactivate_user(user_id: int):
    """Deactivate a user (soft delete)."""
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    if user.id == current_user.id:
        return jsonify({"error": "Cannot deactivate yourself"}), 400

    user.is_active = False

    create_audit_log(
        actor_id=current_user.id,
        action="user.deactivated",
        target_type="user",
        target_id=user.id,
        old_values={"is_active": True},
        new_values={"is_active": False}
    )

    db.session.commit()

    # Broadcast real-time update to admin dashboards
    broadcast_user_updated()
    broadcast_admin_stats_updated()

    return jsonify({"message": "User deactivated successfully"}), 200


# ====================
# CATEGORIES CRUD
# ====================


@admin_bp.get("/categories")
@login_required
@admin_required
def list_categories():
    """List all categories."""
    categories = Category.query.order_by(Category.sort_order.asc()).all()
    return jsonify({
        "data": [c.to_dict() for c in categories],
        "total": len(categories)
    }), 200


@admin_bp.post("/categories")
@login_required
@admin_required
def create_category():
    """
    Create a new category.

    Request JSON:
        {
            "name": "Emergency",
            "description": "Urgent issues",
            "priority_default": "critical",
            "sort_order": 1
        }
    """
    data = request.get_json()

    if not data.get("name"):
        return jsonify({"error": "Category name is required"}), 400

    # Check duplicate
    existing = Category.query.filter(Category.name.ilike(data["name"])).first()
    if existing:
        return jsonify({"error": "Category with this name already exists"}), 409

    # Parse priority default
    try:
        priority = PriorityDefault(data.get("priority_default", "medium"))
    except ValueError:
        priority = PriorityDefault.MEDIUM

    category = Category(
        name=data["name"],
        description=data.get("description", ""),
        priority_default=priority,
        sort_order=data.get("sort_order", 0),
        is_active=True
    )
    db.session.add(category)
    db.session.flush()

    create_audit_log(
        actor_id=current_user.id,
        action="category.created",
        target_type="category",
        target_id=category.id,
        new_values={"name": category.name, "priority_default": priority.value}
    )

    db.session.commit()

    # Broadcast real-time update to admin dashboards
    broadcast_category_updated()

    return jsonify(category.to_dict()), 201


@admin_bp.put("/categories/<int:category_id>")
@login_required
@admin_required
def update_category(category_id: int):
    """Update category details."""
    category = Category.query.get(category_id)
    if not category:
        return jsonify({"error": "Category not found"}), 404

    data = request.get_json()
    old_values = {}
    new_values = {}

    if "name" in data and data["name"] != category.name:
        old_values["name"] = category.name
        category.name = data["name"]
        new_values["name"] = data["name"]

    if "description" in data:
        category.description = data["description"]

    if "priority_default" in data:
        try:
            new_priority = PriorityDefault(data["priority_default"])
            if new_priority != category.priority_default:
                old_values["priority_default"] = category.priority_default.value
                category.priority_default = new_priority
                new_values["priority_default"] = new_priority.value
        except ValueError:
            pass

    if "sort_order" in data:
        category.sort_order = int(data["sort_order"])

    if "is_active" in data:
        category.is_active = bool(data["is_active"])

    if old_values:
        create_audit_log(
            actor_id=current_user.id,
            action="category.updated",
            target_type="category",
            target_id=category.id,
            old_values=old_values,
            new_values=new_values
        )

    db.session.commit()
    return jsonify(category.to_dict()), 200


@admin_bp.delete("/categories/<int:category_id>")
@login_required
@admin_required
def delete_category(category_id: int):
    """Delete category if not in use."""
    category = Category.query.get(category_id)
    if not category:
        return jsonify({"error": "Category not found"}), 404

    # Check if in use
    ticket_count = Ticket.query.filter_by(category_id=category_id).count()
    if ticket_count > 0:
        return jsonify({
            "error": f"Cannot delete category - {ticket_count} tickets are using it"
        }), 400

    create_audit_log(
        actor_id=current_user.id,
        action="category.deleted",
        target_type="category",
        target_id=category.id,
        old_values={"name": category.name}
    )

    db.session.delete(category)
    db.session.commit()

    # Broadcast real-time update to admin dashboards
    broadcast_category_updated()

    return jsonify({"message": "Category deleted successfully"}), 200


# ====================
# AUDIT LOGS
# ====================


@admin_bp.get("/audit-logs")
@login_required
@admin_required
def list_audit_logs():
    """
    List audit logs with filters.

    Query Parameters:
        page: Page number (default: 1)
        limit: Items per page (default: 50)
        action: Filter by action type
        target_type: Filter by target type
        date_from: Filter from date (YYYY-MM-DD)
        date_to: Filter to date (YYYY-MM-DD)
    """
    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 50)), 100)
    action_filter = request.args.get("action", "")
    target_type = request.args.get("target_type", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    query = AuditLog.query

    if action_filter:
        query = query.filter(AuditLog.action.ilike(f"%{action_filter}%"))

    if target_type:
        query = query.filter_by(target_type=target_type)

    if date_from:
        try:
            from_date = datetime.strptime(date_from, "%Y-%m-%d")
            query = query.filter(AuditLog.created_at >= from_date)
        except ValueError:
            pass

    if date_to:
        try:
            to_date = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(AuditLog.created_at < to_date)
        except ValueError:
            pass

    total = query.count()
    logs = query.order_by(AuditLog.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    return jsonify({
        "data": [log.to_dict() for log in logs],
        "total": total,
        "page": page,
        "limit": limit
    }), 200


# ====================
# SYSTEM SETTINGS
# ====================

# In-memory settings (in production, use a Settings model/table)
_SYSTEM_SETTINGS = {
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
    "max_attachment_size_mb": 10,
}


@admin_bp.get("/settings")
@login_required
@admin_required
def get_settings():
    """
    Get all system settings.

    Returns:
        200: All settings as key-value pairs
    """
    return jsonify({
        "data": _SYSTEM_SETTINGS.copy(),
        "message": "System settings retrieved"
    }), 200


@admin_bp.put("/settings")
@login_required
@admin_required
def update_settings():
    """
    Update system settings.

    Request JSON:
        {
            "setting_key": "new_value",
            ...
        }

    Only provided keys are updated. Unknown keys are ignored.

    Returns:
        200: Updated settings
        400: Invalid value type
    """
    data = request.get_json() or {}

    updated = {}
    for key, value in data.items():
        if key in _SYSTEM_SETTINGS:
            # Type validation
            expected_type = type(_SYSTEM_SETTINGS[key])
            if not isinstance(value, expected_type):
                return jsonify({
                    "error": f"Invalid type for {key}: expected {expected_type.__name__}"
                }), 400
            _SYSTEM_SETTINGS[key] = value
            updated[key] = value

    if updated:
        create_audit_log(
            actor_id=current_user.id,
            action="settings.updated",
            target_type="settings",
            target_id=0,
            old_values={k: _SYSTEM_SETTINGS[k] for k in updated.keys()},
            new_values=updated
        )
        db.session.commit()

    return jsonify({
        "data": _SYSTEM_SETTINGS.copy(),
        "updated": list(updated.keys()),
        "message": f"Updated {len(updated)} setting(s)"
    }), 200
