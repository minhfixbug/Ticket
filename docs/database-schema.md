# Database Schema

> **Version:** 2.0 | **Updated:** 2026-02-23 | **Engine:** MySQL 8.0 | **ORM:** SQLAlchemy 2.x

---

## Schema Overview

| # | Table | Description |
|---|---|---|
| 1 | `companies` | Customer organizations (multi-tenant isolation) |
| 2 | `users` | All system users with RBAC |
| 3 | `categories` | Problem categories with auto-priority mapping |
| 4 | `tickets` | Core service requests with SLA tracking |
| 5 | `messages` | Ticket conversation thread |
| 6 | `attachments` | File uploads on tickets/messages |
| 7 | `audit_logs` | Immutable activity trail |
| 8 | `notifications` | In-app user alerts |
| 9 | `system_settings` | Global runtime configuration (key-value) |
| 10 | `ticket_hold_intervals` | Hold period tracking for SLA calculation |
| 11 | `user_preferences` | Per-user settings persistence |

---

## Schema Details

### 1. COMPANIES

Top-level tenant unit for multi-tenancy isolation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| name | VARCHAR(255) | NOT NULL | Company display name |
| code | VARCHAR(50) | UNIQUE, NULL, INDEX | Auto-generated code for ticket IDs (e.g., GOOGLE) |
| address | TEXT | NULL | Physical address |
| contact_info | TEXT | NULL | Contact details (email/phone) |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Active/suspended flag |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |
| updated_at | TIMESTAMP | NOT NULL, ON UPDATE | Updated |

Indexes: `idx_code` (unique)

Notes:
- `code` is derived from company name first word uppercase (e.g., "Google Inc." → "GOOGLE")
- Used in ticket ID format: `TKT-{code}-{sequence}`
- `is_active=false` suspends all company operations

---

### 2. USERS

All system users with role-based access control.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| company_id | BIGINT | FK → companies, NULL | Parent company (NULL for system_admin) |
| email | VARCHAR(255) | UNIQUE, NOT NULL | Login email |
| password_hash | VARCHAR(255) | NOT NULL | Bcrypt hash (auto-salt, 12 rounds) |
| full_name | VARCHAR(255) | NOT NULL | Display name |
| phone | VARCHAR(50) | NULL | Primary contact phone |
| phones_json | TEXT | NULL | JSON array of all phone numbers |
| role | ENUM | NOT NULL, DEFAULT 'customer' | User role |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Soft delete / suspend flag |
| email_verified | BOOLEAN | NOT NULL, DEFAULT false | Email verification status |
| verification_token | VARCHAR(64) | UNIQUE, NULL, INDEX | Pending email verification token |
| avatar_url | VARCHAR(500) | NULL | Profile avatar storage path |
| address | VARCHAR(255) | NULL | User physical address |
| bio | TEXT | NULL | User biography |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |
| updated_at | TIMESTAMP | NOT NULL, ON UPDATE | Updated |

UserRole Enum:
- `customer` — Submit tickets, view own, send messages, sign-off
- `technician` — Claim tickets, update status, send messages
- `service_manager` — All ticket ops, assign techs, override priority, view all
- `system_admin` — Full access: CRUD companies/users/categories, system settings, audit logs

Indexes: `idx_company_id`, `idx_role`, `idx_email` (unique), `idx_verification_token` (unique)

---

### 3. CATEGORIES

Problem categories with auto-priority mapping.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| name | VARCHAR(100) | UNIQUE, NOT NULL | Category name |
| description | TEXT | NULL | Description |
| priority_default | ENUM | NOT NULL, DEFAULT 'medium' | Auto-set priority on ticket creation |
| sort_order | INT | NOT NULL, DEFAULT 0 | Display order in UI |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Soft delete flag |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |
| updated_at | TIMESTAMP | NOT NULL, ON UPDATE | Updated |

PriorityDefault Enum: `critical`, `high`, `medium`, `low`

Note: Priority auto-mapped from category. Only Manager/Admin can override.

---

### 4. TICKETS

