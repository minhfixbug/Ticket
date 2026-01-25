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