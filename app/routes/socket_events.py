"""
WebSocket event handlers for real-time messaging and notifications.

This module provides WebSocket functionality using Flask-SocketIO
for instant message delivery, notifications, and live updates.
"""

import sys
from flask import request
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room

from app import socketio, db
from app.models.ticket import Ticket
from app.models.user import UserRole


@socketio.on("connect")
def handle_connect():
    """
    Handle client WebSocket connection.
    
    Automatically joins user to their company room and personal room.
    Rejects unauthenticated connections.
    """
    if not current_user.is_authenticated:
        print(f"[SOCKET] Connection rejected - not authenticated", flush=True)
        return False  # Reject connection
    
    print(f"[SOCKET] User {current_user.id} ({current_user.email}) connected, role: {current_user.role}", flush=True)
    
    # Join personal room for direct notifications
    user_room = f"user_{current_user.id}"
    join_room(user_room)
    print(f"[SOCKET] Joined room: {user_room}", flush=True)
    
    # Join company room for company-wide updates (technicians, managers)
    if current_user.company_id:
        company_room = f"company_{current_user.company_id}"
        join_room(company_room)
        print(f"[SOCKET] Joined room: {company_room}", flush=True)
        
        # Technicians join technician-specific room for new ticket alerts
        if current_user.role in [UserRole.TECHNICIAN, UserRole.SERVICE_MANAGER]:
            tech_room = f"technicians_{current_user.company_id}"
            join_room(tech_room)
            print(f"[SOCKET] Joined room: {tech_room}", flush=True)
            # Managers also join manager room
            if current_user.role == UserRole.SERVICE_MANAGER:
                join_room("managers")
                print(f"[SOCKET] Joined room: managers", flush=True)
    
    # System admins join admin room for admin dashboard updates
    if current_user.role == UserRole.SYSTEM_ADMIN:
        join_room("admins")
        print(f"[SOCKET] Joined room: admins", flush=True)
    
    return True


@socketio.on("disconnect")
def handle_disconnect():
    """Handle client disconnection."""
    pass  # Rooms are automatically cleaned up


@socketio.on("join_ticket")
def handle_join_ticket(data):
    """
    Join a ticket room to receive real-time messages.
    
    Data:
        ticket_id: ID of the ticket to join
    """
    ticket_id = data.get("ticket_id")
    if not ticket_id:
        emit("error", {"message": "ticket_id required"})
        return
    
    # Verify ticket exists
    ticket = db.session.get(Ticket, ticket_id)
    if not ticket:
        emit("error", {"message": "Ticket not found"})
        return
    
    # Access control check
    if not can_access_ticket(current_user, ticket):
        emit("error", {"message": "Access denied"})
        return
    
    room = f"ticket_{ticket_id}"
    join_room(room)
    emit("joined", {
        "ticket_id": ticket_id,
        "room": room,
        "user": current_user.full_name
    })


@socketio.on("leave_ticket")
def handle_leave_ticket(data):
    """
    Leave a ticket room.
    
    Data:
        ticket_id: ID of the ticket to leave
    """
    ticket_id = data.get("ticket_id")
    if ticket_id:
        room = f"ticket_{ticket_id}"
        leave_room(room)
        emit("left", {"ticket_id": ticket_id})


def can_access_ticket(user, ticket) -> bool:
    """
    Check if user can access a ticket.
    
    Args:
        user: Current user
        ticket: Ticket to check access for
        
    Returns:
        True if user has access, False otherwise
    """
    if user.role == UserRole.CUSTOMER:
        return ticket.customer_id == user.id
    elif user.role == UserRole.TECHNICIAN:
        # Technician can access if assigned or if ticket is unassigned (for claiming)
        return ticket.assigned_to == user.id or (
            ticket.assigned_to is None and ticket.company_id == user.company_id
        )
    elif user.role in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        # Managers/admins are system-owner roles in this codebase and can open
        # ticket rooms for any ticket surfaced in their dashboards.
        return True
    return False


# ============================================
# BROADCAST FUNCTIONS
# ============================================

def broadcast_message(ticket_id: int, message_dict: dict):
    """
    Broadcast a new message to all clients in the ticket room.
    
    Args:
        ticket_id: Ticket ID to broadcast to
        message_dict: Serialized message data
    """
    room = f"ticket_{ticket_id}"
    socketio.emit("new_message", message_dict, room=room)


def broadcast_status_change(ticket_id: int, new_status: str, actor_name: str):
    """
    Broadcast a status change to all clients in the ticket room.
    
    Args:
        ticket_id: Ticket ID to broadcast to
        new_status: New status value
        actor_name: Name of user who changed status
    """
    room = f"ticket_{ticket_id}"
    socketio.emit("status_changed", {
        "ticket_id": ticket_id,
        "status": new_status,
        "changed_by": actor_name
    }, room=room)


def broadcast_notification(user_id: int, notification_data: dict):
    """
    Send a notification to a specific user.
    
    Args:
        user_id: Target user ID
        notification_data: Notification content (title, message, type, etc.)
    """
    room = f"user_{user_id}"
    socketio.emit("notification", notification_data, room=room)


