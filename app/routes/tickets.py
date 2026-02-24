"""
Tickets API routes blueprint.

Endpoints:
- GET /api/tickets - List tickets (filtered by role)
- GET /api/tickets/{id} - Get ticket detail
- POST /api/tickets - Create new ticket
- PUT /api/tickets/{id} - Update ticket (role-based)
- PUT /api/tickets/{id}/cancel - Cancel ticket
- PUT /api/tickets/{id}/signoff - Customer sign-off
- GET /api/tickets/{id}/messages - List messages
- POST /api/tickets/{id}/messages - Add message
"""

import json
import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app import db
from app.models.audit_log import AuditLog, AuditVisibility
from app.models.category import Category
from app.models.notification import Notification
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.ticket_hold_interval import TicketHoldInterval
from app.models.user import User, UserRole
from app.routes.socket_events import (
    broadcast_message,
    broadcast_notification,
    broadcast_ticket_update,
    broadcast_to_customer,
    broadcast_dashboard_refresh,
    broadcast_manager_update,
    broadcast_ticket_activity,
)
from app.services.notification_preference_service import (
    should_send_ticket_activity_notification,
)

tickets_bp = Blueprint("tickets", __name__)


def calculate_due_dates(priority: TicketPriority) -> tuple[datetime, datetime]:
    """
    Calculate SLA due dates based on priority.

    Args:
        priority: Ticket priority level

    Returns:
        Tuple of (response_due_at, resolution_due_at)
    """
    now = datetime.utcnow()

    # Response SLA (per SOP TKT-011 to TKT-014)
    response_hours = {
        TicketPriority.CRITICAL: 1,
        TicketPriority.HIGH: 2,
        TicketPriority.MEDIUM: 4,
        TicketPriority.LOW: 8,
    }

    # Resolution SLA (per SOP TKT-015 to TKT-018)
    resolution_hours = {
        TicketPriority.CRITICAL: 4,
        TicketPriority.HIGH: 24,
        TicketPriority.MEDIUM: 48,
        TicketPriority.LOW: 72,
    }

    response_due = now + timedelta(hours=response_hours.get(priority, 4))
    resolution_due = now + timedelta(hours=resolution_hours.get(priority, 48))

    return response_due, resolution_due


def _generate_unique_company_code(company_name: str, exclude_company_id: int | None = None) -> str:
    """Generate a unique company code derived from the current company name."""
    from app.models.company import Company

    base_code = Company.generate_code(company_name)
    code = base_code
    suffix = 2

    while True:
        existing = Company.query.filter_by(code=code).first()
        if not existing or (exclude_company_id is not None and existing.id == exclude_company_id):
            return code
        code = f"{base_code}{suffix}"
        suffix += 1


def create_notification(
    company_id: int,
    user_id: int,
    ticket_id: int,
    notification_type: str,
    title: str,
    message: str,
) -> bool:
    """Create a notification for a user when preferences allow it."""
    if not should_send_ticket_activity_notification(user_id):
        return False

    notification = Notification(
        company_id=company_id,
        user_id=user_id,
        ticket_id=ticket_id,
        type=notification_type,
        title=title,
        message=message,
    )
    db.session.add(notification)
    return True


def create_audit_log(
    actor_id: int,
    action: str,
    target_type: str,
    target_id: int,
    old_values: dict = None,
    new_values: dict = None,
    note: str = None,
    visibility: AuditVisibility = AuditVisibility.PUBLIC,
) -> None:
    """Create an audit log entry."""
    audit = AuditLog(
        actor_id=actor_id,
        visibility=visibility,
        action=action,
        target_type=target_type,
        target_id=target_id,
        old_values=json.dumps(old_values) if old_values else None,
        new_values=json.dumps(new_values) if new_values else None,
        note=note,
    )
    db.session.add(audit)


@tickets_bp.get("/tickets/available")
@login_required
def list_available_tickets():
    """
    List available (unassigned) tickets for technicians to claim.

    Only technicians, managers, and admins can access this endpoint.
    Returns ALL tickets with status="new" and no assigned_to from ALL companies.
    
    RBAC Note: Available pool shows all unassigned tickets. Company isolation
    only applies AFTER a technician claims a ticket (first-claim-wins).

    Returns:
        200: List of available tickets
        403: Forbidden (not a technician)
    """
    # Only technicians/managers/admins can view available tickets
    if current_user.role not in [UserRole.TECHNICIAN, UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return jsonify({"error": "Forbidden"}), 403

    # Show ALL unassigned NEW tickets from ALL companies
    # Company isolation only applies after claim (first-claim-wins)
    query = Ticket.query.filter(
        Ticket.status == TicketStatus.NEW,
        Ticket.assigned_to.is_(None)
    )

    tickets = query.order_by(Ticket.priority.desc(), Ticket.created_at.asc()).all()

    return jsonify({
        "data": [t.to_dict(include_relations=True) for t in tickets],
        "total": len(tickets),
    }), 200


@tickets_bp.get("/tickets")
@login_required
def list_tickets():
    """
    List tickets filtered by user role.

    Query Parameters:
        status: Filter by status
        priority: Filter by priority
        category_id: Filter by category
        search: Search in subject/description
        page: Page number (default: 1)
        limit: Items per page (default: 20)

    Returns:
        200: Paginated list of tickets
    """
    # Base query
    query = Ticket.query

    # Role-based filtering (tenant isolation)
    if current_user.role == UserRole.CUSTOMER:
        # Customer sees only own company tickets
        query = query.filter_by(company_id=current_user.company_id)
    elif current_user.role == UserRole.TECHNICIAN:
        # Technician sees only their assigned tickets
        query = query.filter_by(assigned_to=current_user.id)
    # SERVICE_MANAGER and SYSTEM_ADMIN see ALL tickets (system owners)

    # Optional filters
    status = request.args.get("status")
    if status:
        try:
            query = query.filter_by(status=TicketStatus(status))
        except ValueError:
            pass

    priority = request.args.get("priority")
    if priority:
        try:
            query = query.filter_by(priority=TicketPriority(priority))
        except ValueError:
            pass

    category_id = request.args.get("category_id")
    if category_id:
        query = query.filter_by(category_id=int(category_id))

    search = request.args.get("search")
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            db.or_(
                Ticket.subject.ilike(search_term),
                Ticket.description.ilike(search_term),
                Ticket.ticket_id.ilike(search_term),
            )
        )

    # Pagination
    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 20)), 100)

    # Order by created_at desc
    query = query.order_by(Ticket.created_at.desc())

    # Execute with pagination
    total = query.count()
    tickets = query.offset((page - 1) * limit).limit(limit).all()

    return jsonify({
        "data": [t.to_dict(include_relations=True) for t in tickets],
        "total": total,
        "page": page,
        "limit": limit,
    }), 200


