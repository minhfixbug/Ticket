# Database Schema & ERD - Ticket System

> **Updated:** 2026-01-24 | **Version:** 1.3 (Audit Log Unification)
> **Reference:** TEAMPL-SOP-033-Service Ticket System
> **Tech:** Python/Flask + MySQL 8.0+

## Entity Relationship Diagram (Mermaid v11)

```mermaid
erDiagram
    %% ============================================
    %% TICKET SYSTEM - ERD v1.3 (Unified Audit)
    %% Tech: Flask + MySQL 8.0+
    %% Multi-tenant: Company-based isolation
    %% Single audit table for all events (public + admin)
    %% ============================================

    COMPANY {
        bigint id PK
        varchar name "max 255, NOT NULL"
        text address "nullable"
        varchar contact_info "max 500, nullable"
        enum service_type "software|hardware, NOT NULL"
        boolean is_active "default true, suspend flag"
        timestamp created_at
        timestamp updated_at
    }

    USER {
        bigint id PK
        bigint company_id FK "nullable ONLY for system_admin"
        varchar email "max 255, UNIQUE"
        varchar password_hash "max 255"
        varchar full_name "max 255"
        varchar phone "max 50, nullable"
        enum role "customer|technician|service_manager|system_admin"
        boolean is_active "default true"
        timestamp created_at
        timestamp updated_at
    }

    CATEGORY {
        bigint id PK
        varchar name "max 100, UNIQUE"
        text description "nullable"
        enum priority_default "critical|high|medium|low"
        int sort_order "default 0"
        boolean is_active "default true"
        timestamp created_at
        timestamp updated_at
    }

    TICKET {
        bigint id PK
        bigint company_id FK
        bigint customer_id FK
        bigint assigned_to FK "nullable"
        bigint category_id FK
        varchar subject "max 255"
        text description
        text work_summary "nullable, final summary of work performed"
        enum priority "critical|high|medium|low"
        enum status "new|assigned|in_progress|on_hold|pending_signoff|closed|canceled"
        enum on_hold_reason "WAITING_CUSTOMER_REPLY|WAITING_PARTS|SCHEDULING|OTHER, nullable"
        enum resolution_type "onsite|remote, nullable"
        varchar location_address "max 500"
        varchar site_area "max 255, coarse label for pre-claim preview"
        varchar contact_phone "max 50"
        timestamp response_due_at "nullable, calculated from priority"
        timestamp resolution_due_at "nullable, calculated from priority"
        timestamp created_at
        timestamp updated_at
    }

    ATTACHMENT {
        bigint id PK
        bigint company_id FK
        bigint ticket_id FK
        bigint message_id FK "nullable, for inline message attachments"
        bigint uploaded_by FK
        varchar file_name "max 255"
        varchar file_url "max 500, internal path (authenticated download)"
        varchar file_type "max 100"
        bigint file_size
        enum attachment_type "problem_photo|fixed_photo|signature|other"
        timestamp created_at
    }

    MESSAGE {
        bigint id PK
        bigint company_id FK
        bigint ticket_id FK
        bigint sender_id FK
        text content
        timestamp created_at
    }

    AUDIT_LOG {
        bigint id PK
        bigint actor_id FK
        enum visibility "admin|public"
        varchar action "max 100"
        varchar target_type "max 50, nullable"
        bigint target_id "nullable"
        json old_values "nullable"
        json new_values "nullable"
        text note "nullable"
        varchar ip_address "max 45, nullable"
        timestamp created_at
    }

    NOTIFICATION {
        bigint id PK
        bigint company_id FK
        bigint user_id FK
        bigint ticket_id FK "nullable"
        enum type
        varchar title "max 255"
        text message
        boolean is_read "default false"
        timestamp created_at
    }

    SYSTEM_SETTINGS {
        int id PK
        varchar setting_key "max 100, UNIQUE"
        json setting_value
        bigint updated_by FK "nullable"
        timestamp updated_at
    }

    %% ============================================
    %% RELATIONSHIPS
    %% ============================================

    COMPANY ||--o{ USER : "has"
    COMPANY ||--o{ TICKET : "owns"
    USER ||--o{ TICKET : "creates (customer)"
    USER ||--o{ TICKET : "assigned (technician)"
    CATEGORY ||--o{ TICKET : "classifies"
    TICKET ||--o{ ATTACHMENT : "has"
    TICKET ||--o{ MESSAGE : "has"
    TICKET ||--o{ AUDIT_LOG : "logs (public)"
    MESSAGE ||--o{ ATTACHMENT : "has (inline)"
    USER ||--o{ MESSAGE : "sends"
    USER ||--o{ ATTACHMENT : "uploads"
    USER ||--o{ AUDIT_LOG : "performs actions"
    NOTIFICATION }o--o{ USER : "recipient"
    NOTIFICATION }o--o{ TICKET : "references"
    AUDIT_LOG }o--o{ USER : "target"
    AUDIT_LOG }o--o{ COMPANY : "target"
    AUDIT_LOG }o--o{ CATEGORY : "target"
    AUDIT_LOG }o--o{ SYSTEM_SETTINGS : "may modify"
    SYSTEM_SETTINGS }o--o{ USER : "updated by"
```

