---
title: "Phase 4: Navigation Integration"
status: pending
effort: 30m
---

# Phase 4: Navigation Integration

## Overview

Add "All Tickets" navigation link to manager and admin dashboard templates.

## Context Links

- Manager Dashboard: `app/templates/manager/dashboard.html`
- Admin Dashboard: `app/templates/admin/dashboard.html`

## Requirements

- Add "All Tickets" link in navbar for both portals
- Link should be visible and accessible
- Active state styling when on All Tickets page

## Files to Modify

### 1. `app/templates/manager/dashboard.html`

Find the navbar section (around line 70-100) and add the All Tickets link:

```html
<!-- In the navbar nav section, add after Dashboard link -->
<a class="nav-link" href="/manager/tickets">
    <i class="bi bi-list-task me-1"></i>All Tickets
</a>
```

### 2. `app/templates/admin/dashboard.html`

Find the navbar section and add the All Tickets link:

```html
<!-- In the navbar nav section, add after Dashboard link -->
<a class="nav-link" href="/manager/tickets">
    <i class="bi bi-list-task me-1"></i>All Tickets
</a>
```

## Implementation Steps

1. [ ] Add nav link to manager dashboard template
2. [ ] Add nav link to admin dashboard template
3. [ ] Verify link appears in navigation
4. [ ] Test navigation works correctly

## Validation

- Login as SERVICE_MANAGER, verify "All Tickets" link visible
- Login as SYSTEM_ADMIN, verify "All Tickets" link visible
- Click link, verify navigation to `/manager/tickets`
