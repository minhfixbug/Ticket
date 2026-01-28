"""
WebSocket event handlers for real-time messaging and notifications.

This module provides WebSocket functionality using Flask-SocketIO
for instant message delivery, notifications, and live updates.
"""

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
        return False  # Reject connection
    
    # Join personal room for direct notifications
    user_room = f"user_{current_user.id}"
    join_room(user_room)
    
    # Join company room for company-wide updates (technicians, managers)
    if current_user.company_id:
        company_room = f"company_{current_user.company_id}"
        join_room(company_room)
        
        # Technicians join technician-specific room for new ticket alerts
        if current_user.role in [UserRole.TECHNICIAN, UserRole.SERVICE_MANAGER]:
            tech_room = f"technicians_{current_user.company_id}"
            join_room(tech_room)
    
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
        return ticket.company_id == user.company_id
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
