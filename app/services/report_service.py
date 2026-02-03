"""
Service Report PDF Generator.

This module generates service report PDFs for closed tickets per SOP Section 8.3.
Uses reportlab library following pdf-official skill guidelines.
"""

import io
from datetime import datetime
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def generate_service_report(
    ticket: dict,
    messages: list,
    audit_logs: list,
    company_logo_path: Optional[str] = None,
) -> bytes:
    """
    Generate a service report PDF for a closed ticket.

    Args:
        ticket: Ticket data dictionary with full details
        messages: List of message dictionaries
        audit_logs: List of audit log entries for timeline
        company_logo_path: Optional path to company logo

    Returns:
        PDF file bytes
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    story = []

    # Custom styles
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=18,
        spaceAfter=6,
        textColor=colors.HexColor("#1a365d"),
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6,
        textColor=colors.HexColor("#2d3748"),
    )
    normal_style = ParagraphStyle(
        "CustomNormal",
        parent=styles["Normal"],
        fontSize=10,
        spaceAfter=6,
    )
    small_style = ParagraphStyle(
        "SmallText",
        parent=styles["Normal"],
        fontSize=8,
        textColor=colors.HexColor("#718096"),
    )

    # Header with ticket number
    ticket_id = ticket.get("id", "N/A")
    story.append(Paragraph(f"SERVICE REPORT #TKT-{str(ticket_id).zfill(4)}", title_style))
    story.append(Spacer(1, 12))

    # Ticket Information Table
    story.append(Paragraph("Ticket Information", heading_style))

    info_data = [
        ["Subject:", ticket.get("subject", "N/A")],
        ["Category:", ticket.get("category", {}).get("name", "N/A") if isinstance(ticket.get("category"), dict) else ticket.get("category", "N/A")],
        ["Priority:", ticket.get("priority", "N/A").capitalize()],
        ["Status:", ticket.get("status", "N/A").replace("_", " ").title()],
        ["Customer:", ticket.get("customer", {}).get("full_name", "N/A") if isinstance(ticket.get("customer"), dict) else "N/A"],
        ["Technician:", ticket.get("technician", {}).get("full_name", "N/A") if isinstance(ticket.get("technician"), dict) else "N/A"],
        ["Location:", ticket.get("location_address", "N/A") or "N/A"],
        ["Site Area:", ticket.get("site_area", "N/A") or "N/A"],
        ["Contact Phone:", ticket.get("contact_phone", "N/A") or "N/A"],
        ["Created:", _format_date(ticket.get("created_at"))],
        ["Updated:", _format_date(ticket.get("updated_at"))],
        ["Resolution Type:", (ticket.get("resolution_type") or "N/A").capitalize()],
    ]

    info_table = Table(info_data, colWidths=[1.5 * inch, 5 * inch])
    info_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#edf2f7")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#2d3748")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (0, 0), (0, -1), "RIGHT"),
            ("ALIGN", (1, 0), (1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(info_table)
    story.append(Spacer(1, 12))

    # Description
    story.append(Paragraph("Issue Description", heading_style))
    description = ticket.get("description", "No description provided.")
    story.append(Paragraph(description, normal_style))
    story.append(Spacer(1, 12))

    # Work Summary
    story.append(Paragraph("Work Summary", heading_style))
    work_summary = ticket.get("work_summary") or "No work summary provided."
    story.append(Paragraph(work_summary, normal_style))
    story.append(Spacer(1, 12))

    # Timeline
    if audit_logs:
        story.append(Paragraph("Activity Timeline", heading_style))
        timeline_data = [["Time", "Action", "User"]]
        for log in audit_logs[:20]:  # Limit to 20 entries
            time_str = _format_date(log.get("created_at"))
            action = log.get("action", "").replace(".", " → ").replace("_", " ").title()
            user = log.get("actor_name", "System")
            timeline_data.append([time_str, action, user])

        timeline_table = Table(timeline_data, colWidths=[1.5 * inch, 3.5 * inch, 1.5 * inch])
        timeline_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d3748")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
            ])
        )
        story.append(timeline_table)
        story.append(Spacer(1, 12))

    # Messages Log
    if messages:
        story.append(Paragraph("Communication Log", heading_style))
        for msg in messages[:15]:  # Limit to 15 messages
            sender = msg.get("sender", {}).get("full_name", "Unknown") if isinstance(msg.get("sender"), dict) else "Unknown"
            sender_role = msg.get("sender", {}).get("role", "").replace("_", " ").title() if isinstance(msg.get("sender"), dict) else ""
            time_str = _format_date(msg.get("created_at"))
            content = msg.get("content", "")

            story.append(Paragraph(f"<b>{sender}</b> ({sender_role}) - {time_str}", small_style))
            story.append(Paragraph(content, normal_style))
            story.append(Spacer(1, 6))

    story.append(Spacer(1, 24))

    # Signature Section
    story.append(Paragraph("Sign-off", heading_style))
    sig_data = [
        ["Customer Signature:", "_" * 40, "Date:", "_" * 20],
        ["", "", "", ""],
        ["Technician Signature:", "_" * 40, "Date:", "_" * 20],
    ]
    sig_table = Table(sig_data, colWidths=[1.5 * inch, 2.5 * inch, 0.5 * inch, 1.5 * inch])
    sig_table.setStyle(
        TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    story.append(sig_table)

    # Footer
    story.append(Spacer(1, 24))
    story.append(Paragraph(
        f"Generated on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC | Ticket System Service Report",
        small_style,
    ))

    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


def _format_date(date_str: Optional[str]) -> str:
    """Format ISO date string to readable format."""
    if not date_str:
        return "N/A"
    try:
        # Handle both ISO format with Z and without
        if date_str.endswith("Z"):
            date_str = date_str[:-1]
        dt = datetime.fromisoformat(date_str)
        return dt.strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return str(date_str)