---

## Schema Details

### 1. COMPANY

Top-level tenant unit for multi-tenancy isolation.

| Column       | Type         | Constraints                  | Description           |
| ------------ | ------------ | ---------------------------- | --------------------- |
| id           | BIGINT       | PK, AUTO_INCREMENT           | Primary key           |
| name         | VARCHAR(255) | NOT NULL                     | Company name          |
| address      | TEXT         | NULL                         | Physical address      |
| contact_info | VARCHAR(500) | NULL                         | Contact details       |
| service_type | ENUM         | NOT NULL, DEFAULT 'software' | Service contract type |
| created_at   | TIMESTAMP    | NOT NULL, DEFAULT NOW        | Created               |
| updated_at   | TIMESTAMP    | NOT NULL, ON UPDATE          | Updated               |

**Enum:**

```python
class ServiceType(Enum):
    SOFTWARE = 'software'
    HARDWARE = 'hardware'
```

**Index:** `idx_name` on (name)

---

### 2. USER

All system users with role-based access control.

| Column        | Type         | Constraints                  | Description    |
| ------------- | ------------ | ---------------------------- | -------------- |
| id            | BIGINT       | PK, AUTO_INCREMENT           | Primary key    |
| company_id    | BIGINT       | FK → company, NOT NULL       | Parent company |
| email         | VARCHAR(255) | UNIQUE, NOT NULL             | Login email    |
| password_hash | VARCHAR(255) | NOT NULL                     | Bcrypt hash    |
| full_name     | VARCHAR(255) | NOT NULL                     | Display name   |
| phone         | VARCHAR(50)  | NULL                         | Contact phone  |
| role          | ENUM         | NOT NULL, DEFAULT 'customer' | User role      |
| is_active     | BOOLEAN      | DEFAULT true                 | Soft delete    |
| created_at    | TIMESTAMP    | NOT NULL                     | Created        |
| updated_at    | TIMESTAMP    | NOT NULL                     | Updated        |

**Enums:**

```python
class UserRole(Enum):
    CUSTOMER = 'customer'         # Submit tickets, view own
    TECHNICIAN = 'technician'     # Claim, work, close tickets
    SERVICE_MANAGER = 'service_manager'  # View all, override priority
    SYSTEM_ADMIN = 'system_admin' # Full access, config
```

**Indexes:**

- `idx_org` on (company_id)
- `idx_role` on (role)
- `idx_email` on (email)

---

### 3. CATEGORY

Problem categories with auto-priority mapping.

