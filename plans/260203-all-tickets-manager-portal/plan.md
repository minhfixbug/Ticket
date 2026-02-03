---
title: "All Tickets Feature for Manager/Admin Portal"
description: "Add comprehensive ticket listing page with filters, pagination, and SLA indicators for managers and admins"
status: pending
priority: P2
effort: 4h
branch: main
tags: [manager, admin, tickets, sla, pagination]
created: 2026-02-03
---

# All Tickets Feature - Manager/Admin Portal

## Overview

Add a new "All Tickets" page accessible to SERVICE_MANAGER and SYSTEM_ADMIN roles. Displays all tickets with filtering, sorting, pagination, and SLA breach indicators.

## Phases

| Phase | Description | Status | Effort |
|-------|-------------|--------|--------|
| 1 | Database Migration - Add `closed_at` column | pending | 30m |
| 2 | Backend API Endpoint | pending | 1.5h |
| 3 | Frontend Template | pending | 1.5h |
| 4 | Navigation Integration | pending | 30m |

## Dependencies

- Existing `@manager_required` decorator in `app/routes/manager.py`
- Bootstrap 5.3 styling patterns from existing dashboards
- Ticket model with SLA fields (`resolution_due_at`)

## Files to Modify/Create

**New Files:**
- `migrations/007_add_closed_at.sql`
- `app/templates/manager/all_tickets.html`

**Modified Files:**
- `app/models/ticket.py` - Add `closed_at` field
- `app/routes/manager.py` - Add `/tickets/all` endpoint
- `app/routes/tickets.py` - Set `closed_at` on status CLOSED
- `app/templates/manager/dashboard.html` - Add nav link
- `app/templates/admin/dashboard.html` - Add nav link

## Success Criteria

- [ ] Manager/Admin can access All Tickets page
- [ ] Table shows all required columns
- [ ] Filters work: status, priority, technician, date range, search
- [ ] Pagination works correctly
- [ ] Resolution time displays in "Xd Yh" format
- [ ] SLA indicator: green (on-time) / red (breached)
- [ ] Responsive design (mobile-friendly)
