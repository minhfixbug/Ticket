-- Migration: Add SLA A/B performance tracking fields
-- Description: Add baseline timestamps, computed duration snapshots, and SLA result for technician KPI
-- Date: 2026-02-09

-- Add SLA A/B fields to tickets table
ALTER TABLE tickets ADD COLUMN sla_started_at DATETIME NULL;
ALTER TABLE tickets ADD COLUMN pending_signoff_at DATETIME NULL;
ALTER TABLE tickets ADD COLUMN effective_resolution_seconds INT NULL;
ALTER TABLE tickets ADD COLUMN hold_excluded_seconds INT NULL;
ALTER TABLE tickets ADD COLUMN sla_result VARCHAR(20) NULL;

-- Add indexes for SLA list/filter and analytics queries
CREATE INDEX idx_tickets_sla_started_at ON tickets(sla_started_at);
CREATE INDEX idx_tickets_pending_signoff_at ON tickets(pending_signoff_at);
CREATE INDEX idx_tickets_sla_result ON tickets(sla_result);