| Column           | Type         | Constraints                | Description       |
| ---------------- | ------------ | -------------------------- | ----------------- |
| id               | BIGINT       | PK, AUTO_INCREMENT         | Primary key       |
| name             | VARCHAR(100) | UNIQUE, NOT NULL           | Category name     |
| description      | TEXT         | NULL                       | Description       |
| priority_default | ENUM         | NOT NULL, DEFAULT 'medium' | Auto-set priority |
| sort_order       | INT          | DEFAULT 0                  | Display order     |
| is_active        | BOOLEAN      | DEFAULT true               | Soft delete       |
| created_at       | TIMESTAMP    | NOT NULL                   | Created           |
| updated_at       | TIMESTAMP    | NOT NULL                   | Updated           |

**Indexes:**

- `idx_active` on (is_active)
- `idx_sort` on (sort_order)

**Note:** Priority auto-mapped from category. Only Manager can override.

---

### 4. TICKET

Core service request entity with state machine. Timestamps derived from AUDIT_LOG.

| Column            | Type         | Constraints             | Description                                                                  |
| ----------------- | ------------ | ----------------------- | ---------------------------------------------------------------------------- |
| id                | BIGINT       | PK, AUTO_INCREMENT      | Primary key                                                                  |
| company_id        | BIGINT       | FK → company, NOT NULL  | Tenant                                                                       |
| customer_id       | BIGINT       | FK → user, NOT NULL     | Requester                                                                    |
| assigned_to       | BIGINT       | FK → user, NULL         | Assigned technician                                                          |
| category_id       | BIGINT       | FK → category, NOT NULL | Problem type                                                                 |
| subject           | VARCHAR(255) | NOT NULL                | Title                                                                        |
| description       | TEXT         | NOT NULL                | Problem detail                                                               |
| work_summary      | TEXT         | NULL                    | Final summary of work performed (incl. parts replaced)                       |
| priority          | ENUM         | NOT NULL                | Priority level                                                               |
| status            | ENUM         | NOT NULL, DEFAULT 'new' | Current status                                                               |
| on_hold_reason    | ENUM         | NULL                    | Structured reason (WAITING_CUSTOMER_REPLY, WAITING_PARTS, SCHEDULING, OTHER) |
| resolution_type   | ENUM         | NULL                    | onsite or remote                                                             |
| location_address  | VARCHAR(500) | NOT NULL                | Service location (exact address)                                             |
| site_area         | VARCHAR(255) | NOT NULL                | Coarse site label for pre-claim preview (no exact address)                   |
| contact_phone     | VARCHAR(50)  | NOT NULL                | Contact number                                                               |
| response_due_at   | TIMESTAMP    | NULL                    | calculated from priority                                                     |
| resolution_due_at | TIMESTAMP    | NULL                    | calculated from priority                                                     |
| created_at        | TIMESTAMP    | NOT NULL                | Created                                                                      |
| updated_at        | TIMESTAMP    | NOT NULL                | Updated                                                                      |

**Removed columns (derive from AUDIT_LOG):**

- `claimed_at` → query audit_log WHERE action='ticket.claimed' AND target_type='ticket'
- `closed_at` → query audit_log WHERE action='ticket.closed' AND target_type='ticket'

**Deferred to Phase 2:**

- `rating`, `feedback` - customer satisfaction feature
- `preferred_time` - unclear requirement

**Enums:**

```python
class TicketPriority(Enum):
    CRITICAL = 'critical'  # Red
    HIGH = 'high'          # Orange
    MEDIUM = 'medium'      # Yellow
    LOW = 'low'            # Green

class TicketStatus(Enum):
    NEW = 'new'                      # Unassigned pool
    ASSIGNED = 'assigned'            # Claimed by technician
    IN_PROGRESS = 'in_progress'      # Work started
    ON_HOLD = 'on_hold'              # Paused (see on_hold_reason)
    PENDING_SIGNOFF = 'pending_signoff'  # Awaiting sign-off
    CLOSED = 'closed'                # Completed
    CANCELED = 'canceled'            # Withdrawn

class OnHoldReason(Enum):
    WAITING_CUSTOMER_REPLY = 'WAITING_CUSTOMER_REPLY'
    WAITING_PARTS = 'WAITING_PARTS'
    SCHEDULING = 'SCHEDULING'
    OTHER = 'OTHER'

class ResolutionType(Enum):
    ONSITE = 'onsite'    # On-site with signature
    REMOTE = 'remote'    # Remote guidance
```

