---
title: "Phase 2: Backend API Endpoint"
status: pending
effort: 1.5h
---

# Phase 2: Backend API Endpoint

## Overview

Create `GET /api/manager/tickets/all` endpoint with filters, pagination, sorting, and resolution time calculation.

## Context Links

- Manager Routes: `app/routes/manager.py`
- Existing Pattern: `list_unassigned_tickets()` function (line 245-290)
- Decorator: `@manager_required`

## Requirements

### Endpoint: `GET /api/manager/tickets/all`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Page number |
| limit | int | 20 | Items per page (max 100) |
| status | string | "" | Filter by status |
| priority | string | "" | Filter by priority |
| technician_id | int | null | Filter by technician |
| date_from | string | "" | Start date (YYYY-MM-DD) |
| date_to | string | "" | End date (YYYY-MM-DD) |
| search | string | "" | Search by ID or subject |
| sort_by | string | "created_at" | Sort field |
| sort_order | string | "desc" | asc/desc |

**Response:**
```json
{
  "data": [
    {
      "id": 1,
      "subject": "Printer not working",
      "priority": "high",
      "status": "closed",
      "technician": {"id": 5, "full_name": "John Tech"},
      "created_at": "2026-01-15T10:00:00Z",
      "closed_at": "2026-01-17T14:30:00Z",
      "resolution_time": "2d 4h",
      "resolution_time_seconds": 187800,
      "sla_status": "on_time",
      "resolution_due_at": "2026-01-18T10:00:00Z"
    }
  ],
  "total": 150,
  "page": 1,
  "limit": 20,
  "total_pages": 8
}
```

## Files to Modify

### `app/routes/manager.py`

Add after line 290 (after `list_unassigned_tickets`):