@tickets_bp.get("/tickets/<int:ticket_id>")
@login_required
def get_ticket(ticket_id: int):
    """
    Get ticket details.

    Args:
        ticket_id: Ticket ID

    Returns:
        200: Ticket details
        403: Forbidden (no access)
        404: Ticket not found
    """
    ticket = Ticket.query.get(ticket_id)

    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Access control (tenant isolation)
    if current_user.role == UserRole.CUSTOMER:
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id:
            # Technician can preview unassigned tickets in their company
            if ticket.status == TicketStatus.NEW and ticket.company_id == current_user.company_id:
                return jsonify(ticket.to_preview_dict()), 200
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.SERVICE_MANAGER:
        # Service managers are treated as system owners in this project.
        # They can access all tickets visible from manager/admin portals.
        pass
    # System admin has access to all

    # Get timeline from audit logs
    timeline = AuditLog.query.filter_by(
        target_type="ticket",
        target_id=ticket_id,
        visibility=AuditVisibility.PUBLIC,
    ).order_by(AuditLog.created_at.asc()).all()

    result = ticket.to_dict(include_relations=True)
    result["timeline"] = [t.to_dict() for t in timeline]
    result["messages_count"] = ticket.messages.count() if ticket.messages else 0

    return jsonify(result), 200


@tickets_bp.post("/tickets")
@login_required
def create_ticket():
    """
    Create new ticket.

    Request JSON:
        {
            "category_id": 1,
            "subject": "Issue title",
            "description": "Issue description",
            "priority": "high",
            "location_address": "123 Main St",
            "contact_phone": "0901234567"
        }

    Returns:
        201: Ticket created
        400: Validation error
        403: Forbidden (not a customer)
    """
    # Only customers can create tickets
    if current_user.role != UserRole.CUSTOMER:
        return jsonify({"error": "Only customers can create tickets"}), 403

    data = request.get_json()

    # Validation
    required = ["subject", "description", "location_address", "contact_phone"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"Missing required field: {field}"}), 400

    # Phone number validation (BUG-008 fix)
    # Requires at least 10 digits; allows +, spaces, dashes, and parentheses
    phone = data["contact_phone"]
    digits_only = re.sub(r'[\s\-()]+', '', phone)
    if not re.match(r'^\+?\d{10,}$', digits_only):
        return jsonify({"error": "Invalid phone number format. Must contain at least 10 digits."}), 400

    # Parse priority (customer can choose)
    try:
        priority = TicketPriority(data.get("priority", "medium"))
    except ValueError:
        priority = TicketPriority.MEDIUM

    # Calculate SLA due dates
    response_due, resolution_due = calculate_due_dates(priority)

    # Get company and ensure ticket IDs always use the current company naming.
    company = current_user.company
    from app.models.company import Company
    expected_base_code = Company.generate_code(company.name)
    current_code = (company.code or "").upper()

    # BUG-036 FIX: recover from stale codes after company rename.
    if not current_code or not current_code.startswith(expected_base_code):
        refreshed_code = _generate_unique_company_code(company.name, exclude_company_id=company.id)
        if refreshed_code != company.code:
            company.code = refreshed_code
            db.session.flush()

    # Get next sequence number for this company
    sequence = company.get_next_ticket_sequence()

    # Generate formatted ticket_id
    formatted_ticket_id = Ticket.generate_ticket_id(company.code, sequence)

    # Create ticket
    ticket = Ticket(
        ticket_id=formatted_ticket_id,
        company_id=current_user.company_id,
        customer_id=current_user.id,
        category_id=None,  # Category is now assigned by technician upon completion
        subject=data["subject"],
        description=data["description"],
        priority=priority,
        status=TicketStatus.NEW,
        location_address=data["location_address"],
        site_area=data.get("site_area", data["location_address"][:50]),
        contact_phone=data["contact_phone"],
        response_due_at=response_due,
        resolution_due_at=resolution_due,
    )
    db.session.add(ticket)
    db.session.flush()  # Get ticket.id

    # Create audit log
    create_audit_log(
        actor_id=current_user.id,
        action="ticket.created",
        target_type="ticket",
        target_id=ticket.id,
        new_values={"status": "new", "priority": priority.value},
    )

    # Create notifications for all technicians in the company
    technicians = User.query.filter_by(
        company_id=current_user.company_id,
        role=UserRole.TECHNICIAN,
        is_active=True,
    ).all()

    for tech in technicians:
        created = create_notification(
            company_id=current_user.company_id,
            user_id=tech.id,
            ticket_id=ticket.id,
            notification_type="ticket_created",
            title="New Ticket",
            message=f"{ticket.ticket_id} - {ticket.subject}",
        )
        # Real-time notification to each technician
        if created:
            broadcast_notification(tech.id, {
                "type": "new_ticket",
                "title": "New Ticket",
                "message": f"{ticket.ticket_id} - {ticket.subject}",
                "ticket_id": ticket.id,
                "display_id": ticket.ticket_id
            })

    db.session.commit()

    # Broadcast ticket activity for real-time updates
    broadcast_ticket_activity({
        "ticket_id": ticket.id,
        "display_id": ticket.ticket_id,
        "subject": ticket.subject,
        "action": "ticket.created",
        "actor_name": current_user.full_name,
        "created_at": datetime.utcnow().isoformat() + "Z"
    })

    # Broadcast to ALL technicians to refresh available tickets
    # (tickets are visible to technicians from any company)
    from app import socketio
    socketio.emit("new_ticket", {
        "id": ticket.id,
        "ticket_id": ticket.ticket_id,  # Use formatted ticket ID (e.g., TKT-TECHFIX-001)
        "subject": ticket.subject,
        "status": ticket.status.value,
        "priority": ticket.priority.value
    })  # No room = broadcast to ALL connected clients

    # BUG-011 Fix: Also explicitly broadcast to managers room
    socketio.emit("new_ticket", {
        "id": ticket.id,
        "ticket_id": ticket.ticket_id,  # Use formatted ticket ID
        "subject": ticket.subject,
        "status": ticket.status.value,
        "priority": ticket.priority.value
    }, room="managers")

    # Broadcast dashboard refresh to manager's company
    broadcast_manager_update(current_user.company_id, "dashboard_updated")

    return jsonify({
        "id": ticket.id,
        "subject": ticket.subject,
        "status": ticket.status.value,
        "priority": ticket.priority.value,
        "response_due_at": ticket.response_due_at.isoformat() + "Z",
        "resolution_due_at": ticket.resolution_due_at.isoformat() + "Z",
        "created_at": ticket.created_at.isoformat() + "Z",
    }), 201