**Status Flow:**

```
New → Assigned → In Progress ⇄ On Hold → Pending Sign-Off → Closed
 ↓
Canceled (Customer while New, or by policy with reason)
```

**Indexes:**

- `idx_company` on (company_id)
- `idx_customer` on (customer_id)
- `idx_assigned` on (assigned_to)
- `idx_status` on (status)
- `idx_priority` on (priority)
- `idx_created` on (created_at DESC)
- `idx_unassigned_pool` on (company_id, status, priority, created_at) — optimized for tenant-scoped pool

> [!CAUTION]
> **Pre-claim Visibility (SOP Table 14):** Technician viewing unclaimed tickets (status='new') MUST only see:
>
> - `ticket_id, subject, category, priority, site_area, created_at, attachments_count`
>
> **DO NOT expose before claim:** `location_address` (exact address), `description` (full detail), customer PII, photos, message thread. Enforce in API layer.

---

### 5. ATTACHMENT

Files uploaded to tickets or messages. Supports inline message attachments.

| Column          | Type         | Constraints               | Description                              |
| --------------- | ------------ | ------------------------- | ---------------------------------------- |
| id              | BIGINT       | PK, AUTO_INCREMENT        | Primary key                              |
| company_id      | BIGINT       | FK → company, NOT NULL    | Tenant isolation                         |
| ticket_id       | BIGINT       | FK → ticket, NOT NULL     | Parent ticket                            |
| message_id      | BIGINT       | FK → message, NULL        | If inline with message                   |
| uploaded_by     | BIGINT       | FK → user, NOT NULL       | Uploader                                 |
| file_name       | VARCHAR(255) | NOT NULL                  | Original name                            |
| file_url        | VARCHAR(500) | NOT NULL                  | Internal storage path (never public URL) |
| file_type       | VARCHAR(100) | NOT NULL                  | MIME type                                |
| file_size       | BIGINT       | NOT NULL                  | Size in bytes                            |
| attachment_type | ENUM         | NOT NULL, DEFAULT 'other' | Usage type                               |
| created_at      | TIMESTAMP    | NOT NULL                  | Created                                  |

**Attachment Scope:**

- `message_id = NULL` → Ticket-level (initial problem photos, fixed photos)
- `message_id = 123` → Inline with message (conversation attachments)

**Enums:**

```python
class AttachmentType(Enum):
    PROBLEM_PHOTO = 'problem_photo'  # Customer uploads at creation
    FIXED_PHOTO = 'fixed_photo'      # Technician uploads after fix
    SIGNATURE = 'signature'          # Paper signature photo for onsite closure
    OTHER = 'other'                  # General/message attachments
```

**Indexes:**

- `idx_ticket` on (ticket_id)
- `idx_message` on (message_id)
- `idx_type` on (attachment_type)

**Cascade:** DELETE ticket → DELETE attachments

---

### 6. MESSAGE

Conversation thread on tickets. Can have inline attachments.

| Column     | Type      | Constraints            | Description      |
| ---------- | --------- | ---------------------- | ---------------- |
| id         | BIGINT    | PK, AUTO_INCREMENT     | Primary key      |
| company_id | BIGINT    | FK → company, NOT NULL | Tenant isolation |
| ticket_id  | BIGINT    | FK → ticket, NOT NULL  | Parent ticket    |
| sender_id  | BIGINT    | FK → user, NOT NULL    | Message author   |
| content    | TEXT      | NOT NULL               | Message body     |
| created_at | TIMESTAMP | NOT NULL               | Created          |

