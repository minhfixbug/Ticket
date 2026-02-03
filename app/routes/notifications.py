"""
Notifications API routes blueprint.

Endpoints:
- GET /api/notifications - List user notifications
- PUT /api/notifications/read-all - Mark all as read
"""

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app import db
from app.models.notification import Notification

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("/notifications")
@login_required
def list_notifications():
    """
    List notifications for current user.

    Query Parameters:
        unread_only: Filter unread only (default: false)
        limit: Number of items (default: 20)

    Returns:
        200: List of notifications
    """
    unread_only = request.args.get("unread_only", "false").lower() == "true"
    limit = min(int(request.args.get("limit", 20)), 100)

    query = Notification.query.filter_by(user_id=current_user.id)

    if unread_only:
        query = query.filter_by(is_read=False)

    notifications = (
        query
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )

    unread_count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()

    return jsonify({
        "data": [n.to_dict() for n in notifications],
        "unread_count": unread_count,
    }), 200


@notifications_bp.put("/notifications/read-all")
@login_required
def mark_all_read():
    """
    Mark all notifications as read for current user.

    Returns:
        200: Success message with count updated
    """
    updated = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).update({"is_read": True})

    db.session.commit()

    return jsonify({
        "message": "All notifications marked as read",
        "count": updated,
    }), 200


@notifications_bp.put("/notifications/<int:notification_id>/read")
@login_required
def mark_read(notification_id: int):
    """
    Mark a single notification as read.

    Args:
        notification_id: Notification ID

    Returns:
        200: Success
        404: Not found
    """
    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.id
    ).first()

    if not notification:
        return jsonify({"error": "Notification not found"}), 404

    notification.is_read = True
    db.session.commit()

    return jsonify({"message": "Notification marked as read"}), 200


@notifications_bp.get("/notifications/count")
@login_required
def get_notification_count():
    """
    Get unread notification count for current user.

    This is a lightweight endpoint for badge updates.

    Returns:
        200: {"count": int}
    """
    count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()

    return jsonify({"count": count}), 200


@notifications_bp.delete("/notifications/<int:notification_id>")
@login_required
def delete_notification(notification_id: int):
    """
    Delete a notification.

    Args:
        notification_id: Notification ID

    Returns:
        200: Success
        404: Not found
    """
    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.id
    ).first()

    if not notification:
        return jsonify({"error": "Notification not found"}), 404

    db.session.delete(notification)
    db.session.commit()

    return jsonify({"message": "Notification deleted"}), 200