@tickets_bp.put("/tickets/<int:ticket_id>/cancel")
@login_required
def cancel_ticket(ticket_id: int):
    """
    Cancel ticket.

    Rules (per SOP):
    - Customer: can cancel only when status = 'new'
    - Manager/Admin: can cancel from any non-terminal status with reason

    Request JSON:
        {
            "reason": "Cancellation reason" (required for manager/admin)
        }

    Returns:
        200: Ticket canceled
        400: Cannot cancel (invalid status)
        403: Forbidden
        404: Ticket not found
    """
    ticket = Ticket.query.get(ticket_id)

    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    data = request.get_json() or {}
    reason = data.get("reason", "")

    # Terminal states cannot be canceled
    if ticket.status in [TicketStatus.CLOSED, TicketStatus.CANCELED]:
        return jsonify({"error": "Cannot cancel ticket in terminal state"}), 400

    # Role-based cancellation rules
    if current_user.role == UserRole.CUSTOMER:
        # Customer can only cancel their own tickets in 'new' status
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
        if ticket.status != TicketStatus.NEW:
            return jsonify({"error": "Customers can only cancel tickets in 'new' status"}), 400

    elif current_user.role == UserRole.TECHNICIAN:
        return jsonify({"error": "Technicians cannot cancel tickets"}), 403

    elif current_user.role in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        # Manager/Admin can cancel from any non-terminal status with reason
        if current_user.role == UserRole.SERVICE_MANAGER:
            if ticket.company_id != current_user.company_id:
                return jsonify({"error": "Forbidden"}), 403
        if not reason:
            return jsonify({"error": "Reason is required for manager/admin cancellation"}), 400

    old_status = ticket.status.value
    ticket.status = TicketStatus.CANCELED
    db.session.flush()

    # Create audit log
    create_audit_log(
        actor_id=current_user.id,
        action="ticket.canceled",
        target_type="ticket",
        target_id=ticket.id,
        old_values={"status": old_status},
        new_values={"status": "canceled"},
        note=reason,
    )

    # Notify assigned technician if exists
    if ticket.assigned_to:
        create_notification(
            company_id=ticket.company_id,
            user_id=ticket.assigned_to,
            ticket_id=ticket.id,
            notification_type="ticket_canceled",
            title="Ticket Canceled",
            message=f"{ticket.ticket_id} - {ticket.subject} has been canceled",
        )

    db.session.commit()

    # Broadcast ticket activity for real-time updates
    broadcast_ticket_activity({
        "ticket_id": ticket.id,
        "display_id": ticket.ticket_id,
        "subject": ticket.subject,
        "action": "ticket.canceled",
        "actor_name": current_user.full_name,
        "created_at": datetime.utcnow().isoformat() + "Z"
    })

    # Broadcast to all clients for real-time dashboard updates
    from app import socketio
    socketio.emit("ticket_updated", {
        "id": ticket.id,
        "ticket_id": ticket.id,
        "status": "canceled",
        "action": "canceled"
    })

    return jsonify({
        "id": ticket.id,
        "status": "canceled",
        "message": "Ticket canceled successfully",
    }), 200


