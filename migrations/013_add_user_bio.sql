-- ============================================
-- Migration: 013_add_user_bio.sql
-- Purpose: Add optional bio field for user profile modal
-- Date: 2026-02-13
-- ============================================

ALTER TABLE users
    ADD COLUMN bio TEXT NULL AFTER address;

-- ============================================
-- ROLLBACK
-- ============================================
-- ALTER TABLE users DROP COLUMN bio;