**Indexes:**

- `idx_ticket` on (ticket_id)
- `idx_created` on (created_at)

**Cascade:** DELETE ticket → DELETE messages → DELETE related attachments

**Note:** All messages visible to customer. No internal notes (YAGNI).

---

### 7. AUDIT_LOG

**Unified audit trail** for all system events - ticket workflow (public visibility) and admin security (admin visibility).

| Column      | Type         | Constraints               | Description                   |
| ----------- | ------------ | ------------------------- | ----------------------------- |
| id          | BIGINT       | PK, AUTO_INCREMENT        | Primary key                   |
| actor_id    | BIGINT       | FK → user, NOT NULL       | Who performed action          |
| visibility  | ENUM         | NOT NULL, DEFAULT 'admin' | Who can see this log          |
| action      | VARCHAR(100) | NOT NULL                  | Action type (dot notation)    |
| target_type | VARCHAR(50)  | NULL                      | Entity affected               |
| target_id   | BIGINT       | NULL                      | ID of affected entity         |
| old_values  | JSON         | NULL                      | Previous state                |
| new_values  | JSON         | NULL                      | New state                     |
| note        | TEXT         | NULL                      | Additional context            |
| ip_address  | VARCHAR(45)  | NULL                      | Client IP (security tracking) |
| created_at  | TIMESTAMP    | NOT NULL                  | When action occurred          |

**Visibility Levels:**

- `public` - Visible to customers/staff (ticket workflow events)
- `admin` - Visible to system admins only (security events)

**Action Format:** `resource.action` (e.g., `ticket.created`, `ticket.status_changed`, `user.deleted`)

**Enums:**

```python
class AuditVisibility(Enum):
    PUBLIC = 'public'    # Ticket history - customer visible
    ADMIN = 'admin'      # Security events - admin only

class AuditAction(Enum):
    # Ticket events (public visibility)
    TICKET_CREATED = 'ticket.created'
    TICKET_CLAIMED = 'ticket.claimed'
    TICKET_STATUS_CHANGED = 'ticket.status_changed'
    TICKET_PRIORITY_CHANGED = 'ticket.priority_changed'
    TICKET_MESSAGE_ADDED = 'ticket.message_added'
    TICKET_ATTACHMENT_ADDED = 'ticket.attachment_added'
    TICKET_CLOSED = 'ticket.closed'
    TICKET_CANCELED = 'ticket.canceled'

    # Admin events (admin visibility)
    USER_CREATED = 'user.created'
    USER_UPDATED = 'user.updated'
    USER_DELETED = 'user.deleted'
    COMPANY_CREATED = 'company.created'
    COMPANY_UPDATED = 'company.updated'
    COMPANY_SUSPENDED = 'company.suspended'
    SETTINGS_UPDATED = 'settings.updated'
```

**Indexes:**

- `idx_actor` on (actor_id)
- `idx_visibility` on (visibility)
- `idx_action` on (action)
- `idx_target` on (target_type, target_id)
- `idx_created` on (created_at DESC)
- `idx_ticket_history` on (target_type, target_id, visibility) — optimized for ticket timeline queries

**Cascade:** If actor user deleted, keep audit logs (preserve history).

**Query Examples:**

> [!WARNING]
> **TENANT LEAKAGE PREVENTION:** AUDIT_LOG is a global table (no company_id). All queries for ticket audit must START from tenant-scoped ticket ownership check, then JOIN to audit_logs.

