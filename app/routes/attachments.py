"""
Attachments API routes blueprint.

Endpoints:
- POST /api/attachments - Upload an attachment
- GET /api/attachments/{id}/download - Download an attachment
"""

import os
import uuid
from datetime import datetime

from flask import Blueprint, jsonify, request, send_from_directory, current_app
from flask_login import current_user, login_required
from sqlalchemy.exc import OperationalError, ProgrammingError
from werkzeug.utils import secure_filename

from app import db
from app.models import Attachment, AttachmentType, Ticket, Message, UserRole
from app.models.notification import Notification
from app.models.system_setting import SystemSetting
from app.routes.socket_events import broadcast_message, broadcast_notification
from app.services.notification_preference_service import (
    should_send_ticket_activity_notification,
)

attachments_bp = Blueprint("attachments", __name__)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'txt', 'zip'}
DEFAULT_MAX_FILE_SIZE_MB = 10


def get_max_upload_size_bytes() -> tuple[int, int]:
    """
    Resolve configured max attachment size in bytes and MB.

    Returns:
        Tuple of (max_bytes, max_mb)
    """
    fallback_mb = DEFAULT_MAX_FILE_SIZE_MB
    try:
        settings = SystemSetting.get_public_settings()
        max_mb = settings.get("max_attachment_size_mb", fallback_mb)
        if isinstance(max_mb, bool):
            raise ValueError("invalid bool for max_attachment_size_mb")
        max_mb = int(max_mb)
        if max_mb < 1:
            raise ValueError("max_attachment_size_mb must be positive")
    except (OperationalError, ProgrammingError, TypeError, ValueError):
        db.session.rollback()
        max_mb = fallback_mb

    return max_mb * 1024 * 1024, max_mb


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_upload_folder():
    """Get the upload folder path."""
    return os.path.join(current_app.root_path, 'static', 'uploads')


