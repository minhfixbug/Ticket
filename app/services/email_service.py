"""
Shared email service for transactional notifications.

This service centralizes SMTP email sending for:
- forgot password reset links
- registration notifications to boss recipients
- customer email verification links
"""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Thread
from typing import Iterable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import current_app, render_template
from flask_mail import Message

from app import mail

VIETNAM_LOCATION_LABELS = {
    "ho-chi-minh": "Hồ Chí Minh, Việt Nam",
    "hanoi": "Hà Nội, Việt Nam",
    "da-nang": "Đà Nẵng, Việt Nam",
    "hai-phong": "Hải Phòng, Việt Nam",
    "can-tho": "Cần Thơ, Việt Nam",
    "binh-duong": "Bình Dương, Việt Nam",
    "dong-nai": "Đồng Nai, Việt Nam",
    "ba-ria-vung-tau": "Bà Rịa - Vũng Tàu, Việt Nam",
}

US_STATE_LABELS = {
    "alabama": "Alabama, United States",
    "alaska": "Alaska, United States",
    "arizona": "Arizona, United States",
    "arkansas": "Arkansas, United States",
    "california": "California, United States",
    "colorado": "Colorado, United States",
    "connecticut": "Connecticut, United States",
    "delaware": "Delaware, United States",
    "florida": "Florida, United States",
    "georgia": "Georgia, United States",
    "hawaii": "Hawaii, United States",
    "idaho": "Idaho, United States",
    "illinois": "Illinois, United States",
    "indiana": "Indiana, United States",
    "iowa": "Iowa, United States",
    "kansas": "Kansas, United States",
    "kentucky": "Kentucky, United States",
    "louisiana": "Louisiana, United States",
    "maine": "Maine, United States",
    "maryland": "Maryland, United States",
    "massachusetts": "Massachusetts, United States",
    "michigan": "Michigan, United States",
    "minnesota": "Minnesota, United States",
    "mississippi": "Mississippi, United States",
    "missouri": "Missouri, United States",
    "montana": "Montana, United States",
    "nebraska": "Nebraska, United States",
    "nevada": "Nevada, United States",
    "new-hampshire": "New Hampshire, United States",
    "new-jersey": "New Jersey, United States",
    "new-mexico": "New Mexico, United States",
    "new-york": "New York, United States",
    "north-carolina": "North Carolina, United States",
    "north-dakota": "North Dakota, United States",
    "ohio": "Ohio, United States",
    "oklahoma": "Oklahoma, United States",
    "oregon": "Oregon, United States",
    "pennsylvania": "Pennsylvania, United States",
    "rhode-island": "Rhode Island, United States",
    "south-carolina": "South Carolina, United States",
    "south-dakota": "South Dakota, United States",
    "tennessee": "Tennessee, United States",
    "texas": "Texas, United States",
    "utah": "Utah, United States",
    "vermont": "Vermont, United States",
    "virginia": "Virginia, United States",
    "washington": "Washington, United States",
    "west-virginia": "West Virginia, United States",
    "wisconsin": "Wisconsin, United States",
    "wyoming": "Wyoming, United States",
}

LOCATION_DISPLAY_LABELS = {
    **VIETNAM_LOCATION_LABELS,
    **US_STATE_LABELS,
}


def _normalize_recipients(recipients: Iterable[str] | None) -> list[str]:
    """Normalize and filter recipient email list."""
    if not recipients:
        return []
    normalized = []
    for recipient in recipients:
        email = str(recipient or "").strip()
        if email:
            normalized.append(email)
    return normalized


def _normalize_location_key(value: str) -> str:
    """Normalize location slug key for dictionary lookup."""
    return str(value or "").strip().lower().replace("_", "-").replace(" ", "-")


def _format_location_label(raw_location: str) -> str:
    """
    Format a location slug as human-readable "City/State, Country".

    Falls back to raw input if mapping is not available.
    """
    raw = str(raw_location or "").strip()
    if not raw:
        return "N/A"
    return LOCATION_DISPLAY_LABELS.get(_normalize_location_key(raw), raw)


def _format_registration_timestamp() -> str:
    """
    Format registration timestamp in configured app timezone.
    """
    timezone_name = str(current_app.config.get("APP_TIMEZONE", "US/Eastern") or "US/Eastern")
    now_utc = datetime.now(timezone.utc)
    try:
        tz = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        current_app.logger.warning(
            "Invalid APP_TIMEZONE value; falling back to UTC",
            extra={"app_timezone": timezone_name},
        )
        tz = timezone.utc
    return now_utc.astimezone(tz).strftime("%b %d, %Y at %I:%M %p %Z")


def _deliver_message(app, message: Message) -> None:
    """Background worker that sends one message inside app context."""
    with app.app_context():
        try:
            mail.send(message)
            app.logger.info(
                "Email sent",
                extra={
                    "email_subject": message.subject,
                    "email_recipients": message.recipients,
                },
            )
        except Exception:
            app.logger.exception(
                "Failed to send email",
                extra={
                    "email_subject": message.subject,
                    "email_recipients": message.recipients,
                },
            )