Core service request entity with state machine and SLA tracking.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| ticket_id | VARCHAR(50) | UNIQUE, NULL, INDEX | Formatted ID (e.g., TKT-GOOGLE-001) |
| company_id | BIGINT | FK → companies, NOT NULL, INDEX | Tenant isolation |
| customer_id | BIGINT | FK → users, NOT NULL | Requester |
| category_id | BIGINT | FK → categories, NULL | Problem type (nullable) |
| assigned_to | BIGINT | FK → users, NULL | Assigned technician |
| subject | VARCHAR(255) | NOT NULL | Issue title |
| description | TEXT | NOT NULL | Detailed problem description |
| status | ENUM | NOT NULL, DEFAULT 'new', INDEX | Current ticket status |
| priority | ENUM | NOT NULL, DEFAULT 'medium' | Priority level |
| resolution_type | ENUM | NULL | How resolved (remote/onsite) |
| location_address | TEXT | NULL | Service location address |
| site_area | VARCHAR(100) | NULL | Site area / building |
| contact_phone | VARCHAR(50) | NULL | Contact phone number |
| on_hold_reason | ENUM | NULL | Reason for ON_HOLD status |
| work_summary | TEXT | NULL | Summary of work performed |
| response_due_at | DATETIME | NULL | SLA response deadline |
| resolution_due_at | DATETIME | NULL | SLA resolution deadline |
| sla_started_at | DATETIME | NULL | SLA timer start (set once at first assignment) |
| pending_signoff_at | DATETIME | NULL | When work entered pending_signoff |
| closed_at | DATETIME | NULL | When ticket was closed |
| customer_confirmed_at | DATETIME | NULL | When customer confirmed resolution |
| effective_resolution_seconds | INT | NULL | Effective work duration (excl. hold time) |
| hold_excluded_seconds | INT | NULL | Total ON_HOLD duration excluded from SLA |
| sla_result | VARCHAR(20) | NULL | SLA outcome: on_time, late, pending |
| deadline_source | VARCHAR(50) | NULL | Who set deadline: auto_assign, manager_set |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |
| updated_at | TIMESTAMP | NOT NULL, ON UPDATE | Updated |

TicketStatus Enum: `new`, `assigned`, `in_progress`, `on_hold`, `pending_signoff`, `closed`, `canceled`

TicketPriority Enum: `critical` (Red), `high` (Orange), `medium` (Yellow), `low` (Green)

ResolutionType Enum: `remote` (guidance), `onsite` (with signature)

OnHoldReason Enum: `WAITING_CUSTOMER_REPLY`, `WAITING_PARTS`, `SCHEDULING`, `OTHER`

Status Flow:
```
New → Assigned → In Progress ⇄ On Hold → Pending Sign-Off → Closed
                                                            ↗
Customer can cancel when New ─────────────────────→ Canceled
Manager/Admin can cancel at any time ─────────────→ Canceled
```

Ticket ID Format:
```
TKT-{COMPANY_CODE}-{SEQUENCE:03d}
Example: TKT-GOOGLE-001, TKT-ACME-042
```

SLA Deadlines (auto-calculated from priority):

| Priority | Response SLA | Resolution SLA |
|---|---|---|
| critical | 1 hour | 4 hours |
| high | 2 hours | 24 hours |
| medium | 4 hours | 48 hours |
| low | 8 hours | 72 hours |

Indexes: `idx_ticket_id` (unique), `idx_company_id`, `idx_status`, `idx_assigned_to`

---

### 5. MESSAGES

Conversation thread on tickets. Can have inline attachments.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| company_id | BIGINT | FK → companies, NOT NULL, INDEX | Tenant isolation |
| ticket_id | BIGINT | FK → tickets, NOT NULL, INDEX | Parent ticket |
| sender_id | BIGINT | FK → users, NOT NULL | Message author |
| content | TEXT | NOT NULL | Message body |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |

Cascade: DELETE ticket → DELETE messages → DELETE related attachments

---

### 6. ATTACHMENTS