@tickets_bp.put("/tickets/<int:ticket_id>/claim")
@login_required
def claim_ticket(ticket_id: int):
    """
    Claim ticket (first-claim-wins).

    Auth Required: Yes (technician only)
    Request Body: Empty

    Returns:
        200: Ticket claimed successfully
        403: Forbidden (not a technician, or wrong company)
        404: Ticket not found
        409: Ticket already claimed
    """
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Only technicians can claim
    if current_user.role != UserRole.TECHNICIAN:
        return jsonify({"error": "Only technicians can claim tickets"}), 403

    # First-claim-wins: Any technician can claim any unclaimed ticket
    # No company isolation - tickets from any company are claimable

    # Can only claim NEW tickets
    if ticket.status != TicketStatus.NEW:
        return jsonify({"error": "Can only claim NEW tickets"}), 400

    # Already assigned check
    if ticket.assigned_to is not None:
        return jsonify({
            "error": "ticket_already_claimed",
            "message": "This ticket has already been claimed by another technician"
        }), 409

    # Claim the ticket
    old_values = {"status": ticket.status.value, "assigned_to": None}
    ticket.assigned_to = current_user.id
    ticket.status = TicketStatus.ASSIGNED
    new_values = {"status": "assigned", "assigned_to": current_user.id}

    # Immutable SLA start: set only once, at first ownership event.
    if ticket.sla_started_at is None:
        ticket.sla_started_at = datetime.utcnow()
        new_values["sla_started_at"] = ticket.sla_started_at.isoformat()

    # Determine SLA deadline (A) at claim time unless manager explicitly set it.
    if ticket.deadline_source != "manager_set" or ticket.resolution_due_at is None:
        old_values["resolution_due_at"] = ticket.resolution_due_at.isoformat() if ticket.resolution_due_at else None
        old_values["deadline_source"] = ticket.deadline_source
        _, resolution_due = calculate_due_dates(ticket.priority)
        ticket.resolution_due_at = resolution_due
        ticket.deadline_source = "auto_claim"
        new_values["resolution_due_at"] = resolution_due.isoformat()
        new_values["deadline_source"] = "auto_claim"

    # Create audit log
    create_audit_log(
        actor_id=current_user.id,
        action="ticket.claimed",
        target_type="ticket",
        target_id=ticket.id,
        old_values=old_values,
        new_values=new_values,
    )

    # Notify customer
    customer_notification_created = create_notification(
        company_id=ticket.company_id,
        user_id=ticket.customer_id,
        ticket_id=ticket.id,
        notification_type="ticket_assigned",
        title="Technician Assigned",
        message=f"{ticket.ticket_id} - {current_user.full_name} is assigned to your ticket",
    )

    db.session.commit()

    # Broadcast ticket activity for real-time updates
    broadcast_ticket_activity({
        "ticket_id": ticket.id,
        "display_id": ticket.ticket_id,
        "subject": ticket.subject,
        "action": "ticket.claimed",
        "actor_name": current_user.full_name,
        "created_at": datetime.utcnow().isoformat() + "Z"
    })

    # Real-time broadcasts
    # 1. Notify customer of assignment
    if customer_notification_created:
        broadcast_notification(ticket.customer_id, {
            "type": "ticket_assigned",
            "title": "Technician Assigned",
            "message": f"{ticket.ticket_id} - {current_user.full_name} is assigned to your ticket",
            "ticket_id": ticket.id
        })

    # 2. Update ALL dashboards (ticket no longer available)
    from app import socketio
    socketio.emit("ticket_claimed", {
        "id": ticket.id,
        "ticket_id": ticket.id,
        "status": "assigned",
        "assigned_to": current_user.id
    })

    # 3. Refresh customer dashboard
    broadcast_dashboard_refresh(user_id=ticket.customer_id)

    return jsonify({
        "id": ticket.id,
        "status": "assigned",
        "assigned_to": current_user.id,
        "claimed_at": (ticket.sla_started_at or ticket.updated_at).isoformat() + "Z",
        "message": "Ticket claimed successfully"
    }), 200