```sql
-- SAFE: Get ticket timeline (tenant-scoped)
-- Step 1: Verify ticket ownership first
SELECT t.id FROM tickets t
WHERE t.id = :ticket_id AND t.company_id = :user_company_id;

-- Step 2: Only if Step 1 returns row, then query audit
SELECT al.* FROM audit_logs al
WHERE al.target_type = 'ticket' AND al.target_id = :ticket_id
  AND al.visibility = 'public'
ORDER BY al.created_at;

-- SAFE: Combined query with JOIN (recommended for API)
SELECT al.*
FROM tickets t
JOIN audit_logs al ON al.target_type = 'ticket' AND al.target_id = t.id
WHERE t.id = :ticket_id
  AND t.company_id = :user_company_id  -- CRITICAL: tenant isolation
  AND al.visibility = 'public'
ORDER BY al.created_at;

-- UNSAFE (DO NOT USE): Direct query without ownership check
-- SELECT * FROM audit_logs WHERE target_type='ticket' AND target_id=?;
-- ^^^ This allows cross-tenant data access if attacker guesses ticket_id!
```

```sql
-- Get claimed_at timestamp (with ownership check)
SELECT al.created_at as claimed_at
FROM tickets t
JOIN audit_logs al ON al.target_type = 'ticket' AND al.target_id = t.id
WHERE t.id = :ticket_id
  AND t.company_id = :user_company_id
  AND al.action = 'ticket.claimed'
LIMIT 1;
LIMIT 1;

-- Get all admin security events
SELECT * FROM audit_log WHERE visibility = 'admin' ORDER BY created_at DESC;
```

---

### 8. NOTIFICATION

Supports in-app alerts (Bell Icon) and dropdown lists.

| Column     | Type         | Constraints            | Description                    |
| ---------- | ------------ | ---------------------- | ------------------------------ |
| id         | BIGINT       | PK, AUTO_INCREMENT     | Primary key                    |
| company_id | BIGINT       | FK → company, NOT NULL | Tenant isolation               |
| user_id    | BIGINT       | FK → user, NOT NULL    | Recipient ID                   |
| ticket_id  | BIGINT       | FK → ticket, NULL      | Link to ticket (if applicable) |
| type       | ENUM         | NOT NULL               | Determines icon/color in UI    |
| title      | VARCHAR(255) | NOT NULL               | Bold header text               |
| message    | TEXT         | NOT NULL               | Body text                      |
| is_read    | BOOLEAN      | DEFAULT false          | Read status (Red dot logic)    |
| created_at | TIMESTAMP    | NOT NULL               | Timestamp for sorting          |

**Enums:**

```python
class NotificationType(Enum):
    TICKET_CREATED = 'ticket_created'      # New ticket (technicians in same company)
    TICKET_ASSIGNED = 'ticket_assigned'    # Ticket claimed (customer)
    STATUS_CHANGED = 'status_changed'      # Status updated (customer)
    MESSAGE_RECEIVED = 'message_received'  # New message (recipient)
    TICKET_CLOSED = 'ticket_closed'        # Ticket closed (customer)
    PRIORITY_CHANGED = 'priority_changed'  # Priority escalated (technician)
    TICKET_CANCELED = 'ticket_canceled'    # Ticket canceled (technicians)
    PENDING_SIGNOFF = 'pending_signoff'    # Awaiting confirmation (customer)
```

**Indexes:**

- `idx_company_user` on (company_id, user_id) — Tenant isolation
- `idx_user_unread` on (user_id, is_read) — Optimized for "Red Badge" count
- `idx_created` on (created_at DESC) — Optimized for newest alerts first

**Cascade:** DELETE user → DELETE notifications; DELETE ticket → SET NULL on ticket_id

---

### 9. SYSTEM_SETTINGS

System-wide configuration settings.

| Column        | Type         | Constraints             | Description                   |
| ------------- | ------------ | ----------------------- | ----------------------------- |
| id            | INT          | PK, AUTO_INCREMENT      | Primary key                   |
| setting_key   | VARCHAR(100) | UNIQUE, NOT NULL        | Setting identifier            |
| setting_value | JSON         | NOT NULL                | Setting value (flexible type) |
| updated_by    | BIGINT       | FK → user               | Admin who last changed        |
| updated_at    | TIMESTAMP    | NOT NULL, ON UPDATE NOW | Last update timestamp         |