Files uploaded to tickets or messages. Supports inline message attachments.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| company_id | BIGINT | FK → companies, NOT NULL, INDEX | Tenant isolation |
| ticket_id | BIGINT | FK → tickets, NOT NULL, INDEX | Parent ticket |
| message_id | BIGINT | FK → messages, NULL | If inline with message (NULL = ticket-level) |
| uploaded_by | BIGINT | FK → users, NOT NULL | Uploader |
| file_name | VARCHAR(255) | NOT NULL | Original filename |
| file_url | TEXT | NOT NULL | Storage path (`/static/uploads/{uuid}_{timestamp}.{ext}`) |
| file_type | VARCHAR(100) | NULL | MIME type |
| file_size | INT | NULL | Size in bytes |
| attachment_type | ENUM | NOT NULL, DEFAULT 'other' | Usage categorization |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |

AttachmentType Enum: `problem_photo`, `fixed_photo`, `signature`, `document`, `other`

Allowed extensions: png, jpg, jpeg, gif, pdf, doc, docx, xls, xlsx, txt, zip

Max file size: configurable via `system_settings.max_attachment_size_mb` (default 10 MB)

Filename pattern: `{uuid_hex}_{YYYYMMDDHHmmss}.{ext}` (prevents overwrites)

Cascade: DELETE ticket → DELETE attachments

---

### 7. AUDIT_LOGS

Immutable activity trail for all ticket lifecycle events and system actions.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| actor_id | BIGINT | FK → users, NULL | Who performed action (NULL = system) |
| visibility | ENUM | NOT NULL, DEFAULT 'public' | Who can see this entry |
| action | VARCHAR(100) | NOT NULL, INDEX | Action type (e.g., ticket.created) |
| target_type | VARCHAR(50) | NOT NULL | Entity type: ticket, user, company, category, settings |
| target_id | BIGINT | NOT NULL, INDEX | Target entity ID |
| old_values | TEXT | NULL | JSON of previous values |
| new_values | TEXT | NULL | JSON of new values |
| note | TEXT | NULL | Additional context |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | When action occurred |

AuditVisibility Enum:
- `public` — Visible in ticket timeline (customer can see)
- `admin` — Admin/Manager dashboard only

Action Types:
- `ticket.created`, `ticket.claimed`, `ticket.status_changed`, `ticket.assigned`
- `ticket.priority_changed`, `ticket.closed`, `ticket.canceled`
- `user.created`, `user.updated`, `user.activated`, `user.deactivated`
- `company.created`, `company.updated`, `company.activated`, `company.suspended`
- `category.created`, `category.updated`, `category.deleted`
- `settings.updated`

Indexes: `idx_action`, `idx_target_id`

---

### 8. NOTIFICATIONS

In-app alerts (bell icon) with real-time WebSocket delivery.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| company_id | BIGINT | FK → companies, NOT NULL, INDEX | Tenant isolation |
| user_id | BIGINT | FK → users, NOT NULL, INDEX | Recipient |
| ticket_id | BIGINT | FK → tickets, NULL | Related ticket (optional) |
| type | VARCHAR(50) | NOT NULL | Notification type |
| title | VARCHAR(255) | NOT NULL | Bold header text |
| message | TEXT | NOT NULL | Body text |
| is_read | BOOLEAN | NOT NULL, DEFAULT false | Read status |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Timestamp |

Notification Types: `ticket_created`, `ticket_assigned`, `status_changed`, `priority_changed`, `message_received`, `sla_warning`

Indexes: `idx_company_id`, `idx_user_id`

---

### 9. SYSTEM_SETTINGS

Global key-value configuration store for runtime settings.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INT | PK, AUTO_INCREMENT | Primary key |
| setting_key | VARCHAR(100) | UNIQUE, NOT NULL, INDEX | Setting identifier |
| setting_value | JSON | NOT NULL | JSON-encoded value |
| updated_by | BIGINT | FK → users (ON DELETE SET NULL), NULL | Last editor |
| updated_at | TIMESTAMP | NOT NULL, ON UPDATE | Last modified |

Default Settings:

| Key | Default | Description |
|---|---|---|
| sla_response_hours_critical | 1 | Response SLA for critical tickets |
| sla_response_hours_high | 2 | Response SLA for high tickets |
| sla_response_hours_medium | 4 | Response SLA for medium tickets |
| sla_response_hours_low | 8 | Response SLA for low tickets |
| sla_resolution_hours_critical | 4 | Resolution SLA for critical tickets |
| sla_resolution_hours_high | 24 | Resolution SLA for high tickets |
| sla_resolution_hours_medium | 48 | Resolution SLA for medium tickets |
| sla_resolution_hours_low | 72 | Resolution SLA for low tickets |
| auto_assign_enabled | false | Auto-assign tickets to technicians |
| notification_email_enabled | true | Enable email notifications |
| session_timeout_minutes | 30 | Session timeout (minutes) |
| session_timeout_hours | 1 | Session timeout (hours) |
| max_attachment_size_mb | 10 | Max file upload size |

---

### 10. TICKET_HOLD_INTERVALS

Tracks hold periods for accurate SLA calculation by excluding hold time.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| ticket_id | BIGINT | FK → tickets (ON DELETE CASCADE), NOT NULL, INDEX | Parent ticket |
| started_at | DATETIME | NOT NULL | When ticket was put on hold |
| ended_at | DATETIME | NULL | When ticket was resumed (NULL = still on hold) |
| reason | ENUM | NULL | Why ticket was put on hold |
| duration_seconds | INT | NULL | Calculated duration (set when ended) |
| created_at | DATETIME | NOT NULL, DEFAULT NOW | Record created |

OnHoldReason Enum: `WAITING_CUSTOMER_REPLY`, `WAITING_PARTS`, `SCHEDULING`, `OTHER`

SLA Calculation:
```
effective_resolution_seconds = (pending_signoff_at - sla_started_at) - Σ hold_intervals.duration_seconds
sla_result = "on_time" if effective_resolution_seconds <= (resolution_due_at - sla_started_at) else "late"
```

Cascade: DELETE ticket → DELETE hold intervals

---

### 11. USER_PREFERENCES

Per-user settings persistence (notification preferences, UI settings).

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT | Primary key |
| user_id | BIGINT | FK → users (ON DELETE CASCADE), NOT NULL, INDEX | Owner |
| preference_key | VARCHAR(100) | NOT NULL | Setting key |
| preference_value | TEXT | NOT NULL | JSON-serialized value |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW | Created |
| updated_at | TIMESTAMP | NOT NULL, ON UPDATE | Updated |

Unique Constraint: `uk_user_preference_key` on (`user_id`, `preference_key`)

Cascade: DELETE user → DELETE preferences

---

## Entity Relationship Diagram

```
companies ──┬── 1:N ── users
             ├── 1:N ── tickets
             ├── 1:N ── messages
             ├── 1:N ── attachments
             └── 1:N ── notifications

users ───────┬── 1:N ── tickets (as customer)
             ├── 1:N ── tickets (as technician)
             ├── 1:N ── messages (as sender)
             ├── 1:N ── attachments (as uploader)
             ├── 1:N ── audit_logs (as actor)
             ├── 1:N ── notifications (as recipient)
             ├── 1:N ── user_preferences
             └── 1:N ── system_settings (as updater)

categories ── 1:N ── tickets

tickets ─────┬── 1:N ── messages
             ├── 1:N ── attachments
             ├── 1:N ── notifications
             └── 1:N ── ticket_hold_intervals

messages ──── 1:N ── attachments (inline)
```

---

## Change Log (v1.0 → v2.0)

| Change | v1.0 (database.docx) | v2.0 (current) |
|---|---|---|
| Tenant table | `organization` | `companies` (+ `code`, `is_active`) |
| User columns | 10 columns | 16 columns (+ avatar, address, bio, email_verified, verification_token, phones_json) |
| Ticket columns | 18 columns | 28 columns (+ ticket_id, site_area, on_hold_reason, work_summary, SLA fields, closed_at, customer_confirmed_at, deadline_source) |
| Ticket category_id | NOT NULL | NULL (optional) |
| Attachment | No company_id | + company_id for tenant isolation |
| AttachmentType | 3 values | 5 values (+ signature, document) |
| Audit log | `ticket_history` (ticket-only) | `audit_logs` (all entities, + visibility, JSON old/new values) |
| Notification | No company_id | + company_id for tenant isolation |
| New tables | — | `system_settings`, `ticket_hold_intervals`, `user_preferences` |
| OnHoldReason | Not defined | 4-value enum |