@tickets_bp.put("/tickets/<int:ticket_id>")
@login_required
def update_ticket(ticket_id: int):
    """
    Update ticket information.

    Allowed updates by role:
    - Customer: contact_phone, location_address (only when status = 'new')
    - Technician: status transitions (claim, start, hold, complete)
    - Manager/Admin: priority, assigned_to, category_id

    Request JSON (varies by role and operation):
        {
            "contact_phone": "0909876543",
            "location_address": "New Address",
            "action": "claim|start|hold|complete|release",
            "on_hold_reason": "WAITING_PARTS",
            "work_summary": "Fixed the issue..."
        }

    Returns:
        200: Ticket updated
        400: Validation error
        403: Forbidden
        404: Ticket not found
    """
    from app.models.ticket import OnHoldReason, ResolutionType

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    data = request.get_json() or {}
    old_values = {}
    new_values = {}
    action_performed = None

    # Role-based access control
    if current_user.role == UserRole.CUSTOMER:
        # Customer can only update their company's tickets when status is 'new'
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403

        if ticket.status != TicketStatus.NEW:
            return jsonify({"error": "Can only update tickets in 'new' status"}), 400

        # Allowed fields for customer
        if "contact_phone" in data:
            old_values["contact_phone"] = ticket.contact_phone
            ticket.contact_phone = data["contact_phone"]
            new_values["contact_phone"] = data["contact_phone"]

        if "location_address" in data:
            old_values["location_address"] = ticket.location_address
            ticket.location_address = data["location_address"]
            new_values["location_address"] = data["location_address"]

        action_performed = "ticket.updated"

    elif current_user.role == UserRole.TECHNICIAN:
        # Technician can perform actions on tickets
        action = data.get("action")

        if action == "claim":
            # Claim unassigned ticket
            if ticket.status != TicketStatus.NEW:
                return jsonify({"error": "Can only claim NEW tickets"}), 400
            if ticket.assigned_to is not None:
                return jsonify({"error": "Ticket already assigned"}), 400
            if ticket.company_id != current_user.company_id:
                return jsonify({"error": "Forbidden"}), 403

            old_values = {"status": ticket.status.value, "assigned_to": None}
            ticket.assigned_to = current_user.id
            ticket.status = TicketStatus.ASSIGNED
            new_values = {"status": "assigned", "assigned_to": current_user.id}
            action_performed = "ticket.claimed"

            # Immutable SLA start: set only once, at first ownership event.
            if ticket.sla_started_at is None:
                ticket.sla_started_at = datetime.utcnow()
                new_values["sla_started_at"] = ticket.sla_started_at.isoformat()

            # Determine SLA deadline (A) at claim time unless manager explicitly set it.
            if ticket.deadline_source != "manager_set" or ticket.resolution_due_at is None:
                old_values["resolution_due_at"] = ticket.resolution_due_at.isoformat() if ticket.resolution_due_at else None
                old_values["deadline_source"] = ticket.deadline_source
                _, resolution_due = calculate_due_dates(ticket.priority)
                ticket.resolution_due_at = resolution_due
                ticket.deadline_source = "auto_claim"
                new_values["resolution_due_at"] = resolution_due.isoformat()
                new_values["deadline_source"] = "auto_claim"

            # Notify customer
            create_notification(
                company_id=ticket.company_id,
                user_id=ticket.customer_id,
                ticket_id=ticket.id,
                notification_type="ticket_assigned",
                title="Technician Assigned",
                message=f"{ticket.ticket_id} - {current_user.full_name} is assigned to your ticket",
            )

        elif action == "start":
            # Start working on ticket
            if ticket.assigned_to != current_user.id:
                return jsonify({"error": "Not assigned to you"}), 403
            if ticket.status not in [TicketStatus.ASSIGNED, TicketStatus.ON_HOLD]:
                return jsonify({"error": "Invalid status transition"}), 400

            old_values = {"status": ticket.status.value}

            # If resuming from ON_HOLD, close the currently open hold interval.
            if ticket.status == TicketStatus.ON_HOLD:
                open_interval = TicketHoldInterval.query.filter_by(
                    ticket_id=ticket.id,
                    ended_at=None
                ).first()
                if open_interval:
                    open_interval.ended_at = datetime.utcnow()
                    open_interval.duration_seconds = int(
                        (open_interval.ended_at - open_interval.started_at).total_seconds()
                    )
                # Clear on_hold_reason
                ticket.on_hold_reason = None

            ticket.status = TicketStatus.IN_PROGRESS
            new_values = {"status": "in_progress"}
            action_performed = "ticket.started"

            # Notify customer
            create_notification(
                company_id=ticket.company_id,
                user_id=ticket.customer_id,
                ticket_id=ticket.id,
                notification_type="status_changed",
                title="Work Started",
                message=f"{ticket.ticket_id} - Work has started on your ticket",
            )

        elif action == "hold":
            # Put ticket on hold
            if ticket.assigned_to != current_user.id:
                return jsonify({"error": "Not assigned to you"}), 403
            if ticket.status != TicketStatus.IN_PROGRESS:
                return jsonify({"error": "Can only hold IN_PROGRESS tickets"}), 400

            reason = data.get("on_hold_reason", "OTHER")
            try:
                hold_reason = OnHoldReason(reason)
            except ValueError:
                hold_reason = OnHoldReason.OTHER

            old_values = {"status": ticket.status.value}
            ticket.status = TicketStatus.ON_HOLD
            ticket.on_hold_reason = hold_reason
            new_values = {"status": "on_hold", "on_hold_reason": hold_reason.value}
            action_performed = "ticket.on_hold"

            # Create hold interval record
            hold_interval = TicketHoldInterval(
                ticket_id=ticket.id,
                started_at=datetime.utcnow(),
                reason=hold_reason,
            )
            db.session.add(hold_interval)

            # Notify customer that ticket is on hold
            customer_notification_created = create_notification(
                company_id=ticket.company_id,
                user_id=ticket.customer_id,
                ticket_id=ticket.id,
                notification_type="status_changed",
                title="Ticket On Hold",
                message=f"{ticket.ticket_id} - {ticket.subject} is on hold: {hold_reason.value.replace('_', ' ')}",
            )
            # Broadcast real-time notification
            if customer_notification_created:
                broadcast_notification(
                    user_id=ticket.customer_id,
                    notification_data={
                        "title": "Ticket On Hold",
                        "message": f"{ticket.ticket_id} is on hold",
                        "type": "status_changed",
                        "ticket_id": ticket.id,
                    }
                )

        elif action == "complete":
            # Complete work and request sign-off
            if ticket.assigned_to != current_user.id:
                return jsonify({"error": "Not assigned to you"}), 403
            if ticket.status != TicketStatus.IN_PROGRESS:
                return jsonify({"error": "Can only complete IN_PROGRESS tickets"}), 400

            work_summary = data.get("work_summary", "")
            resolution_type = data.get("resolution_type", "onsite")
            category_id = data.get("category_id")

            if not category_id:
                return jsonify({"error": "Category must be selected when completing work"}), 400

            # Validate category
            category = Category.query.get(category_id)
            if not category or not category.is_active:
                return jsonify({"error": "Invalid category selected"}), 400

            try:
                res_type = ResolutionType(resolution_type)
            except ValueError:
                res_type = ResolutionType.ONSITE

            old_values = {"status": ticket.status.value}

            # If category changed (likely from None), log it
            if ticket.category_id != int(category_id):
                old_values["category_id"] = ticket.category_id

            ticket.status = TicketStatus.PENDING_SIGNOFF
            ticket.work_summary = work_summary
            ticket.resolution_type = res_type
            ticket.category_id = int(category_id)

            # Phase 3: Snapshot technician SLA performance at first PENDING_SIGNOFF.
            if ticket.pending_signoff_at is None:
                pending_at = datetime.utcnow()
                ticket.pending_signoff_at = pending_at

                # Sum hold intervals to exclude ON_HOLD time from effective resolution duration.
                hold_intervals = TicketHoldInterval.query.filter_by(ticket_id=ticket.id).all()
                hold_excluded_seconds = 0
                for interval in hold_intervals:
                    if interval.duration_seconds is not None:
                        hold_excluded_seconds += max(0, int(interval.duration_seconds))
                    elif interval.started_at and interval.ended_at:
                        hold_excluded_seconds += max(
                            0, int((interval.ended_at - interval.started_at).total_seconds())
                        )
                    elif interval.started_at:
                        hold_excluded_seconds += max(
                            0, int((pending_at - interval.started_at).total_seconds())
                        )

                ticket.hold_excluded_seconds = hold_excluded_seconds

                effective_resolution_seconds = None
                sla_result = "pending"

                if ticket.sla_started_at:
                    elapsed_seconds = int((pending_at - ticket.sla_started_at).total_seconds())
                    effective_resolution_seconds = max(0, elapsed_seconds - hold_excluded_seconds)
                    ticket.effective_resolution_seconds = effective_resolution_seconds

                    if ticket.resolution_due_at and ticket.resolution_due_at > ticket.sla_started_at:
                        a_seconds = int((ticket.resolution_due_at - ticket.sla_started_at).total_seconds())
                        sla_result = "on_time" if effective_resolution_seconds <= a_seconds else "late"

                ticket.sla_result = sla_result

            new_values = {
                "status": "pending_signoff",
                "resolution_type": res_type.value,
                "category_id": int(category_id),
                "pending_signoff_at": ticket.pending_signoff_at.isoformat() if ticket.pending_signoff_at else None,
                "hold_excluded_seconds": ticket.hold_excluded_seconds,
                "effective_resolution_seconds": ticket.effective_resolution_seconds,
                "sla_result": ticket.sla_result,
            }
            action_performed = "ticket.completed"

            # Notify customer for sign-off
            create_notification(
                company_id=ticket.company_id,
                user_id=ticket.customer_id,
                ticket_id=ticket.id,
                notification_type="pending_signoff",
                title="Sign-off Required",
                message=f"{ticket.ticket_id} - Work complete, please confirm",
            )

        elif action == "release":
            # Release ticket back to pool
            if ticket.assigned_to != current_user.id:
                return jsonify({"error": "Not assigned to you"}), 403
            if ticket.status not in [TicketStatus.ASSIGNED]:
                return jsonify({"error": "Can only release ASSIGNED tickets"}), 400

            old_values = {"status": ticket.status.value, "assigned_to": ticket.assigned_to}
            ticket.status = TicketStatus.NEW
            ticket.assigned_to = None
            new_values = {"status": "new", "assigned_to": None}
            action_performed = "ticket.released"

        elif action == "close":
            # Close ticket after customer confirms via message (per SOP)
            if ticket.assigned_to != current_user.id:
                return jsonify({"error": "Not assigned to you"}), 403
            if ticket.status != TicketStatus.PENDING_SIGNOFF:
                return jsonify({"error": "Can only close PENDING_SIGNOFF tickets"}), 400

            old_values = {"status": ticket.status.value}
            ticket.status = TicketStatus.CLOSED
            ticket.closed_at = datetime.utcnow()
            new_values = {"status": "closed"}
            action_performed = "ticket.closed"

            # Notify customer
            create_notification(
                company_id=ticket.company_id,
                user_id=ticket.customer_id,
                ticket_id=ticket.id,
                notification_type="ticket_closed",
                title="Ticket Closed",
                message=f"{ticket.ticket_id} - {ticket.subject} has been closed",
            )

        else:
            return jsonify({"error": "Invalid action for technician"}), 400

    elif current_user.role in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        # Manager/Admin can update more fields
        if current_user.role == UserRole.SERVICE_MANAGER:
            if ticket.company_id != current_user.company_id:
                return jsonify({"error": "Forbidden"}), 403

        # Update priority
        if "priority" in data:
            try:
                new_priority = TicketPriority(data["priority"])
                old_values["priority"] = ticket.priority.value
                ticket.priority = new_priority
                new_values["priority"] = new_priority.value
            except ValueError:
                pass

        # Update assigned_to
        if "assigned_to" in data:
            old_values["assigned_to"] = ticket.assigned_to
            ticket.assigned_to = data["assigned_to"]
            new_values["assigned_to"] = data["assigned_to"]
            if data["assigned_to"]:
                ticket.status = TicketStatus.ASSIGNED

        # Close ticket (manager can force close)
        if data.get("action") == "close":
            if ticket.status in [TicketStatus.PENDING_SIGNOFF]:
                old_values["status"] = ticket.status.value
                ticket.status = TicketStatus.CLOSED
                ticket.closed_at = datetime.utcnow()
                new_values["status"] = "closed"
                action_performed = "ticket.closed"

                # Notify all parties
                create_notification(
                    company_id=ticket.company_id,
                    user_id=ticket.customer_id,
                    ticket_id=ticket.id,
                    notification_type="ticket_closed",
                    title="Ticket Closed",
                    message=f"{ticket.ticket_id} - {ticket.subject} has been closed",
                )

        action_performed = action_performed or "ticket.updated"

    else:
        return jsonify({"error": "Forbidden"}), 403

    # Create audit log if changes made
    if old_values or new_values:
        create_audit_log(
            actor_id=current_user.id,
            action=action_performed or "ticket.updated",
            target_type="ticket",
            target_id=ticket.id,
            old_values=old_values if old_values else None,
            new_values=new_values if new_values else None,
        )

    db.session.commit()

    # Broadcast ticket activity for real-time updates
    if action_performed:
        broadcast_ticket_activity({
            "ticket_id": ticket.id,
            "display_id": ticket.ticket_id,
            "subject": ticket.subject,
            "action": action_performed,
            "actor_name": current_user.full_name,
            "created_at": datetime.utcnow().isoformat() + "Z"
        })

    # Real-time broadcasts for status changes
    if "status" in new_values:
        new_status = new_values["status"]

        # Notify customer of status change
        if should_send_ticket_activity_notification(ticket.customer_id):
            broadcast_notification(ticket.customer_id, {
                "type": "status_change",
                "title": f"Ticket {ticket.ticket_id} Updated",
                "message": f"Status changed to {new_status.replace('_', ' ').title()}",
                "ticket_id": ticket.id
            })

        # Refresh customer dashboard
        broadcast_dashboard_refresh(user_id=ticket.customer_id)

        # Broadcast to ALL clients for real-time dashboard updates
        from app import socketio
        socketio.emit("ticket_updated", {
            "id": ticket.id,
            "ticket_id": ticket.id,
            "status": new_status,
            "action": action_performed
        })

    return jsonify(ticket.to_dict(include_relations=True)), 200


