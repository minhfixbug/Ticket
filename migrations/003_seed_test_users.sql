-- =====================================================
-- Seed Users: Test accounts for each role
-- =====================================================
-- Password for all accounts: Test@123
-- Password hash generated with bcrypt

-- First, ensure a test company exists
INSERT INTO companies (id, name, address, contact_info, service_type, is_active, created_at, updated_at)
VALUES (1, 'Test Company', '123 Test Street, Ho Chi Minh City', '0901234567', 'hardware', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE name = name;

-- =====================================================
-- Test Users
-- =====================================================
-- Password: Test@123 (bcrypt hash)

-- Customer Account
INSERT INTO users (company_id, email, password_hash, full_name, phone, role, is_active, created_at, updated_at)
VALUES (1, 'customer@test.com', '$2b$12$BoZ9nMCrbGwHDNjKsK/kh.9xBweozUwzY9oEeY/98qS/ek1R4awci', 'Test Customer', '0901111111', 'customer', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE email = email;

-- Technician Account
INSERT INTO users (company_id, email, password_hash, full_name, phone, role, is_active, created_at, updated_at)
VALUES (1, 'tech@test.com', '$2b$12$BoZ9nMCrbGwHDNjKsK/kh.9xBweozUwzY9oEeY/98qS/ek1R4awci', 'Test Technician', '0902222222', 'technician', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE email = email;

-- Service Manager Account
INSERT INTO users (company_id, email, password_hash, full_name, phone, role, is_active, created_at, updated_at)
VALUES (1, 'manager@test.com', '$2b$12$BoZ9nMCrbGwHDNjKsK/kh.9xBweozUwzY9oEeY/98qS/ek1R4awci', 'Test Manager', '0903333333', 'service_manager', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE email = email;

-- System Admin Account (no company_id needed)
INSERT INTO users (company_id, email, password_hash, full_name, phone, role, is_active, created_at, updated_at)
VALUES (NULL, 'admin@test.com', '$2b$12$BoZ9nMCrbGwHDNjKsK/kh.9xBweozUwzY9oEeY/98qS/ek1R4awci', 'System Admin', '0904444444', 'system_admin', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE email = email;

-- =====================================================
-- Summary of Test Accounts
-- =====================================================
-- | Email              | Password  | Role            |
-- |--------------------|-----------|-----------------|
-- | customer@test.com  | Test@123  | customer        |
-- | tech@test.com      | Test@123  | technician      |
-- | manager@test.com   | Test@123  | service_manager |
-- | admin@test.com     | Test@123  | system_admin    |
-- =====================================================
