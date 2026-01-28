# Database Migrations - Ticket System

> **Version:** 1.2 | **Updated:** 2026-01-24
> **Database:** MySQL 8.0+ | **Port:** 3636 | **Charset:** utf8mb4
> **Reference:** database-schema-erd.md (v1.3)

---

## Naming Conventions Applied

| Rule         | Convention                      |
| ------------ | ------------------------------- |
| Table names  | Lowercase, plural, snake_case   |
| Column names | Lowercase, singular, snake_case |
| Primary key  | `id` (BIGINT, AUTO_INCREMENT)   |
| Foreign key  | `{singular_table}_id`           |
| Charset      | utf8mb4                         |
| Collation    | utf8mb4_unicode_ci              |

---

## Migration: 001_init_schema.sql

```sql
-- ============================================
-- TICKET SYSTEM - INITIAL SCHEMA
-- Version: 1.0
-- Database: MySQL 8.0+
-- Port: 3636
-- ============================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ============================================
-- 1. COMPANIES (Tenant boundary)
-- ============================================
CREATE TABLE companies (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    address TEXT NULL,
    contact_info VARCHAR(500) NULL,
    service_type ENUM('software', 'hardware') NOT NULL DEFAULT 'software' COMMENT 'Service contract type',
    is_active BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Soft delete / suspend flag',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_name (name),
    INDEX idx_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- NOTE: suspend_reason, suspended_at, suspended_until are stored in audit_logs
-- (action='company.suspended') rather than as separate columns (simpler schema).

-- ============================================
-- 2. USERS (All roles)
-- ============================================
CREATE TABLE users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NULL COMMENT 'NULL only for system_admin; all other roles MUST have company_id',
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(50) NULL,
    role ENUM('customer', 'technician', 'service_manager', 'system_admin') NOT NULL DEFAULT 'customer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_email (email),
    INDEX idx_company (company_id),
    INDEX idx_role (role),
    INDEX idx_email (email),

    CONSTRAINT fk_user_company
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE RESTRICT
    -- NOTE: ON DELETE RESTRICT because company_id NULL is only valid for system_admin.
    -- Company deletion is NOT SUPPORTED in MVP; use is_active=FALSE (suspend) instead.
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 3. CATEGORIES (Problem types)
-- ============================================
CREATE TABLE categories (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NULL,
    priority_default ENUM('critical', 'high', 'medium', 'low') NOT NULL DEFAULT 'medium',
    sort_order INT NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_name (name),
    INDEX idx_active (is_active),
    INDEX idx_sort (sort_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 4. TICKETS (Core entity)
-- NOTE: MVP has NO DELETE endpoint for tickets.
--       Tickets can only be Canceled (status change).
--       This preserves evidence (signatures, photos) for compliance.
-- ============================================
CREATE TABLE tickets (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    customer_id BIGINT NOT NULL,
    assigned_to BIGINT NULL,
    category_id BIGINT NOT NULL,
    subject VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    work_summary TEXT NULL COMMENT 'Final summary of work performed (incl. parts replaced)',
    priority ENUM('critical', 'high', 'medium', 'low') NOT NULL DEFAULT 'medium',
    status ENUM('new', 'assigned', 'in_progress', 'on_hold', 'pending_signoff', 'closed', 'canceled') NOT NULL DEFAULT 'new',
    on_hold_reason ENUM('WAITING_CUSTOMER_REPLY', 'WAITING_PARTS', 'SCHEDULING', 'OTHER') NULL COMMENT 'Structured reason for on_hold status',
    resolution_type ENUM('onsite', 'remote') NULL,
    location_address VARCHAR(500) NOT NULL COMMENT 'Exact service address',
    site_area VARCHAR(255) NOT NULL COMMENT 'Coarse site label for pre-claim preview (no exact address)',
    contact_phone VARCHAR(50) NOT NULL,
    response_due_at TIMESTAMP NULL COMMENT 'SLA: first response deadline',
    resolution_due_at TIMESTAMP NULL COMMENT 'SLA: resolution deadline',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_company (company_id),
    INDEX idx_customer (customer_id),
    INDEX idx_assigned (assigned_to),
    INDEX idx_category (category_id),
    INDEX idx_status (status),
    INDEX idx_priority (priority),
    INDEX idx_created (created_at DESC),
    INDEX idx_unassigned_pool (company_id, status, priority, created_at),

    CONSTRAINT fk_ticket_company
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE RESTRICT,
    CONSTRAINT fk_ticket_customer
        FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE RESTRICT,
    CONSTRAINT fk_ticket_assigned
        FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_ticket_category
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 5. MESSAGES (Conversation thread)
-- ============================================
CREATE TABLE messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    sender_id BIGINT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_ticket (ticket_id),
    INDEX idx_created (created_at),

    CONSTRAINT fk_message_company
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE RESTRICT,
    CONSTRAINT fk_message_ticket
        FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_message_sender
        FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 6. ATTACHMENTS (Files)
-- ============================================
CREATE TABLE attachments (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    message_id BIGINT NULL COMMENT 'NULL = ticket-level, SET = inline with message',
    uploaded_by BIGINT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_url VARCHAR(500) NOT NULL COMMENT 'Internal storage path (never public URL); access via authenticated endpoint',
    file_type VARCHAR(100) NOT NULL,
    file_size BIGINT NOT NULL,
    attachment_type ENUM('problem_photo', 'fixed_photo', 'signature', 'other') NOT NULL DEFAULT 'other',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_ticket (ticket_id),
    INDEX idx_message (message_id),
    INDEX idx_type (attachment_type),

    CONSTRAINT fk_attachment_company
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE RESTRICT,
    CONSTRAINT fk_attachment_ticket
        FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_attachment_message
        FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE,
    CONSTRAINT fk_attachment_uploader
        FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 7. AUDIT_LOGS (Unified audit trail - ticket workflow + admin security)
-- ============================================
CREATE TABLE audit_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    actor_id BIGINT NOT NULL,
    visibility ENUM('public', 'admin') NOT NULL DEFAULT 'admin' COMMENT 'public=customer visible, admin=security events',
    action VARCHAR(100) NOT NULL COMMENT 'Format: resource.action (e.g. ticket.created, user.deleted)',
    target_type VARCHAR(50) NULL COMMENT 'Entity type: ticket, user, company, category, settings',
    target_id BIGINT NULL,
    old_values JSON NULL,
    new_values JSON NULL,
    note TEXT NULL COMMENT 'Additional context',
    ip_address VARCHAR(45) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_actor (actor_id),
    INDEX idx_visibility (visibility),
    INDEX idx_action (action),
    INDEX idx_target (target_type, target_id),
    INDEX idx_created (created_at DESC),
    INDEX idx_ticket_history (target_type, target_id, visibility) COMMENT 'Optimized for ticket timeline queries',

    CONSTRAINT fk_audit_actor
        FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 8. NOTIFICATIONS (In-app alerts)
-- ============================================
CREATE TABLE notifications (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    ticket_id BIGINT NULL,
    type ENUM('ticket_created', 'ticket_assigned', 'status_changed', 'message_received', 'ticket_closed', 'priority_changed', 'ticket_canceled', 'pending_signoff') NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_company_user (company_id, user_id),
    INDEX idx_user_unread (user_id, is_read),
    INDEX idx_user_created (user_id, created_at DESC),

    CONSTRAINT fk_notification_company
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE RESTRICT,
    CONSTRAINT fk_notification_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_notification_ticket
        FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 9. SYSTEM_SETTINGS (Global config)
-- ============================================
CREATE TABLE system_settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL,
    setting_value JSON NOT NULL,
    updated_by BIGINT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_setting_key (setting_key),
    INDEX idx_key (setting_key),

    CONSTRAINT fk_settings_updater
        FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;
```