```python
# ====================
# ALL TICKETS LIST
# ====================


def format_resolution_time(seconds: int) -> str:
    """Format seconds to 'Xd Yh' format."""
    if seconds <= 0:
        return "-"
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    if days > 0:
        return f"{days}d {hours}h"
    return f"{hours}h"


def calculate_sla_status(ticket) -> str:
    """
    Determine SLA status for a ticket.
    Returns: 'on_time', 'breached', or 'pending'
    """
    if ticket.status.value not in ['closed', 'canceled']:
        # Still open - check if past due
        if ticket.resolution_due_at:
            from datetime import datetime
            if datetime.utcnow() > ticket.resolution_due_at:
                return "breached"
        return "pending"

    # Closed ticket - compare closed_at vs resolution_due_at
    if not ticket.resolution_due_at:
        return "on_time"  # No SLA set

    closed_time = ticket.closed_at or ticket.updated_at
    if closed_time <= ticket.resolution_due_at:
        return "on_time"
    return "breached"


@manager_bp.get("/tickets/all")
@login_required
@manager_required
def list_all_tickets():
    """
    List all tickets with filters and pagination.

    Manager/Admin see ALL tickets (no company filter).

    Query Parameters:
        page: Page number (default 1)
        limit: Items per page (default 20, max 100)
        status: Filter by status
        priority: Filter by priority
        technician_id: Filter by assigned technician
        date_from: Start date (YYYY-MM-DD)
        date_to: End date (YYYY-MM-DD)
        search: Search by ticket ID or subject
        sort_by: Sort field (created_at, closed_at, priority, status)
        sort_order: asc or desc
    """
    from datetime import datetime

    # Pagination params
    page = max(1, int(request.args.get("page", 1)))
    limit = min(max(1, int(request.args.get("limit", 20))), 100)

    # Filter params
    status_filter = request.args.get("status", "").strip()
    priority_filter = request.args.get("priority", "").strip()
    technician_id = request.args.get("technician_id", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    search = request.args.get("search", "").strip()
    sort_by = request.args.get("sort_by", "created_at").strip()
    sort_order = request.args.get("sort_order", "desc").strip().lower()

    # Base query - no company filter for managers/admins
    query = Ticket.query

    # Apply filters
    if status_filter:
        try:
            query = query.filter(Ticket.status == TicketStatus(status_filter))
        except ValueError:
            pass

    if priority_filter:
        try:
            query = query.filter(Ticket.priority == TicketPriority(priority_filter))
        except ValueError:
            pass

    if technician_id:
        query = query.filter(Ticket.assigned_to == int(technician_id))

    if date_from:
        try:
            start_date = datetime.strptime(date_from, "%Y-%m-%d")
            query = query.filter(Ticket.created_at >= start_date)
        except ValueError:
            pass

    if date_to:
        try:
            end_date = datetime.strptime(date_to, "%Y-%m-%d")
            # Include entire day
            end_date = end_date.replace(hour=23, minute=59, second=59)
            query = query.filter(Ticket.created_at <= end_date)
        except ValueError:
            pass

    if search:
        # Search by ID (if numeric) or subject
        if search.isdigit():
            query = query.filter(Ticket.id == int(search))
        else:
            query = query.filter(Ticket.subject.ilike(f"%{search}%"))

    # Sorting
    sort_columns = {
        "created_at": Ticket.created_at,
        "closed_at": Ticket.closed_at,
        "priority": Ticket.priority,
        "status": Ticket.status,
        "updated_at": Ticket.updated_at
    }
    sort_column = sort_columns.get(sort_by, Ticket.created_at)

    if sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # Get total count
    total = query.count()
    total_pages = (total + limit - 1) // limit

    # Paginate
    tickets = query.offset((page - 1) * limit).limit(limit).all()

    # Build response
    data = []
    for ticket in tickets:
        # Calculate resolution time
        if ticket.status == TicketStatus.CLOSED and ticket.closed_at:
            resolution_seconds = int((ticket.closed_at - ticket.created_at).total_seconds())
        elif ticket.status == TicketStatus.CLOSED:
            # Fallback to updated_at
            resolution_seconds = int((ticket.updated_at - ticket.created_at).total_seconds())
        else:
            resolution_seconds = 0

        item = {
            "id": ticket.id,
            "subject": ticket.subject,
            "priority": ticket.priority.value,
            "status": ticket.status.value,
            "technician": {
                "id": ticket.technician.id,
                "full_name": ticket.technician.full_name
            } if ticket.technician else None,
            "created_at": ticket.created_at.isoformat() + "Z" if ticket.created_at else None,
            "closed_at": ticket.closed_at.isoformat() + "Z" if ticket.closed_at else None,
            "resolution_time": format_resolution_time(resolution_seconds) if resolution_seconds > 0 else "-",
            "resolution_time_seconds": resolution_seconds,
            "sla_status": calculate_sla_status(ticket),
            "resolution_due_at": ticket.resolution_due_at.isoformat() + "Z" if ticket.resolution_due_at else None
        }
        data.append(item)

    return jsonify({
        "data": data,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages
    }), 200


@manager_bp.get("/technicians/list")
@login_required
@manager_required
def list_technicians_simple():
    """
    Simple list of technicians for filter dropdown.
    Returns id and name only.
    """
    technicians = User.query.filter_by(
        role=UserRole.TECHNICIAN,
        is_active=True
    ).order_by(User.full_name).all()

    return jsonify({
        "data": [{"id": t.id, "full_name": t.full_name} for t in technicians]
    }), 200
```

## Implementation Steps

1. [ ] Add `format_resolution_time()` helper function
2. [ ] Add `calculate_sla_status()` helper function
3. [ ] Add `list_all_tickets()` endpoint
4. [ ] Add `list_technicians_simple()` for filter dropdown
5. [ ] Test endpoint with curl/Postman

## Validation

```bash
# Test basic request
curl -X GET "http://127.0.0.1:4444/api/manager/tickets/all" -H "Cookie: session=..."

# Test with filters
curl -X GET "http://127.0.0.1:4444/api/manager/tickets/all?status=closed&priority=high&page=1&limit=10"

# Test search
curl -X GET "http://127.0.0.1:4444/api/manager/tickets/all?search=printer"
```

## Security Considerations

- Endpoint protected by `@login_required` and `@manager_required`
- No SQL injection risk (SQLAlchemy ORM)
- Input validation for all query params