# ====================
# MESSAGES ENDPOINTS
# ====================

@tickets_bp.get("/tickets/<int:ticket_id>/messages")
@login_required
def list_messages(ticket_id: int):
    """
    List all messages for a ticket.

    Args:
        ticket_id: Ticket ID

    Returns:
        200: List of messages
        403: Forbidden
        404: Ticket not found
    """
    from app.models.message import Message

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Access control
    if current_user.role == UserRole.CUSTOMER:
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.SERVICE_MANAGER:
        # Managers can view message history for any ticket they can access
        # from manager all-tickets (including cross-company tickets).
        pass
    elif current_user.role == UserRole.SYSTEM_ADMIN:
        # System admins can view message history across all companies.
        pass
    else:
        return jsonify({"error": "Forbidden"}), 403

    messages = Message.query.filter_by(
        ticket_id=ticket_id
    ).order_by(Message.created_at.asc()).all()

    return jsonify({
        "data": [m.to_dict(include_attachments=True) for m in messages],
        "total": len(messages),
    }), 200


@tickets_bp.post("/tickets/<int:ticket_id>/messages")
@login_required
def add_message(ticket_id: int):
    """
    Add a message to a ticket.

    Request JSON:
        {
            "content": "Message content"
        }

    Returns:
        201: Message created
        400: Validation error
        403: Forbidden
        404: Ticket not found
    """
    from app.models.message import Message

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Cannot add messages to closed/canceled tickets
    if ticket.status in [TicketStatus.CLOSED, TicketStatus.CANCELED]:
        return jsonify({"error": "Cannot add messages to closed tickets"}), 400

    # Access control
    if current_user.role == UserRole.CUSTOMER:
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.SERVICE_MANAGER:
        # Managers can message tickets they can access from all-tickets.
        pass
    elif current_user.role == UserRole.SYSTEM_ADMIN:
        # System admins can message tickets across all companies.
        pass
    else:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json() or {}
    content = data.get("content", "").strip()

    if not content:
        return jsonify({"error": "Message content is required"}), 400

    message = Message(
        company_id=ticket.company_id,
        ticket_id=ticket_id,
        sender_id=current_user.id,
        content=content,
    )
    db.session.add(message)
    db.session.flush()

    # Create audit log
    create_audit_log(
        actor_id=current_user.id,
        action="message.created",
        target_type="ticket",
        target_id=ticket_id,
        new_values={"message_id": message.id},
    )

    # Notify the other party
    if current_user.role == UserRole.CUSTOMER:
        # Notify technician
        if ticket.assigned_to:
            notification_msg = f"{ticket.ticket_id} - Customer has sent you a message"
            technician_notification_created = create_notification(
                company_id=ticket.company_id,
                user_id=ticket.assigned_to,
                ticket_id=ticket.id,
                notification_type="message_received",
                title="New Message",
                message=notification_msg,
            )
            # BUG-015 FIX: Send real-time notification to technician
            if technician_notification_created:
                broadcast_notification(ticket.assigned_to, {
                    "type": "message_received",
                    "title": "New Message",
                    "message": notification_msg,
                    "ticket_id": ticket.id
                })
    else:
        # Notify customer
        sender_name = current_user.full_name
        if current_user.role == UserRole.TECHNICIAN:
            sender_label = "Technician"
        elif current_user.role == UserRole.SERVICE_MANAGER:
            sender_label = "Manager"
        else:
            sender_label = sender_name
        notification_msg = f"{ticket.ticket_id} - {sender_label} has sent you a message"
        customer_notification_created = create_notification(
            company_id=ticket.company_id,
            user_id=ticket.customer_id,
            ticket_id=ticket.id,
            notification_type="message_received",
            title="New Message",
            message=notification_msg,
        )
        # BUG-015 FIX: Send real-time notification to customer
        if customer_notification_created:
            broadcast_notification(ticket.customer_id, {
                "type": "message_received",
                "title": "New Message",
                "message": notification_msg,
                "ticket_id": ticket.id
            })

    db.session.commit()

    # Broadcast to connected WebSocket clients
    from app.routes.socket_events import broadcast_message
    broadcast_message(ticket_id, message.to_dict(include_attachments=False))

    return jsonify(message.to_dict(include_attachments=False)), 201


