-- ============================================
-- SEED: System Admin User
-- Password: Change immediately after deployment!
-- Default password: Admin@123456 (bcrypt hash below)
-- ============================================

INSERT INTO users (company_id, email, password_hash, full_name, phone, role, is_active) VALUES
(NULL, 'admin@system.local', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.zQ.X4.XXXXXX', 'System Administrator', NULL, 'system_admin', TRUE);

-- NOTE: Replace password_hash with actual bcrypt hash before deployment
-- Generate with: python -c "import bcrypt; print(bcrypt.hashpw(b'YourPassword', bcrypt.gensalt()).decode())"