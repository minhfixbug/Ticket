---
title: "Ticket Timeline & View Profile Modal"
description: "Add timeline view in technician portal and profile modal in manager dashboard"
status: pending
priority: P2
effort: 3h
branch: main
tags: [feature, ui, technician-portal, manager-portal]
created: 2026-02-03
---

# Ticket Timeline & View Profile Modal

## Overview

Two UI features for existing portals:
1. **Ticket Timeline** - Visual history in technician ticket detail page
2. **View Profile Modal** - Team member profile popup in manager dashboard

## Phase Summary

| Phase | Description | Effort | Status |
|-------|-------------|--------|--------|
| 1 | [Ticket Timeline API](./phase-01-timeline-api.md) | 30min | pending |
| 2 | [Ticket Timeline UI](./phase-02-timeline-ui.md) | 1h | pending |
| 3 | [View Profile Modal](./phase-03-profile-modal.md) | 1h | pending |
| 4 | [Testing & Polish](./phase-04-testing.md) | 30min | pending |

## Key Dependencies

- AuditLog model exists with `to_dict()` method
- User model has `to_dict()` method
- Bootstrap 5.3 modals already used (holdModal, completeModal patterns)
- CSS variables defined (--bg-card, --border-color, etc.)
- `escapeHtml()` and `formatDate()` functions exist in templates

## Architecture

```
Feature 1: Timeline
├── API: GET /api/tickets/<id>/timeline
├── UI: New section in ticket_detail.html
└── Data: AuditLog filtered by target_type=ticket, target_id=<id>

Feature 2: Profile Modal
├── API: GET /api/users/<id> (existing or new)
├── UI: Modal + "View Profile" button on team cards
└── Data: User model fields
```

## Success Criteria

- [ ] Timeline shows chronological ticket events with icons
- [ ] Timeline displays actor name, action, timestamp, notes
- [ ] Profile modal shows user details (name, email, phone, role, avatar)
- [ ] Both features match existing UI patterns
- [ ] XSS prevention via escapeHtml()
