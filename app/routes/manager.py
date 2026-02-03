"""
Manager API routes blueprint.

Endpoints:
- GET /api/manager/stats - Dashboard statistics
- GET /api/manager/tickets/unassigned - List unassigned tickets
- PUT /api/manager/tickets/:id/priority - Override ticket priority
- PUT /api/manager/tickets/:id/assign - Assign ticket to technician
- GET /api/manager/team - List technicians in company
- GET /api/manager/team/:id - Get technician details with stats
- GET /api/manager/team/:id/tickets - List technician's tickets
- GET /api/manager/recent-activity - Recent ticket activities for dashboard
"""

import json
from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.models.audit_log import AuditLog, AuditVisibility
from app.models.notification import Notification
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import User, UserRole
from app.routes.socket_events import broadcast_notification, broadcast_manager_update

manager_bp = Blueprint("manager", __name__)


def manager_required(f):
    """Decorator to require service_manager or system_admin role."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"error": "Unauthorized"}), 401
        if current_user.role not in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
            return jsonify({"error": "Forbidden - Manager access required"}), 403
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
) -> None:
    """Create an audit log entry."""
    audit = AuditLog(
        actor_id=actor_id,
        visibility=AuditVisibility.PUBLIC,
        action=action,
        target_type=target_type,
        target_id=target_id,
        old_values=json.dumps(old_values) if old_values else None,
        new_values=json.dumps(new_values) if new_values else None,
        note=note,
    )
    db.session.add(audit)


def create_notification(
    company_id: int,
    user_id: int,
    ticket_id: int,
    notification_type: str,
    title: str,
    message: str,
) -> None:
    """Create a notification for a user."""
    notification = Notification(
        company_id=company_id,
        user_id=user_id,
        ticket_id=ticket_id,
        type=notification_type,
        title=title,
        message=message,
    )
    db.session.add(notification)


# ====================
# DASHBOARD STATS
# ====================


@manager_bp.get("/stats")
@login_required
@manager_required
def get_stats():
    """
    Get manager dashboard statistics.

    Returns stats for tickets and team within the manager's company.
    System admins see all data.
    """
    # Determine company filter
    # SERVICE_MANAGER and SYSTEM_ADMIN are system owners - they see ALL data
    if current_user.role in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
        company_filter = {}
        ticket_company_filter = True  # No filter for system owners
    else:
        company_filter = {"company_id": current_user.company_id}
        ticket_company_filter = Ticket.company_id == current_user.company_id

    # Ticket stats
    total_tickets = Ticket.query.filter(ticket_company_filter).count() if current_user.role in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER] else Ticket.query.filter_by(**company_filter).count()

    new_tickets = Ticket.query.filter_by(status=TicketStatus.NEW, **company_filter).count()
    in_progress = Ticket.query.filter_by(status=TicketStatus.IN_PROGRESS, **company_filter).count()
    pending_signoff = Ticket.query.filter_by(status=TicketStatus.PENDING_SIGNOFF, **company_filter).count()
    on_hold = Ticket.query.filter_by(status=TicketStatus.ON_HOLD, **company_filter).count()

    # Unassigned tickets (new without assigned_to)
    unassigned = Ticket.query.filter(
        Ticket.status == TicketStatus.NEW,
        Ticket.assigned_to.is_(None)
    ).count()

    # Team stats - system owners see all technicians
    if current_user.role in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
        technicians = User.query.filter_by(role=UserRole.TECHNICIAN, is_active=True).count()
    else:
        technicians = User.query.filter_by(
            company_id=current_user.company_id,
            role=UserRole.TECHNICIAN,
            is_active=True
        ).count()

    # Tickets by priority
    priority_stats = {}
    for priority in TicketPriority:
        if current_user.role in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
            count = Ticket.query.filter_by(priority=priority).filter(
                Ticket.status.in_([TicketStatus.NEW, TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS])
            ).count()
        else:
            count = Ticket.query.filter_by(priority=priority, **company_filter).filter(
                Ticket.status.in_([TicketStatus.NEW, TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS])
            ).count()
        priority_stats[priority.value] = count

    # Avg resolution time (last 30 days, closed tickets)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    closed_tickets = Ticket.query.filter(
        Ticket.status == TicketStatus.CLOSED,
        Ticket.updated_at >= thirty_days_ago
    )
    if current_user.role not in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
        closed_tickets = closed_tickets.filter_by(**company_filter)

    closed_list = closed_tickets.all()
    if closed_list:
        total_hours = sum(
            (t.updated_at - t.created_at).total_seconds() / 3600
            for t in closed_list
        )
        avg_resolution_hours = round(total_hours / len(closed_list), 1)
    else:
        avg_resolution_hours = 0

    # SLA Metrics - Tickets approaching/past due
    now = datetime.utcnow()
    open_status_list = [TicketStatus.NEW, TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD]

    # Response SLA breached (response_due_at < now and still not acknowledged)
    response_sla_query = Ticket.query.filter(
        Ticket.status.in_([TicketStatus.NEW]),  # Still unassigned
        Ticket.response_due_at < now
    )
    if current_user.role not in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
        response_sla_query = response_sla_query.filter_by(**company_filter)
    response_sla_breached = response_sla_query.count()

    # Resolution SLA breached (resolution_due_at < now and still open)
    resolution_sla_query = Ticket.query.filter(
        Ticket.status.in_(open_status_list),
        Ticket.resolution_due_at < now
    )
    if current_user.role not in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
        resolution_sla_query = resolution_sla_query.filter_by(**company_filter)
    resolution_sla_breached = resolution_sla_query.count()

    # SLA at risk (due within next 2 hours)
    sla_at_risk_deadline = now + timedelta(hours=2)
    sla_at_risk_query = Ticket.query.filter(
        Ticket.status.in_(open_status_list),
        Ticket.resolution_due_at > now,
        Ticket.resolution_due_at <= sla_at_risk_deadline
    )
    if current_user.role not in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
        sla_at_risk_query = sla_at_risk_query.filter_by(**company_filter)
    sla_at_risk = sla_at_risk_query.count()

    # User ticket status breakdown (tickets per status)
    tickets_by_status = {}
    for status in TicketStatus:
        if current_user.role in [UserRole.SYSTEM_ADMIN, UserRole.SERVICE_MANAGER]:
            count = Ticket.query.filter_by(status=status).count()
        else:
            count = Ticket.query.filter_by(status=status, **company_filter).count()
        tickets_by_status[status.value] = count

    return jsonify({
        "tickets": {
            "total": total_tickets,
            "unassigned": unassigned,
            "new": new_tickets,
            "in_progress": in_progress,
            "pending_signoff": pending_signoff,
            "on_hold": on_hold,
            "by_priority": priority_stats,
            "by_status": tickets_by_status
        },
        "team": {
            "total": technicians,  # BUG-018 FIX: Frontend expects "total" not "technicians"
            "technicians": technicians,  # Keep for backward compatibility
            "on_duty": technicians,  # Assume all active technicians are on duty
            "efficiency": 85  # Placeholder - calculate from actual data in future
        },
        "performance": {
            "avg_resolution_hours": avg_resolution_hours,
            "closed_last_30_days": len(closed_list) if closed_list else 0
        },
        "sla_metrics": {
            "response_sla_breached": response_sla_breached,
            "resolution_sla_breached": resolution_sla_breached,
            "total_sla_breached": response_sla_breached + resolution_sla_breached,
            "at_risk": sla_at_risk
        }
    }), 200


# ====================
# ALL TICKETS
# ====================


@manager_bp.get("/tickets/all")
@login_required
@manager_required
def list_all_tickets():
    """
    List all tickets in the system for managers/admins.

    Query Parameters:
        status: Filter by status (comma-separated)
        priority: Filter by priority (comma-separated)
        technician_id: Filter by assigned technician
        search: Search by ticket ID or subject
        date_from: Filter by created_at >= date (YYYY-MM-DD)
        date_to: Filter by created_at <= date (YYYY-MM-DD)
        sort_by: Sort field (created_at, closed_at, priority, status)
        sort_order: asc or desc
        page: Page number
        limit: Items per page (max 100)
    """
    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 20)), 100)

    # Filters
    status_filter = request.args.get("status", "")
    priority_filter = request.args.get("priority", "")
    technician_id = request.args.get("technician_id", "")
    search = request.args.get("search", "").strip()
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    sort_by = request.args.get("sort_by", "created_at")
    sort_order = request.args.get("sort_order", "desc")

    # Base query - managers/admins see ALL tickets
    query = Ticket.query

    # Apply status filter
    if status_filter:
        statuses = []
        for s in status_filter.split(","):
            try:
                statuses.append(TicketStatus(s.strip()))
            except ValueError:
                pass
        if statuses:
            query = query.filter(Ticket.status.in_(statuses))

    # Apply priority filter
    if priority_filter:
        priorities = []
        for p in priority_filter.split(","):
            try:
                priorities.append(TicketPriority(p.strip()))
            except ValueError:
                pass
        if priorities:
            query = query.filter(Ticket.priority.in_(priorities))

    # Apply technician filter
    if technician_id:
        query = query.filter(Ticket.assigned_to == int(technician_id))

    # Apply search filter (ticket ID or subject)
    if search:
        if search.isdigit():
            query = query.filter(Ticket.id == int(search))
        else:
            query = query.filter(Ticket.subject.ilike(f"%{search}%"))

    # Apply date range filter
    if date_from:
        try:
            from_date = datetime.strptime(date_from, "%Y-%m-%d")
            query = query.filter(Ticket.created_at >= from_date)
        except ValueError:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Ticket.created_at < to_date)
        except ValueError:
            pass

    # Apply sorting
    sort_columns = {
        "created_at": Ticket.created_at,
        "closed_at": Ticket.closed_at,
        "priority": Ticket.priority,
        "status": Ticket.status,
        "id": Ticket.id,
    }
    sort_col = sort_columns.get(sort_by, Ticket.created_at)
    if sort_order == "asc":
        query = query.order_by(sort_col.asc())
    else:
        query = query.order_by(sort_col.desc())

    # Pagination
    total = query.count()
    tickets = query.offset((page - 1) * limit).limit(limit).all()

    # Build response with resolution time calculation
    ticket_list = []
    now = datetime.utcnow()

    for ticket in tickets:
        # Calculate resolution time
        resolution_time = None
        resolution_time_display = None
        sla_status = None  # "on_time", "breached", or None (not closed)

        if ticket.status == TicketStatus.CLOSED and ticket.closed_at:
            delta = ticket.closed_at - ticket.created_at
            total_hours = delta.total_seconds() / 3600
            days = int(total_hours // 24)
            hours = int(total_hours % 24)
            resolution_time = total_hours
            resolution_time_display = f"{days}d {hours}h" if days > 0 else f"{hours}h"

            # Compare with SLA
            if ticket.resolution_due_at:
                sla_status = "on_time" if ticket.closed_at <= ticket.resolution_due_at else "breached"

        # Get technician name
        technician_name = None
        if ticket.technician:
            technician_name = ticket.technician.full_name

        ticket_list.append({
            "id": ticket.id,
            "subject": ticket.subject,
            "priority": ticket.priority.value,
            "status": ticket.status.value,
            "technician_id": ticket.assigned_to,
            "technician_name": technician_name,
            "created_at": ticket.created_at.isoformat() + "Z" if ticket.created_at else None,
            "closed_at": ticket.closed_at.isoformat() + "Z" if ticket.closed_at else None,
            "resolution_due_at": ticket.resolution_due_at.isoformat() + "Z" if ticket.resolution_due_at else None,
            "resolution_time_hours": resolution_time,
            "resolution_time_display": resolution_time_display,
            "sla_status": sla_status,
        })

    # Get technicians for filter dropdown
    technicians = User.query.filter_by(
        role=UserRole.TECHNICIAN,
        is_active=True
    ).all()

    technician_options = [
        {"id": t.id, "name": t.full_name}
        for t in technicians
    ]

    return jsonify({
        "tickets": ticket_list,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit
        },
        "filters": {
            "technicians": technician_options,
            "statuses": [s.value for s in TicketStatus],
            "priorities": [p.value for p in TicketPriority]
        }
    }), 200


# ====================
# UNASSIGNED TICKETS
# ====================


@manager_bp.get("/tickets/unassigned")
@login_required
@manager_required
def list_unassigned_tickets():
    """
    List unassigned tickets.

    Query Parameters:
        priority: Filter by priority
        category_id: Filter by category
        page: Page number
        limit: Items per page
    """
    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 20)), 100)
    priority = request.args.get("priority", "")
    category_id = request.args.get("category_id", "")

    query = Ticket.query.filter(
        Ticket.status == TicketStatus.NEW,
        Ticket.assigned_to.is_(None)
    )

    # SERVICE_MANAGER and SYSTEM_ADMIN are system owners - they see ALL unassigned tickets

    if priority:
        try:
            query = query.filter_by(priority=TicketPriority(priority))
        except ValueError:
            pass

    if category_id:
        query = query.filter_by(category_id=int(category_id))

    # Order by priority (critical first) then created_at
    query = query.order_by(Ticket.priority.desc(), Ticket.created_at.asc())

    total = query.count()
    tickets = query.offset((page - 1) * limit).limit(limit).all()

    return jsonify({
        "data": [t.to_dict(include_relations=True) for t in tickets],
        "total": total,
        "page": page,
        "limit": limit
    }), 200


# ====================
# PRIORITY OVERRIDE
# ====================


@manager_bp.put("/tickets/<int:ticket_id>/priority")
@login_required
@manager_required
def override_priority(ticket_id: int):
    """
    Override ticket priority.

    Request JSON:
        {
            "priority": "critical|high|medium|low",
            "reason": "Optional reason for override"
        }
    """
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Check access - system owners can access all tickets
    # No restriction for SERVICE_MANAGER since they are system owners

    data = request.get_json()
    if not data.get("priority"):
        return jsonify({"error": "Priority is required"}), 400

    try:
        new_priority = TicketPriority(data["priority"])
    except ValueError:
        return jsonify({"error": "Invalid priority value"}), 400

    old_priority = ticket.priority
    if old_priority == new_priority:
        return jsonify({"message": "Priority unchanged"}), 200

    ticket.priority = new_priority

    create_audit_log(
        actor_id=current_user.id,
        action="ticket.priority_changed",
        target_type="ticket",
        target_id=ticket.id,
        old_values={"priority": old_priority.value},
        new_values={"priority": new_priority.value},
        note=data.get("reason", "")
    )

    # Notify assigned technician if exists
    if ticket.assigned_to:
        create_notification(
            company_id=ticket.company_id,
            user_id=ticket.assigned_to,
            ticket_id=ticket.id,
            notification_type="priority_changed",
            title="Priority Changed",
            message=f"#{ticket.id} priority changed to {new_priority.value}"
        )
        broadcast_notification(ticket.assigned_to, {
            "type": "priority_changed",
            "title": "Priority Changed",
            "message": f"#{ticket.id} priority changed to {new_priority.value}",
            "ticket_id": ticket.id
        })

    db.session.commit()

    # Broadcast dashboard update to managers
    broadcast_manager_update(ticket.company_id, "ticket_updated", {
        "ticket_id": ticket.id,
        "priority": new_priority.value
    })

    return jsonify({
        "id": ticket.id,
        "priority": new_priority.value,
        "message": f"Priority updated to {new_priority.value}"
    }), 200


# ====================
# TICKET ASSIGNMENT
# ====================


@manager_bp.put("/tickets/<int:ticket_id>/assign")
@login_required
@manager_required
def assign_ticket(ticket_id: int):
    """
    Assign ticket to a technician.

    Request JSON:
        {
            "technician_id": 123,
            "note": "Optional assignment note"
        }
    """
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Check access - system owners can access all tickets
    # No restriction for SERVICE_MANAGER since they are system owners

    data = request.get_json()
    technician_id = data.get("technician_id")

    if not technician_id:
        return jsonify({"error": "technician_id is required"}), 400

    # Validate ticket is not already assigned
    if ticket.assigned_to is not None:
        return jsonify({"error": "Ticket has already been assigned"}), 400
    if ticket.status != TicketStatus.NEW:
        return jsonify({"error": "Only new tickets can be assigned"}), 400

    # Verify technician exists and is active
    technician = User.query.get(technician_id)
    if not technician:
        return jsonify({"error": "Technician not found"}), 404
    if technician.role != UserRole.TECHNICIAN:
        return jsonify({"error": "User is not a technician"}), 400
    if not technician.is_active:
        return jsonify({"error": "Technician is not active"}), 400

    # Update ticket
    old_values = {
        "status": ticket.status.value,
        "assigned_to": ticket.assigned_to
    }
    ticket.assigned_to = technician_id
    if ticket.status == TicketStatus.NEW:
        ticket.status = TicketStatus.ASSIGNED
    new_values = {
        "status": ticket.status.value,
        "assigned_to": technician_id
    }

    create_audit_log(
        actor_id=current_user.id,
        action="ticket.assigned",
        target_type="ticket",
        target_id=ticket.id,
        old_values=old_values,
        new_values=new_values,
        note=data.get("note", "")
    )

    # Notify technician
    create_notification(
        company_id=ticket.company_id,
        user_id=technician_id,
        ticket_id=ticket.id,
        notification_type="ticket_assigned",
        title="Ticket Assigned",
        message=f"#{ticket.id} - {ticket.subject} has been assigned to you"
    )
    broadcast_notification(technician_id, {
        "type": "ticket_assigned",
        "title": "Ticket Assigned",
        "message": f"#{ticket.id} - {ticket.subject}",
        "ticket_id": ticket.id
    })

    # Notify customer
    create_notification(
        company_id=ticket.company_id,
        user_id=ticket.customer_id,
        ticket_id=ticket.id,
        notification_type="ticket_assigned",
        title="Technician Assigned",
        message=f"#{ticket.id} - {technician.full_name} has been assigned to your ticket"
    )
    broadcast_notification(ticket.customer_id, {
        "type": "ticket_assigned",
        "title": "Technician Assigned",
        "message": f"{technician.full_name} assigned to #{ticket.id}",
        "ticket_id": ticket.id
    })

    db.session.commit()

    # Broadcast dashboard refresh to managers (proper room targeting)
    broadcast_manager_update(ticket.company_id, "ticket_updated", {
        "id": ticket.id,
        "ticket_id": ticket.id,
        "status": ticket.status.value,
        "assigned_to": technician_id
    })

    return jsonify({
        "id": ticket.id,
        "status": ticket.status.value,
        "assigned_to": technician_id,
        "technician_name": technician.full_name,
        "message": f"Ticket assigned to {technician.full_name}"
    }), 200


# ====================
# TEAM MANAGEMENT
# ====================


@manager_bp.get("/team")
@login_required
@manager_required
def list_team():
    """
    List technicians in the manager's company.

    Query Parameters:
        status: Filter by user status (active/inactive)
        sort: Sort by (name, tickets, rating)
    """
    status = request.args.get("status", "active")
    sort_by = request.args.get("sort", "name")

    query = User.query.filter_by(role=UserRole.TECHNICIAN)

    # SERVICE_MANAGER is a system owner - they see all technicians
    # No company filter for system owners

    if status == "active":
        query = query.filter_by(is_active=True)
    elif status == "inactive":
        query = query.filter_by(is_active=False)

    technicians = query.all()

    # Build result with stats
    result = []
    for tech in technicians:
        active_tickets = Ticket.query.filter(
            Ticket.assigned_to == tech.id,
            Ticket.status.in_([TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD])
        ).count()

        completed_tickets = Ticket.query.filter(
            Ticket.assigned_to == tech.id,
            Ticket.status == TicketStatus.CLOSED
        ).count()

        result.append({
            "id": tech.id,
            "full_name": tech.full_name,
            "email": tech.email,
            "phone": tech.phone,
            "avatar_url": tech.avatar_url,
            "is_active": tech.is_active,
            "stats": {
                "active_tickets": active_tickets,
                "completed_tickets": completed_tickets,
                "total_tickets": active_tickets + completed_tickets
            }
        })

    # Sort
    if sort_by == "name":
        result.sort(key=lambda x: x["full_name"])
    elif sort_by == "tickets":
        result.sort(key=lambda x: x["stats"]["active_tickets"], reverse=True)

    return jsonify({
        "data": result,
        "total": len(result)
    }), 200


@manager_bp.get("/team/<int:technician_id>")
@login_required
@manager_required
def get_technician(technician_id: int):
    """Get technician details with stats."""
    tech = User.query.get(technician_id)
    if not tech:
        return jsonify({"error": "Technician not found"}), 404

    if tech.role != UserRole.TECHNICIAN:
        return jsonify({"error": "User is not a technician"}), 400

    # Access check - system owners can view all technicians
    # No restriction for system owners

    # Calculate stats
    active_tickets = Ticket.query.filter(
        Ticket.assigned_to == tech.id,
        Ticket.status.in_([TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD])
    ).count()

    pending_signoff = Ticket.query.filter(
        Ticket.assigned_to == tech.id,
        Ticket.status == TicketStatus.PENDING_SIGNOFF
    ).count()

    completed_tickets = Ticket.query.filter(
        Ticket.assigned_to == tech.id,
        Ticket.status == TicketStatus.CLOSED
    ).count()

    # Avg resolution time
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    closed_recent = Ticket.query.filter(
        Ticket.assigned_to == tech.id,
        Ticket.status == TicketStatus.CLOSED,
        Ticket.updated_at >= thirty_days_ago
    ).all()

    if closed_recent:
        total_hours = sum(
            (t.updated_at - t.created_at).total_seconds() / 3600
            for t in closed_recent
        )
        avg_resolution_hours = round(total_hours / len(closed_recent), 1)
    else:
        avg_resolution_hours = 0

    return jsonify({
        "id": tech.id,
        "full_name": tech.full_name,
        "email": tech.email,
        "phone": tech.phone,
        "avatar_url": tech.avatar_url,
        "is_active": tech.is_active,
        "created_at": tech.created_at.isoformat() + "Z",
        "stats": {
            "active_tickets": active_tickets,
            "pending_signoff": pending_signoff,
            "completed_tickets": completed_tickets,
            "avg_resolution_hours": avg_resolution_hours
        }
    }), 200


@manager_bp.get("/team/<int:technician_id>/tickets")
@login_required
@manager_required
def get_technician_tickets(technician_id: int):
    """
    List technician's tickets.

    Query Parameters:
        status: Filter by status
        page: Page number
        limit: Items per page
    """
    tech = User.query.get(technician_id)
    if not tech or tech.role != UserRole.TECHNICIAN:
        return jsonify({"error": "Technician not found"}), 404

    # Access check - system owners can view all technician tickets
    # No restriction for system owners

    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 20)), 100)
    status = request.args.get("status", "")

    query = Ticket.query.filter_by(assigned_to=technician_id)

    if status:
        try:
            query = query.filter_by(status=TicketStatus(status))
        except ValueError:
            pass

    query = query.order_by(Ticket.updated_at.desc())

    total = query.count()
    tickets = query.offset((page - 1) * limit).limit(limit).all()

    return jsonify({
        "data": [t.to_dict(include_relations=True) for t in tickets],
        "total": total,
        "page": page,
        "limit": limit
    }), 200


# ====================
# BUG-020: RECENT ACTIVITY
# ====================

@manager_bp.get("/recent-activity")
@login_required
@manager_required
def get_recent_activity():
    """
    Get recent ticket activities for dashboard.

    Returns recent ticket-related activities (created, claimed, status changes, closed).
    Only shows ticket activities, not audit logs.

    Query Parameters:
        limit: Number of activities to return (default: 10, max: 50)
    """
    limit = min(int(request.args.get("limit", 10)), 50)

    # Get recent audit logs for ticket activities only
    # Filter by ticket-related actions
    ticket_actions = [
        "ticket.created",
        "ticket.claimed",
        "ticket.status_changed",
        "ticket.assigned",
        "ticket.priority_changed",
        "ticket.closed",
        "ticket.canceled"
    ]

    query = AuditLog.query.filter(
        AuditLog.target_type == "ticket",
        AuditLog.action.in_(ticket_actions),
        AuditLog.visibility == AuditVisibility.PUBLIC
    ).order_by(AuditLog.created_at.desc()).limit(limit)

    activities = query.all()

    result = []
    for activity in activities:
        # Get ticket info
        ticket = Ticket.query.get(activity.target_id)
        ticket_subject = ticket.subject if ticket else f"Ticket #{activity.target_id}"

        # Get actor info
        actor = User.query.get(activity.actor_id)
        actor_name = actor.full_name if actor else "System"

        # Format action description
        action_map = {
            "ticket.created": "created ticket",
            "ticket.claimed": "claimed ticket",
            "ticket.status_changed": "updated status",
            "ticket.assigned": "assigned ticket",
            "ticket.priority_changed": "changed priority",
            "ticket.closed": "closed ticket",
            "ticket.canceled": "canceled ticket"
        }
        action_desc = action_map.get(activity.action, activity.action)

        result.append({
            "id": activity.id,
            "action": activity.action,
            "action_description": action_desc,
            "actor_name": actor_name,
            "ticket_id": activity.target_id,
            "ticket_subject": ticket_subject,
            "old_values": activity.old_values,
            "new_values": activity.new_values,
            "note": activity.note,
            "created_at": activity.created_at.isoformat() if activity.created_at else None
        })

    return jsonify({
        "data": result,
        "total": len(result)
    }), 200


@manager_bp.get("/chart-data")
@login_required
@manager_required
def get_chart_data():
    """
    Get chart data for dashboard.

    BUG-019 FIX: Returns flexible data for charts with automatic axis scaling.
    X-axis is based on actual ticket counts.
    """
    # Tickets by status for chart
    status_data = {}
    for status in TicketStatus:
        count = Ticket.query.filter_by(status=status).count()
        status_data[status.value] = count

    # Tickets by priority for chart
    priority_data = {}
    for priority in TicketPriority:
        count = Ticket.query.filter_by(priority=priority).count()
        priority_data[priority.value] = count

    # Calculate max for flexible axis
    max_status_count = max(status_data.values()) if status_data else 0
    max_priority_count = max(priority_data.values()) if priority_data else 0

    # Total tickets for reference
    total_tickets = Ticket.query.count()

    return jsonify({
        "by_status": status_data,
        "by_priority": priority_data,
        "total_tickets": total_tickets,
        "max_status_count": max_status_count,
        "max_priority_count": max_priority_count
    }), 200