---

## Migration: 002_seed_categories.sql

```sql
-- ============================================
-- SEED: Default Categories (SOP Section 5.2)
-- ============================================

INSERT INTO categories (name, description, priority_default, sort_order) VALUES
('Emergency', 'Critical system failure requiring immediate attention', 'critical', 1),
('Equipment Failure', 'Non-critical equipment malfunction', 'high', 2),
('Maintenance', 'Scheduled or preventive maintenance', 'medium', 3),
('Installation', 'New equipment or system installation', 'medium', 4),
('Inspection', 'Routine inspection or audit', 'low', 5),
('Consultation', 'Technical advice or consultation', 'low', 6);
```

---

## Migration: 003_seed_admin_user.sql

```sql
-- ============================================
-- SEED: System Admin User
-- Password: Change immediately after deployment!
-- Default password: Admin@123456 (bcrypt hash below)
-- ============================================

INSERT INTO users (company_id, email, password_hash, full_name, phone, role, is_active) VALUES
(NULL, 'admin@system.local', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.zQ.X4.XXXXXX', 'System Administrator', NULL, 'system_admin', TRUE);

-- NOTE: Replace password_hash with actual bcrypt hash before deployment
-- Generate with: python -c "import bcrypt; print(bcrypt.hashpw(b'YourPassword', bcrypt.gensalt()).decode())"
```

---

## Migration: 004_seed_test_data.sql (Dev Only)