# ====================
# CUSTOMER SIGN-OFF
# ====================

@tickets_bp.put("/tickets/<int:ticket_id>/signoff")
@login_required
def signoff_ticket(ticket_id: int):
    """
    Customer confirms/rejects work completion.

    Request JSON:
        {
            "confirmed": true/false,
            "feedback": "Optional feedback"
        }

    Returns:
        200: Sign-off processed
        400: Invalid status
        403: Forbidden
        404: Ticket not found
    """
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Only customer can sign off
    if current_user.role != UserRole.CUSTOMER:
        return jsonify({"error": "Only customers can sign off tickets"}), 403

    if ticket.company_id != current_user.company_id:
        return jsonify({"error": "Forbidden"}), 403

    if ticket.status != TicketStatus.PENDING_SIGNOFF:
        return jsonify({"error": "Ticket is not pending sign-off"}), 400

    data = request.get_json() or {}
    confirmed = data.get("confirmed", False)
    feedback = data.get("feedback", "")

    old_status = ticket.status.value

    if confirmed:
        ticket.status = TicketStatus.CLOSED
        ticket.closed_at = datetime.utcnow()
        ticket.customer_confirmed_at = datetime.utcnow()
        new_status = "closed"
        action = "ticket.signoff_confirmed"
        notification_title = "Sign-off Confirmed"
        notification_message = f"{ticket.ticket_id} - Customer confirmed work completion"
    else:
        ticket.status = TicketStatus.IN_PROGRESS
        new_status = "in_progress"
        action = "ticket.signoff_rejected"
        notification_title = "Sign-off Rejected"
        notification_message = f"{ticket.ticket_id} - Customer rejected sign-off: {feedback[:50]}"

    create_audit_log(
        actor_id=current_user.id,
        action=action,
        target_type="ticket",
        target_id=ticket.id,
        old_values={"status": old_status},
        new_values={"status": new_status},
        note=feedback,
    )

    # Notify technician
    technician_notification_created = False
    if ticket.assigned_to:
        technician_notification_created = create_notification(
            company_id=ticket.company_id,
            user_id=ticket.assigned_to,
            ticket_id=ticket.id,
            notification_type="status_changed",
            title=notification_title,
            message=notification_message,
        )

    db.session.commit()

    # Real-time notification to technician
    if ticket.assigned_to and technician_notification_created:
        broadcast_notification(ticket.assigned_to, {
            "type": "signoff" if confirmed else "signoff_rejected",
            "title": notification_title,
            "message": notification_message,
            "ticket_id": ticket.id
        })
        broadcast_dashboard_refresh(user_id=ticket.assigned_to)
    
    # Broadcast to ALL clients for real-time dashboard updates
    from app import socketio
    socketio.emit("ticket_updated", {
        "id": ticket.id,
        "ticket_id": ticket.id,
        "status": new_status,
        "action": action
    })

    return jsonify({
        "id": ticket.id,
        "status": ticket.status.value,
        "message": "Sign-off processed successfully",
    }), 200