**Default Settings:**

```json
{
  "polling_interval": 30,
  "email_enabled": false,
  "email_from": "noreply@ticketsystem.com",
  "sla_warning_hours": 2,
  "maintenance_mode": false
}
```

**Indexes:**

- `idx_key` on (setting_key)

---

## Seed Data

### Default Categories (SOP Section 5.2)

```sql
INSERT INTO categories (name, description, priority_default, sort_order) VALUES
('Emergency', 'Critical system failure requiring immediate attention', 'critical', 1),
('Equipment Failure', 'Non-critical equipment malfunction', 'high', 2),
('Maintenance', 'Scheduled or preventive maintenance', 'medium', 3),
('Installation', 'New equipment or system installation', 'medium', 4),
('Inspection', 'Routine inspection or audit', 'low', 5),
('Consultation', 'Technical advice or consultation', 'low', 6);
```

---

> **Rule:** Every **tenant-scoped** table has `company_id`; every query enforces `company_id`.
>
> **Exceptions (global tables):** CATEGORY, SYSTEM_SETTINGS, AUDIT_LOG — system-wide, no `company_id`.

| Role              | Ticket Access         | Query Filter                                                     |
| ----------------- | --------------------- | ---------------------------------------------------------------- |
| Customer          | Own company only      | `WHERE company_id = :user_company_id`                            |
| Technician (my)   | Own assigned          | `WHERE assigned_to = :user_id AND company_id = :user_company_id` |
| Technician (pool) | Unassigned in company | `WHERE status = 'new' AND company_id = :user_company_id`         |
| Service Manager   | All in company        | `WHERE company_id = :user_company_id`                            |
| System Admin      | All companies         | No filter (cross-company access)                                 |

---

## Design Decisions

| Decision                     | Rationale                                                                  |
| ---------------------------- | -------------------------------------------------------------------------- |
| BIGINT PKs                   | Scalability for high-volume systems                                        |
| ENUM for status/priority     | DB-level validation, clear state machine                                   |
| **Unified AUDIT_LOG**        | KISS: Single audit table = simpler queries, DRY: one code path             |
| **visibility column**        | Separates customer-facing history from admin security logs                 |
| **actor_id (not admin_id)**  | Generic - any user can perform audited actions                             |
| service_type on COMPANY      | Software/Hardware contract selection                                       |
| message_id on ATTACHMENT     | Inline attachments in conversation                                         |
| utf8mb4 charset              | Vietnamese language support                                                |
| **No Ticket DELETE (MVP)**   | Preserve evidence (signatures, photos) - only Cancel status change         |
| **CASCADE DELETE on ticket** | If ticket deleted (admin only), cascade attachments/messages intentionally |

> [!IMPORTANT]
> **No-Delete Policy (MVP):** The system MUST NOT expose a ticket DELETE endpoint in MVP. Tickets can only be **Canceled** (status change + audit note). This preserves:
>
> - Sign-off evidence (signature photos)
> - Service history for compliance
> - Audit trail integrity
>
> Soft-delete/archive functionality deferred to Phase 2+. If hard-delete is ever needed (admin tool), it must be logged with `visibility='admin'` and require explicit confirmation.

---

## Flask Model Structure

```
app/
├── models/
│   ├── __init__.py
│   ├── company.py         # Company
│   ├── user.py            # User
│   ├── category.py        # Category
│   ├── ticket.py          # Ticket
│   ├── attachment.py      # Attachment (with message_id FK)
│   ├── message.py         # Message
│   ├── audit_log.py       # AuditLog (unified - ticket history + admin events)
│   ├── notification.py    # Notification
│   └── system_settings.py # SystemSettings
```
