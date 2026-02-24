-- ============================================
-- Migration: 014_add_user_email_verification.sql
-- Purpose: Add email verification fields to users
-- Date: 2026-02-13
-- ============================================

ALTER TABLE users
    ADD COLUMN email_verified TINYINT(1) NOT NULL DEFAULT 0 AFTER is_active,
    ADD COLUMN verification_token VARCHAR(64) NULL AFTER email_verified;

CREATE UNIQUE INDEX ix_users_verification_token ON users (verification_token);

-- ============================================
-- ROLLBACK
-- ============================================
-- DROP INDEX ix_users_verification_token ON users;
-- ALTER TABLE users
--     DROP COLUMN verification_token,
--     DROP COLUMN email_verified;