@attachments_bp.post("/attachments")
@login_required
def upload_attachment():
    """
    Upload a file attachment.
    
    Form Data:
        file: The file to upload
        ticket_id: Associated ticket ID
        message_id: Associated message ID (optional)
        attachment_type: Type of attachment (optional, default: other)
    
    Returns:
        201: Attachment created with details
        400: Missing file or validation error
        403: Forbidden
        404: Ticket not found
    """
    # Check for file
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not allowed_file(file.filename):
        return jsonify({"error": f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}), 400
    
    # Check file size
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    
    max_file_size_bytes, max_file_size_mb = get_max_upload_size_bytes()
    if file_size > max_file_size_bytes:
        return jsonify({"error": f"File too large. Maximum size: {max_file_size_mb}MB"}), 400
    
    # Get ticket
    ticket_id = request.form.get('ticket_id')
    if not ticket_id:
        return jsonify({"error": "ticket_id is required"}), 400
    
    ticket = Ticket.query.get(int(ticket_id))
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404
    
    # Check access - must be customer owner or assigned technician
    if current_user.role == UserRole.CUSTOMER:
        if ticket.customer_id != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    
    # Check if closed/canceled
    if ticket.status.value in ['closed', 'canceled']:
        return jsonify({"error": "Cannot add attachments to closed/canceled tickets"}), 400
    
    # Get optional message_id
    message_id = request.form.get('message_id')
    if message_id:
        message = Message.query.get(int(message_id))
        if not message or message.ticket_id != ticket.id:
            return jsonify({"error": "Invalid message_id"}), 400
        message_id = int(message_id)
    else:
        message_id = None
    
    # Get attachment type
    attachment_type_str = request.form.get('attachment_type', 'other')
    try:
        attachment_type = AttachmentType(attachment_type_str)
    except ValueError:
        attachment_type = AttachmentType.OTHER
    
    # Generate unique filename
    original_name = secure_filename(file.filename)
    ext = original_name.rsplit('.', 1)[1].lower() if '.' in original_name else ''
    unique_name = f"{uuid.uuid4().hex}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.{ext}"
    
    # Ensure upload directory exists
    upload_folder = get_upload_folder()
    os.makedirs(upload_folder, exist_ok=True)
    
    # Save file
    file_path = os.path.join(upload_folder, unique_name)
    file.save(file_path)
    
    # Get mime type
    file_type = file.content_type or 'application/octet-stream'
    
    # Create attachment record
    attachment = Attachment(
        company_id=ticket.company_id,
        ticket_id=ticket.id,
        message_id=message_id,
        uploaded_by=current_user.id,
        file_name=original_name,
        file_url=f"/static/uploads/{unique_name}",
        file_type=file_type,
        file_size=file_size,
        attachment_type=attachment_type,
    )
    
    db.session.add(attachment)
    db.session.commit()

    # BUG-062 FIX: Message-linked attachments must trigger a room update so
    # all clients re-render with attachment metadata immediately.
    if message_id is not None:
        broadcast_message(ticket.id, message.to_dict(include_attachments=True))

    # BUG-015 FIX: Send notification when attachment is uploaded
    # Only send if NOT linked to a message (standalone attachment)
    # Message attachments are handled by the message notification
    if message_id is None:
        is_image = file_type.startswith('image/')

        if current_user.role == UserRole.CUSTOMER:
            # Notify technician
            if ticket.assigned_to and should_send_ticket_activity_notification(ticket.assigned_to):
                if is_image:
                    notification_msg = f"{ticket.ticket_id} - Customer has sent you an image"
                else:
                    notification_msg = f"{ticket.ticket_id} - Customer has sent you a file"

                notification = Notification(
                    company_id=ticket.company_id,
                    user_id=ticket.assigned_to,
                    ticket_id=ticket.id,
                    type="message_received",
                    title="New Attachment",
                    message=notification_msg,
                )
                db.session.add(notification)
                db.session.commit()

                broadcast_notification(ticket.assigned_to, {
                    "type": "message_received",
                    "title": "New Attachment",
                    "message": notification_msg,
                    "ticket_id": ticket.id
                })
        else:
            # Notify customer
            if current_user.role == UserRole.TECHNICIAN:
                sender_label = "Technician"
            elif current_user.role == UserRole.SERVICE_MANAGER:
                sender_label = "Manager"
            else:
                sender_label = current_user.full_name

            if is_image:
                notification_msg = f"{ticket.ticket_id} - {sender_label} has sent you an image"
            else:
                notification_msg = f"{ticket.ticket_id} - {sender_label} has sent you a file"

            if should_send_ticket_activity_notification(ticket.customer_id):
                notification = Notification(
                    company_id=ticket.company_id,
                    user_id=ticket.customer_id,
                    ticket_id=ticket.id,
                    type="message_received",
                    title="New Attachment",
                    message=notification_msg,
                )
                db.session.add(notification)
                db.session.commit()

                broadcast_notification(ticket.customer_id, {
                    "type": "message_received",
                    "title": "New Attachment",
                    "message": notification_msg,
                    "ticket_id": ticket.id
                })

    return jsonify(attachment.to_dict()), 201


@attachments_bp.get("/attachments/<int:attachment_id>/download")
@login_required
def download_attachment(attachment_id: int):
    """
    Download an attachment.
    
    Args:
        attachment_id: Attachment ID
    
    Returns:
        File download
        403: Forbidden
        404: Attachment not found
    """
    attachment = Attachment.query.get(attachment_id)
    if not attachment:
        return jsonify({"error": "Attachment not found"}), 404
    
    # Get associated ticket
    ticket = Ticket.query.get(attachment.ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404
    
    # Check access
    if current_user.role == UserRole.CUSTOMER:
        if ticket.customer_id != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id and ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    
    # Extract filename from file_url
    filename = os.path.basename(attachment.file_url)
    upload_folder = get_upload_folder()
    
    return send_from_directory(
        upload_folder, 
        filename, 
        as_attachment=True, 
        download_name=attachment.file_name
    )


@attachments_bp.get("/tickets/<int:ticket_id>/attachments")
@login_required
def list_ticket_attachments(ticket_id: int):
    """
    List all attachments for a ticket.
    
    Args:
        ticket_id: Ticket ID
    
    Returns:
        200: List of attachments
        403: Forbidden
        404: Ticket not found
    """
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404
    
    # Check access
    if current_user.role == UserRole.CUSTOMER:
        if ticket.customer_id != current_user.id:
            return jsonify({"error": "Forbidden"}), 403
    elif current_user.role == UserRole.TECHNICIAN:
        if ticket.assigned_to != current_user.id and ticket.company_id != current_user.company_id:
            return jsonify({"error": "Forbidden"}), 403
    
    attachments = Attachment.query.filter_by(ticket_id=ticket_id).order_by(Attachment.created_at.desc()).all()
    
    return jsonify({
        "data": [a.to_dict() for a in attachments],
        "total": len(attachments)
    }), 200
