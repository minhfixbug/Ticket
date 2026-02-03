-- Migration 007: Add closed_at column to tickets table
-- Purpose: Track when ticket was closed for resolution time calculation

-- Add closed_at column
ALTER TABLE tickets ADD COLUMN closed_at DATETIME NULL AFTER resolution_due_at;

-- Create index for performance on date queries
CREATE INDEX idx_tickets_closed_at ON tickets(closed_at);

-- Backfill existing closed tickets using updated_at as approximate closed time
UPDATE tickets
SET closed_at = updated_at
WHERE status = 'closed' AND closed_at IS NULL;