def broadcast_ticket_update(company_id: int, ticket_data: dict, event_type: str = "ticket_updated"):
    """
    Broadcast ticket update to all company technicians.
    Used for: new tickets, claimed tickets, status changes.
    
    Args:
        company_id: Company ID to broadcast to
        ticket_data: Serialized ticket data
        event_type: Event type (new_ticket, ticket_claimed, ticket_updated)
    """
    room = f"technicians_{company_id}"
    socketio.emit(event_type, ticket_data, room=room)
    # Also broadcast to admins room for admin dashboard updates
    print(f"[BROADCAST] Emitting '{event_type}' to room 'admins'", flush=True)
    socketio.emit(event_type, ticket_data, room="admins")


def broadcast_to_customer(customer_id: int, event_type: str, data: dict):
    """
    Send update to a specific customer.
    
    Args:
        customer_id: Customer user ID
        event_type: Event name
        data: Event payload
    """
    room = f"user_{customer_id}"
    socketio.emit(event_type, data, room=room)


def broadcast_dashboard_refresh(company_id: int = None, user_id: int = None):
    """
    Signal clients to refresh their dashboard data.
    
    Args:
        company_id: Broadcast to all company technicians
        user_id: Broadcast to specific user
    """
    if company_id:
        room = f"technicians_{company_id}"
        socketio.emit("refresh_dashboard", {"timestamp": True}, room=room)
    if user_id:
        room = f"user_{user_id}"
        socketio.emit("refresh_dashboard", {"timestamp": True}, room=room)


# ============================================
# ADMIN DASHBOARD BROADCASTS
# ============================================

def broadcast_company_updated(company_data: dict = None):
    """
    Broadcast company update to all system admins.
    
    Args:
        company_data: Optional company data dict
    """
    print(f"[BROADCAST] Emitting 'company_updated' to room 'admins'", flush=True)
    socketio.emit("company_updated", company_data or {}, room="admins")


def broadcast_user_updated(user_data: dict = None):
    """
    Broadcast user update to all system admins.
    
    Args:
        user_data: Optional user data dict
    """
    print(f"[BROADCAST] Emitting 'user_updated' to room 'admins'", flush=True)
    socketio.emit("user_updated", user_data or {}, room="admins")


def broadcast_category_updated(category_data: dict = None):
    """
    Broadcast category update to all system admins.
    
    Args:
        category_data: Optional category data dict
    """
    print(f"[BROADCAST] Emitting 'category_updated' to room 'admins'", flush=True)
    socketio.emit("category_updated", category_data or {}, room="admins")


def broadcast_admin_stats_updated():
    """
    Signal admin dashboard to refresh stats.
    """
    print(f"[BROADCAST] Emitting 'admin_stats_updated' to room 'admins'", flush=True)
    socketio.emit("admin_stats_updated", {}, room="admins")


def broadcast_audit_log(audit_log_data: dict = None):
    """
    Broadcast new audit log entry to all system admins for real-time updates.

    BUG-023 FIX: Adds target_display_id for ticket targets to show formatted
    ticket IDs (e.g., TKT-GOOGLE-001) instead of numeric IDs in the frontend.

    Args:
        audit_log_data: Serialized audit log data dict
    """
    if audit_log_data and audit_log_data.get('target_type') == 'ticket':
        # Query the ticket to get formatted ticket_id
        target_id = audit_log_data.get('target_id')
        if target_id:
            ticket = db.session.get(Ticket, target_id)
            if ticket and ticket.ticket_id:
                audit_log_data['target_display_id'] = ticket.ticket_id
                print(f"[BROADCAST] Added target_display_id: {ticket.ticket_id} for ticket #{target_id}", flush=True)

    print(f"[BROADCAST] Emitting 'audit_log_created' to room 'admins'", flush=True)
    socketio.emit("audit_log_created", audit_log_data or {}, room="admins")


# ============================================
# MANAGER DASHBOARD BROADCASTS
# ============================================

def broadcast_manager_update(company_id: int, event_type: str = "dashboard_updated", data: dict = None):
    """
    Broadcast update to managers for real-time dashboard refresh.

    Args:
        company_id: Company ID to broadcast to
        event_type: Event name (team_updated, tickets_updated, etc.)
        data: Optional event payload
    """
    room = f"technicians_{company_id}"
    socketio.emit(event_type, data or {}, room=room)
    # Also emit to managers room
    socketio.emit(event_type, data or {}, room="managers")


def broadcast_ticket_activity(activity_data: dict = None):
    """
    BUG-020 FIX: Broadcast ticket activity for real-time Recent Activity updates.

    Args:
        activity_data: Optional activity payload with action, ticket_id, actor, etc.
    """
    print(f"[BROADCAST] Emitting 'ticket_activity' to room 'managers'", flush=True)
    socketio.emit("ticket_activity", activity_data or {}, room="managers")
    # Also emit to admins for System Admin Recent Activity
    print(f"[BROADCAST] Emitting 'ticket_activity' to room 'admins'", flush=True)
    socketio.emit("ticket_activity", activity_data or {}, room="admins")
