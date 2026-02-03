---
title: "Phase 1: Database Migration - Add closed_at Column"
status: pending
effort: 30m
---

# Phase 1: Database Migration

## Overview

Add `closed_at` timestamp column to tickets table for accurate resolution time calculation.

## Context Links

- Ticket Model: `app/models/ticket.py`
- Migration Pattern: `migrations/006_add_company_is_active.sql`

## Requirements

- Add `closed_at` DATETIME column (nullable)
- Column populated when ticket status changes to CLOSED
- Backfill existing closed tickets with `updated_at` value

## Files to Create/Modify

### 1. New: `migrations/007_add_closed_at.sql`

```sql
-- Add closed_at column to tickets table
ALTER TABLE tickets ADD COLUMN closed_at DATETIME NULL;

-- Backfill existing closed tickets with updated_at
UPDATE tickets SET closed_at = updated_at WHERE status = 'closed' AND closed_at IS NULL;

-- Add index for date range queries
CREATE INDEX idx_tickets_closed_at ON tickets(closed_at);
```

### 2. Modify: `app/models/ticket.py`

Add after line 129 (`updated_at` field):

```python
closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
```

Update `to_dict()` method - add after `updated_at` serialization (around line 174):

```python
"closed_at": self.closed_at.isoformat() + "Z" if self.closed_at else None,
```

### 3. Modify: `app/routes/tickets.py`

In the status update logic, when status changes to CLOSED, set `closed_at`:

```python
# When setting status to CLOSED
if new_status == TicketStatus.CLOSED:
    ticket.closed_at = datetime.utcnow()
```

## Implementation Steps

1. [ ] Create migration file `migrations/007_add_closed_at.sql`
2. [ ] Add `closed_at` field to Ticket model
3. [ ] Update `to_dict()` to include `closed_at`
4. [ ] Modify ticket routes to set `closed_at` when closing
5. [ ] Run migration: `python apply_migration.py` or direct SQL

## Validation

```sql
-- Verify column exists
DESCRIBE tickets;

-- Verify backfill worked
SELECT id, status, closed_at, updated_at FROM tickets WHERE status = 'closed';
```

## Risk Assessment

- **Low Risk**: Simple ALTER TABLE, nullable column
- **Rollback**: `ALTER TABLE tickets DROP COLUMN closed_at;`