def send_email(subject: str, recipients: Iterable[str], html_body: str) -> bool:
    """
    Queue an email to be sent asynchronously in a background thread.

    Returns:
        True when queued successfully, False when skipped/failed to queue.
    """
    recipient_list = _normalize_recipients(recipients)
    if not recipient_list:
        current_app.logger.warning("Email skipped because no recipients were provided")
        return False

    sender = (
        current_app.config.get("MAIL_DEFAULT_SENDER")
        or current_app.config.get("MAIL_USERNAME")
        or ""
    )
    if not sender:
        current_app.logger.warning("Email skipped because sender is not configured")
        return False

    try:
        message = Message(
            subject=subject,
            recipients=recipient_list,
            html=html_body,
            sender=sender,
        )
        app = current_app._get_current_object()
        Thread(target=_deliver_message, args=(app, message), daemon=True).start()
        return True
    except Exception:
        current_app.logger.exception(
            "Failed to queue email",
            extra={"email_subject": subject, "email_recipients": recipient_list},
        )
        return False


def send_password_reset_email(user, token: str) -> bool:
    """Send forgot-password reset link email to one user."""
    app_url = str(current_app.config.get("APP_URL", "http://localhost:4444")).rstrip("/")
    reset_url = f"{app_url}/reset-password/{token}"
    safe_name = str(getattr(user, "full_name", "") or "User")

    html_body = f"""
    <div style="font-family:Arial,sans-serif;line-height:1.5;color:#1f2937;">
      <h2 style="margin:0 0 12px;">Password Reset Request</h2>
      <p>Hello {safe_name},</p>
      <p>We received a request to reset your password. Click the button below to continue.</p>
      <p style="margin:24px 0;">
        <a href="{reset_url}" style="background:#2563eb;color:#ffffff;text-decoration:none;padding:10px 16px;border-radius:6px;display:inline-block;">
          Reset Password
        </a>
      </p>
      <p>This link expires in 30 minutes.</p>
      <p>If you did not request this, you can ignore this email.</p>
    </div>
    """
    return send_email(
        subject="Reset your password",
        recipients=[getattr(user, "email", "")],
        html_body=html_body,
    )


def send_email_verification_email(user, token: str) -> bool:
    """Send email verification link to one user."""
    token_value = str(token or "").strip()
    if not token_value:
        current_app.logger.warning(
            "Verification email skipped because token is missing",
            extra={"verification_email": getattr(user, "email", "")},
        )
        return False

    app_url = str(current_app.config.get("APP_URL", "http://localhost:4444")).rstrip("/")
    verify_url = f"{app_url}/api/auth/verify-email?token={token_value}"
    safe_name = str(getattr(user, "full_name", "") or "User")
    safe_email = str(getattr(user, "email", "") or "")

    try:
        html_body = render_template(
            "emails/email_verification.html",
            user_name=safe_name,
            verify_url=verify_url,
            app_url=app_url,
        )
    except Exception:
        current_app.logger.exception(
            "Failed to render email verification template",
            extra={"verification_email": safe_email},
        )
        return False

    return send_email(
        subject="Verify your email address",
        recipients=[safe_email],
        html_body=html_body,
    )


def send_new_registration_email(user, company) -> bool:
    """
    Send registration notification email to configured boss recipients.

    Recipients are configured via comma-separated BOSS_EMAIL in .env.
    """
    raw_recipients = str(current_app.config.get("BOSS_EMAIL", "") or "")
    recipient_list = _normalize_recipients(raw_recipients.split(","))
    if not recipient_list:
        current_app.logger.warning(
            "Registration notification skipped because BOSS_EMAIL is empty"
        )
        return False

    app_url = str(current_app.config.get("APP_URL", "http://localhost:4444")).rstrip("/")
    admin_link = f"{app_url}/admin"
    timestamp = _format_registration_timestamp()

    user_name = str(getattr(user, "full_name", "") or "N/A")
    user_email = str(getattr(user, "email", "") or "N/A")
    phone = str(getattr(user, "phone", "") or "N/A")
    location = _format_location_label(getattr(company, "address", ""))
    company_name = str(getattr(company, "name", "") or "N/A")

    try:
        html_body = render_template(
            "emails/new_registration_notification.html",
            user_name=user_name,
            user_email=user_email,
            company_name=company_name,
            phone=phone,
            location=location,
            registration_time=timestamp,
            admin_link=admin_link,
            app_url=app_url,
        )
    except Exception:
        current_app.logger.exception(
            "Failed to render registration notification template",
            extra={"registered_email": user_email},
        )
        return False

    return send_email(
        subject=f"New registration: {user_name}",
        recipients=recipient_list,
        html_body=html_body,
    )


def send_boss_new_registration_email(user, company) -> bool:
    """Backward-compatible alias for existing plan naming."""
    return send_new_registration_email(user, company)
