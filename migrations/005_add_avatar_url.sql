-- Add avatar_url column to users table
-- Run: Already applied via Python script on 2026-01-27

ALTER TABLE users ADD COLUMN avatar_url VARCHAR(500) NULL;