@tickets_bp.get("/tickets/<int:ticket_id>/report")
@login_required
def get_service_report(ticket_id: int):
    """
    Generate and download service report PDF.

    Per SOP Section 8.3 Step 6: Auto-generate PDF on closure containing
    ticket info, timeline, messages, work summary, and signature section.

    Auth Required: Yes (customer - own tickets, technician - assigned, manager/admin - company)

    Returns:
        200: PDF file download
        403: Forbidden
        404: Ticket not found
    """
    from flask import Response
    from app.models.message import Message
    from app.services.report_service import generate_service_report

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Access control
    if current_user.role == UserRole.CUSTOMER:
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.SERVICE_MANAGER:
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    # System admin has access to all

    # Get ticket data with relations
    ticket_data = ticket.to_dict(include_relations=True)

    # Get messages
    messages = Message.query.filter_by(ticket_id=ticket_id).order_by(Message.created_at.asc()).all()
    messages_data = [m.to_dict() for m in messages]

    # Get audit logs (timeline)
    audit_logs = AuditLog.query.filter_by(
        target_type="ticket",
        target_id=ticket_id,
        visibility=AuditVisibility.PUBLIC,
    ).order_by(AuditLog.created_at.asc()).all()
    timeline_data = [log.to_dict() for log in audit_logs]

    # Generate PDF
    pdf_bytes = generate_service_report(
        ticket=ticket_data,
        messages=messages_data,
        audit_logs=timeline_data,
    )

    # Return as downloadable file
    filename = f"service_report_TKT-{str(ticket_id).zfill(4)}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "application/pdf",
        }
    )


# ====================
# DEADLINE OVERRIDE
# ====================

@tickets_bp.put("/tickets/<int:ticket_id>/deadline")
@login_required
def update_deadline(ticket_id: int):
    """
    Manager/Admin override ticket deadline.

    Request JSON:
        {
            "resolution_due_at": "2026-02-10T18:00:00Z",
            "reason": "Extended due to customer request"
        }

    Returns:
        200: Deadline updated
        400: Validation error
        403: Forbidden (not manager/admin)
        404: Ticket not found
    """
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    # Only managers and admins can override deadline
    if current_user.role not in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return jsonify({"error": "Only managers can override deadlines"}), 403

    # Service manager can only modify tickets in their company
    if current_user.role == UserRole.SERVICE_MANAGER:
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403

    # Cannot modify deadline once work completion flow has started or ticket is terminal.
    if ticket.status in [TicketStatus.PENDING_SIGNOFF, TicketStatus.CLOSED, TicketStatus.CANCELED]:
        return jsonify({"error": "Cannot modify deadline after work completion"}), 400

    data = request.get_json() or {}

    # Validate required fields
    new_deadline_str = data.get("resolution_due_at")
    reason = data.get("reason", "").strip()

    if not new_deadline_str:
        return jsonify({"error": "resolution_due_at is required"}), 400

    if not reason:
        return jsonify({"error": "reason is required for deadline override"}), 400

    # Parse new deadline
    try:
        deadline_str = str(new_deadline_str).strip()
        if deadline_str.endswith("Z"):
            deadline_str = deadline_str[:-1] + "+00:00"
        new_deadline = datetime.fromisoformat(deadline_str)
        if new_deadline.tzinfo is not None:
            new_deadline = new_deadline.astimezone(timezone.utc).replace(tzinfo=None)
    except ValueError:
        return jsonify({"error": "Invalid datetime format. Use ISO format."}), 400

    # Guardrail: deadline must be after SLA start when SLA has started.
    if ticket.sla_started_at and new_deadline <= ticket.sla_started_at:
        return jsonify({"error": "resolution_due_at must be after sla_started_at"}), 400

    # Store old value for audit
    old_deadline = ticket.resolution_due_at
    old_deadline_source = ticket.deadline_source

    # Update deadline
    ticket.resolution_due_at = new_deadline
    ticket.deadline_source = "manager_set"

    # Create audit log
    create_audit_log(
        actor_id=current_user.id,
        action="ticket.deadline_changed",
        target_type="ticket",
        target_id=ticket.id,
        old_values={
            "resolution_due_at": old_deadline.isoformat() if old_deadline else None,
            "deadline_source": old_deadline_source,
        },
        new_values={
            "resolution_due_at": new_deadline.isoformat(),
            "deadline_source": "manager_set"
        },
        note=reason,
    )

    db.session.commit()

    return jsonify({
        "id": ticket.id,
        "resolution_due_at": ticket.resolution_due_at.isoformat() + "Z",
        "deadline_source": ticket.deadline_source,
        "message": "Deadline updated successfully",
    }), 200