```sql
-- ============================================
-- SEED: Test Data (Development Environment Only)
-- DO NOT RUN IN PRODUCTION
-- ============================================

-- Test Companies
INSERT INTO companies (id, name, address, contact_info, service_type) VALUES
(1, 'ABC Manufacturing', '123 Industrial Rd, District 7, HCMC', 'contact@abc.com', 'hardware'),
(2, 'XYZ Corp', '456 Business Ave, District 1, HCMC', 'info@xyz.com', 'software');

-- Test Users (password: Test@12345)
INSERT INTO users (id, company_id, email, password_hash, full_name, phone, role) VALUES
(1, 1, 'john@abc.com', '$2b$12$TestHashHere', 'John Doe', '0901234567', 'customer'),
(2, 2, 'jane@xyz.com', '$2b$12$TestHashHere', 'Jane Smith', '0912345678', 'customer'),
(10, 1, 'mike@service.com', '$2b$12$TestHashHere', 'Mike Tech', '0923456789', 'technician'),
(11, 2, 'sara@service.com', '$2b$12$TestHashHere', 'Sara Tech', '0934567890', 'technician'),
(20, 1, 'manager@service.com', '$2b$12$TestHashHere', 'Manager One', '0945678901', 'service_manager');

-- Test Tickets
INSERT INTO tickets (id, company_id, customer_id, category_id, assigned_to, subject, description, priority, status, location_address, site_area, contact_phone) VALUES
(1001, 1, 1, 2, NULL, 'CNC Machine Error', 'Machine shows E-501 error code', 'high', 'new', '123 Industrial Rd, Building A', 'Building A', '0901234567'),
(1002, 1, 1, 2, 10, 'Conveyor Belt Issue', 'Belt is slipping during operation', 'high', 'assigned', '123 Industrial Rd, Building B', 'Building B', '0901234567'),
(1003, 1, 1, 3, 10, 'Scheduled Maintenance', 'Monthly preventive checkup', 'medium', 'in_progress', '123 Industrial Rd, Building A', 'Building A', '0901234567'),
(1004, 2, 2, 1, 11, 'Emergency Shutdown', 'Production line stopped unexpectedly', 'critical', 'on_hold', '456 Business Ave, Floor 3', 'Floor 3', '0912345678'),
(1005, 1, 1, 6, 10, 'Technical Consultation', 'Need advice on equipment upgrade', 'low', 'closed', '123 Industrial Rd, Building A', 'Building A', '0901234567');
```

---

## SLA Configuration (Due Date Calculation)

> [!WARNING]
> **Placeholder Values:** The SLA hours below are **assumptions for development purposes only**.
> SOP Section 5.2 mentions "Target Response SLA" but does NOT define specific hour values.
> **Confirm with stakeholder before production deployment.** These values should be configurable via `system_settings`.

| Priority | Response Due  | Resolution Due |
| -------- | ------------- | -------------- |
| critical | NOW + 1 hour  | NOW + 4 hours  |
| high     | NOW + 2 hours | NOW + 24 hours |
| medium   | NOW + 4 hours | NOW + 48 hours |
| low      | NOW + 8 hours | NOW + 72 hours |

**Application Logic (configurable):**

```python
SLA_CONFIG = {
    'critical': {'response_hours': 1, 'resolution_hours': 4},
    'high': {'response_hours': 2, 'resolution_hours': 24},
    'medium': {'response_hours': 4, 'resolution_hours': 48},
    'low': {'response_hours': 8, 'resolution_hours': 72},
}

def calculate_due_dates(priority: str, created_at: datetime):
    config = SLA_CONFIG[priority]
    return {
        'response_due_at': created_at + timedelta(hours=config['response_hours']),
        'resolution_due_at': created_at + timedelta(hours=config['resolution_hours']),
    }
```

---

## Rollback Scripts

### Rollback: 001_init_schema.sql

```sql
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS system_settings;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS attachments;
DROP TABLE IF EXISTS messages;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS companies;
SET FOREIGN_KEY_CHECKS = 1;
```

---

## Migration Execution

### Development (Local)

```bash
# Connect to MySQL
mysql -h localhost -P 3636 -u root -p

# Create database
CREATE DATABASE ticket_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ticket_system;

# Run migrations in order
SOURCE migrations/001_init_schema.sql;
SOURCE migrations/002_seed_categories.sql;
SOURCE migrations/003_seed_admin_user.sql;
SOURCE migrations/004_seed_test_data.sql;
```

### Production

```bash
# Via Flask-Migrate (recommended)
flask db upgrade

# Or manual execution (CI/CD)
mysql -h $DB_HOST -P 3636 -u $DB_USER -p$DB_PASS $DB_NAME < migrations/001_init_schema.sql
mysql -h $DB_HOST -P 3636 -u $DB_USER -p$DB_PASS $DB_NAME < migrations/002_seed_categories.sql
mysql -h $DB_HOST -P 3636 -u $DB_USER -p$DB_PASS $DB_NAME < migrations/003_seed_admin_user.sql
# DO NOT run 004_seed_test_data.sql in production
```

---

## Verification Queries

```sql
-- Check all tables created
SHOW TABLES;

-- Verify categories seeded
SELECT id, name, priority_default, sort_order FROM categories ORDER BY sort_order;

-- Verify indexes
SHOW INDEX FROM tickets;
SHOW INDEX FROM notifications;

-- Check foreign keys
SELECT
    CONSTRAINT_NAME, TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'ticket_system' AND REFERENCED_TABLE_NAME IS NOT NULL;
```
