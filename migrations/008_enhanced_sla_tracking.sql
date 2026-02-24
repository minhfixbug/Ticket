-- Migration: Enhanced SLA Tracking
-- Description: Add customer_confirmed_at, deadline_source fields and ticket_hold_intervals table
-- Date: 2026-02-05

-- Add new columns to tickets table
ALTER TABLE tickets ADD COLUMN customer_confirmed_at DATETIME NULL;
ALTER TABLE tickets ADD COLUMN deadline_source VARCHAR(50) NULL;

-- Create ticket_hold_intervals table
CREATE TABLE IF NOT EXISTS ticket_hold_intervals (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    ticket_id BIGINT NOT NULL,
    started_at DATETIME NOT NULL,
    ended_at DATETIME NULL,
    reason ENUM('WAITING_CUSTOMER_REPLY', 'WAITING_PARTS', 'SCHEDULING', 'OTHER') NULL,
    duration_seconds INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_hold_interval_ticket FOREIGN KEY (ticket_id)
        REFERENCES tickets(id) ON DELETE CASCADE,
    INDEX idx_hold_interval_ticket_id (ticket_id),
    INDEX idx_hold_interval_started_at (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Add index on customer_confirmed_at for SLA queries
CREATE INDEX idx_tickets_customer_confirmed_at ON tickets(customer_confirmed_at);
