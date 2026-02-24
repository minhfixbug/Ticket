-- Migration: Make category_id nullable in tickets table
-- Description: Allow tickets to be created without a category initially
-- Date: 2026-02-06

-- Modify category_id column to allow NULL values
ALTER TABLE tickets MODIFY COLUMN category_id BIGINT NULL;
