---
phase: 1
title: "Ticket Timeline API Endpoint"
status: pending
effort: 30min
---

# Phase 1: Ticket Timeline API Endpoint

## Context Links
- AuditLog model: `app/models/audit_log.py`
- Tickets routes: `app/routes/tickets.py`

## Overview
Create API endpoint to fetch ticket timeline events from AuditLog.

## Requirements

### Functional
- GET `/api/tickets/<id>/timeline` returns audit logs for ticket
- Filter by `target_type='ticket'` and `target_id=<ticket_id>`
- Include actor name via relationship
- Order by `created_at` ascending (chronological)

### Non-functional
- Auth required (login_required decorator)
- Return 404 if ticket not found
- Return 403 if user lacks access

## Implementation Steps

### 1. Add timeline endpoint to tickets.py

```python
@tickets_bp.route("/<int:ticket_id>/timeline", methods=["GET"])
@login_required
def get_ticket_timeline(ticket_id):
    """Get ticket timeline/audit history."""
    from app.models.audit_log import AuditLog

    # Verify ticket exists and user has access
    ticket = Ticket.query.get_or_404(ticket_id)

    # Access check: technician must be assigned, manager sees all in company
    if current_user.role.value == "technician":
        if ticket.assigned_to != current_user.id:
            return jsonify({"error": "Not authorized"}), 403
    elif current_user.role.value == "service_manager":
        if ticket.company_id != current_user.company_id:
            return jsonify({"error": "Not authorized"}), 403

    # Fetch audit logs for this ticket
    logs = AuditLog.query.filter_by(
        target_type="ticket",
        target_id=ticket_id
    ).order_by(AuditLog.created_at.asc()).all()

    return jsonify({
        "data": [log.to_dict() for log in logs]
    })
```

## Related Code Files
- Modify: `app/routes/tickets.py`

## Todo List
- [ ] Add import for AuditLog model
- [ ] Add timeline endpoint with auth checks
- [ ] Test endpoint returns correct data

## Success Criteria
- Endpoint returns array of audit log entries
- Each entry has: action, actor_name, created_at, old_values, new_values, note
