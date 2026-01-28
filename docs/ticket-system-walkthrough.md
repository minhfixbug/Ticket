# Ticket System - Full Walkthrough

> **Reference:** TEAMPL-SOP-033-Service Ticket System
> **Updated:** 2026-01-24 | **Version:** 1.3 (Security Note)

> [!CAUTION]
> **SQL examples in this walkthrough are simplified for illustration.** Production code MUST include:
>
> - **Tenant guard:** `WHERE ... AND t.company_id = :session_company_id`
> - **Ownership guard:** `WHERE ... AND t.assigned_to = :session_user_id` (for technician actions)
> - **State guard:** `WHERE ... AND t.status = :expected_status` (atomic state transitions)
>
> Failure to include these guards creates critical security vulnerabilities (cross-tenant access, unauthorized actions).

## 1. System Initialization

### 1.1 Categories (Pre-seeded)

When system deploys, `categories` table is pre-populated:

| id  | name              | priority_default | sort_order |
| --- | ----------------- | ---------------- | ---------- |
| 1   | Emergency         | critical         | 1          |
| 2   | Equipment Failure | high             | 2          |
| 3   | Maintenance       | medium           | 3          |
| 4   | Installation      | medium           | 4          |
| 5   | Inspection        | low              | 5          |
| 6   | Consultation      | low              | 6          |

**Key:** Priority is auto-derived from `categories.priority_default`. Customers CANNOT override.

---

## 2. Customer Registration (US-009)

### Flow

```
Customer fills form → Creates Company + User → Login
```

### Database Changes

**Step 1: Create Company**

```sql
INSERT INTO companies (name, address, contact_info, service_type)
VALUES ('ABC Manufacturing', '123 Industrial Rd', 'contact@abc.com', 'hardware');
-- Returns: id = 1
```

**Step 2: Create User (linked to company)**

```sql
INSERT INTO users (company_id, email, password_hash, full_name, phone, role)
VALUES (1, 'john@abc.com', '$2b$...hashed...', 'John Doe', '0901234567', 'customer');
-- Returns: id = 1
```

**Result:**

```
company: { id: 1, name: "ABC Manufacturing", service_type: "hardware" }
user: { id: 1, company_id: 1, role: "customer", email: "john@abc.com" }
```

---

## 3. Ticket Creation (US-011 → US-014)

### Flow

```
Step 1: Select Category → Step 2: Description + Photos → Step 3: Location → Step 4: Review & Submit
```

### 3.1 Customer Selects Category

UI shows categories sorted by `sort_order`. Customer picks "Equipment Failure" (id=2).

**Priority auto-set:** `high` (from `category.priority_default`)

### 3.2 Customer Adds Description & Photos

Customer uploads 2 photos of broken machine.

### 3.3 Customer Confirms Location

Pre-filled from `companies.address`. Customer can edit.

### 3.4 Submit - Database Transaction

```sql
-- 1. Create Ticket
INSERT INTO tickets (
    company_id, customer_id, category_id,
    subject, description, priority, status,
    location_address, site_area, contact_phone,
    response_due_at, resolution_due_at
) VALUES (
    1, 1, 2,
    'CNC Machine Error', 'Machine shows E-501 error code...',
    'high', 'new',
    '123 Industrial Rd, Building A', 'Building A', '0901234567',
    NOW() + INTERVAL 2 HOUR,   -- Example/default for HIGH priority (configurable via system_settings)
    NOW() + INTERVAL 24 HOUR   -- Example/default for HIGH priority (configurable via system_settings)
);
-- Returns: ticket_id = 1001

-- 2. Save Attachments (ticket-level, no message_id)
INSERT INTO attachments (company_id, ticket_id, message_id, uploaded_by, file_name, file_url, file_type, file_size, attachment_type)
VALUES
    (1, 1001, NULL, 1, 'error_screen.jpg', '/storage/1001/error_screen.jpg', 'image/jpeg', 245000, 'problem_photo'),
    (1, 1001, NULL, 1, 'machine_front.jpg', '/storage/1001/machine_front.jpg', 'image/jpeg', 312000, 'problem_photo');

-- 3. Create Audit Log (visibility = 'public' for customer-visible actions)
INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, new_values)
VALUES (1, 'public', 'ticket.created', 'ticket', 1001, '{"status": "new"}');

-- 4. Create In-App Notifications for ALL Technicians in same company
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
SELECT u.company_id, u.id, 1001, 'ticket_created', 'New Ticket', CONCAT('#', 1001, ' - CNC Machine Error')
FROM users u
WHERE u.role = 'technician' AND u.company_id = 1;

-- Email deferred to Phase 2
```

**Ticket State:**

```
status: NEW | priority: HIGH | assigned_to: NULL
```

---

## 4. Technician Claims Ticket (US-019, US-020)

### 4.1 Unassigned Pool View

Technician sees tickets in their company where `status = 'new'`.

> [!CAUTION]
> **Pre-claim Visibility (SOP Table 14):** Only show preview fields: `ticket_id, subject, category, priority, site_area, created_at, attachments_count`. DO NOT expose `location_address`, full `description`, customer PII, photos, or messages before claiming.

```sql
SELECT
    t.id,
    t.subject,
    c.name as category_name,
    t.priority,
    t.site_area,
    t.created_at,
    (SELECT COUNT(*) FROM attachments a WHERE a.ticket_id = t.id) as attachments_count
FROM tickets t
JOIN categories c ON t.category_id = c.id
WHERE t.status = 'new'
  AND t.company_id = :current_user_company_id  -- Tenant isolation
ORDER BY
    FIELD(t.priority, 'critical', 'high', 'medium', 'low'),
    t.created_at ASC;
```

### 4.2 Claim Action (First-Claim-Wins)

Technician (id=10) clicks "Claim" on ticket #1001.

**Atomic Operation (prevents race condition):**

```sql
UPDATE tickets
SET assigned_to = 10,
    status = 'assigned'
WHERE id = 1001
  AND status = 'new'
  AND assigned_to IS NULL
  AND company_id = :current_user_company_id;  -- Tenant check

-- Check affected rows: if 0, ticket already claimed or wrong company
```

**If successful:**

```sql
-- Audit log (visibility = 'public' - customer can see)
INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values)
VALUES (10, 'public', 'ticket.claimed', 'ticket', 1001, '{"status": "new"}', '{"status": "assigned"}');

-- Create In-App Notification for Customer
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 1, 1001, 'ticket_assigned', 'Technician Assigned', 'Technician Mike has claimed your ticket.');

-- Email Customer (Phase 2)
```

**Ticket State:**

```
status: ASSIGNED | assigned_to: 10 (Mike)
-- claimed_at derived from: SELECT created_at FROM audit_logs WHERE target_type='ticket' AND target_id=1001 AND action='ticket.claimed'
```

---

## 5. Technician Works on Ticket (US-021, US-024)

### 5.1 Start Work

Technician explicitly clicks "Start Work":

```sql
UPDATE tickets SET status = 'in_progress' WHERE id = 1001;

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values)
VALUES (10, 'public', 'ticket.status_changed', 'ticket', 1001, '{"status": "assigned"}', '{"status": "in_progress"}');

-- Create In-App Notification for Customer
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 1, 1001, 'status_changed', 'Work Started', 'Technician is now working on your ticket.');

-- Email customer (Phase 2)
```

### 5.2 Send Message with Attachment to Customer

Technician sends troubleshooting question with an image:

```sql
-- Create message
INSERT INTO messages (company_id, ticket_id, sender_id, content)
VALUES (1, 1001, 10, 'Can you confirm when the error first appeared? See attached guide.');
-- Returns: message_id = 501

-- Attach image to message (inline attachment)
INSERT INTO attachments (company_id, ticket_id, message_id, uploaded_by, file_name, file_url, file_type, file_size, attachment_type)
VALUES (1, 1001, 501, 10, 'troubleshoot_guide.jpg', '/storage/1001/guide.jpg', 'image/jpeg', 150000, 'other');

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, note)
VALUES (10, 'public', 'ticket.message_added', 'ticket', 1001, 'Technician message sent');

-- Create In-App Notification for Customer
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 1, 1001, 'message_received', 'New Message', 'Technician Mike sent you a message.');

-- Email customer (Phase 2)
```

**Important:** Message does NOT auto-change status. Status changes are EXPLICIT.

### 5.3 Customer Replies with Photo

```sql
-- Create message
INSERT INTO messages (company_id, ticket_id, sender_id, content)
VALUES (1, 1001, 1, 'The error started after power outage yesterday. See attached photo.');
-- Returns: message_id = 502

-- Attach photo to message (inline attachment)
INSERT INTO attachments (company_id, ticket_id, message_id, uploaded_by, file_name, file_url, file_type, file_size, attachment_type)
VALUES (1, 1001, 502, 1, 'error_detail.jpg', '/storage/1001/detail.jpg', 'image/jpeg', 280000, 'other');

-- Create In-App Notification for Technician
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 10, 1001, 'message_received', 'New Message', 'Customer John replied to your message.');

-- Email technician (Phase 2)
```

---

## 6. Put On Hold (US-022)

Technician needs to order parts:

```sql
UPDATE tickets
SET status = 'on_hold',
    on_hold_reason = 'WAITING_PARTS'
WHERE id = 1001;

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values, note)
VALUES (10, 'public', 'ticket.status_changed', 'ticket', 1001,
    '{"status": "in_progress"}', '{"status": "on_hold", "on_hold_reason": "WAITING_PARTS"}', 'Waiting for replacement parts');

-- Create In-App Notification for Customer
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 1, 1001, 'status_changed', 'Ticket On Hold', 'Reason: Waiting for replacement parts');

-- Email customer (Phase 2)
```

**Ticket State:**

```
status: ON_HOLD | on_hold_reason: WAITING_PARTS
```

**Valid on_hold_reason values:** `WAITING_CUSTOMER_REPLY`, `WAITING_PARTS`, `SCHEDULING`, `OTHER`

---

## 7. Remote Guidance Flow (US-025)

Alternative path when issue can be solved remotely.

### 7.1 Technician Provides Guidance

```sql
INSERT INTO messages (company_id, ticket_id, sender_id, content)
VALUES (1, 1001, 10, 'Try resetting the controller: 1) Power off 2) Hold RESET 5 sec 3) Power on');

UPDATE tickets SET status = 'on_hold', on_hold_reason = 'WAITING_CUSTOMER_REPLY' WHERE id = 1001;
```

### 7.2 Customer Confirms Fixed

```sql
INSERT INTO messages (company_id, ticket_id, sender_id, content)
VALUES (1, 1001, 1, 'It worked! Machine is running now. Thank you!');
```

### 7.3 Technician Closes as Remote

```sql
UPDATE tickets
SET status = 'closed',
    resolution_type = 'remote',
    on_hold_reason = NULL,
    work_summary = 'Guided customer through controller reset procedure.'
WHERE id = 1001;

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values)
VALUES (10, 'public', 'ticket.closed', 'ticket', 1001, '{"status": "on_hold"}', '{"status": "closed", "resolution_type": "remote"}');

-- No signature needed for remote resolution
-- closed_at derived from: SELECT created_at FROM audit_logs WHERE target_type='ticket' AND target_id=1001 AND action='ticket.closed'
```

---

## 8. On-Site Service & Closure (US-027, US-028)

### 8.1 Technician Arrives, Completes Work

```sql
-- Upload "fixed" photos (ticket-level, no message_id)
INSERT INTO attachments (company_id, ticket_id, message_id, uploaded_by, file_name, file_url, attachment_type)
VALUES (1, 1001, NULL, 10, 'machine_fixed.jpg', '/storage/1001/fixed.jpg', 'fixed_photo');

-- Update work summary
UPDATE tickets SET work_summary = 'Replaced faulty power board (Part #PB-4521). Tested all functions OK.' WHERE id = 1001;
```

### 8.2 Option A: Customer Present - Physical Signature

Customer signs physical service form. Technician takes photo of signature and closes ticket:

```sql
-- Upload signature photo
INSERT INTO attachments (company_id, ticket_id, message_id, uploaded_by, file_name, file_url, attachment_type)
VALUES (1, 1001, NULL, 10, 'signature.jpg', '/storage/1001/signature.jpg', 'signature');

-- Close ticket
UPDATE tickets
SET status = 'closed',
    resolution_type = 'onsite',
    on_hold_reason = NULL
WHERE id = 1001;

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values)
VALUES (10, 'public', 'ticket.closed', 'ticket', 1001, '{"status": "in_progress"}', '{"status": "closed", "resolution_type": "onsite"}');
```

### 8.3 Option B: Customer Not Present - Remote Confirmation

Technician sets pending sign-off:

```sql
UPDATE tickets SET status = 'pending_signoff' WHERE id = 1001;

-- Create In-App Notification for Customer
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 1, 1001, 'pending_signoff', 'Service Complete', 'Work on ticket #1001 is complete. Please confirm.');

-- Email customer (Phase 2)
```

**Customer confirms via portal:**

```sql
UPDATE tickets
SET status = 'closed',
    resolution_type = 'onsite',
    on_hold_reason = NULL
WHERE id = 1001;

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values, note)
VALUES (1, 'public', 'ticket.closed', 'ticket', 1001, '{"status": "pending_signoff"}', '{"status": "closed"}', 'Remote confirmed by customer');
```

---

## 9. Service Report Generation (US-029)

Triggered automatically when `status → closed`:

```sql
-- Background job generates PDF
-- PDF contains: ticket info, timeline (from audit_logs), messages, photos, signature/confirmation
-- PDF stored on local server and linked via authenticated download endpoint

-- Create In-App Notification for Customer
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 1, 1001, 'ticket_closed', 'Ticket Closed', 'Service report is now available for download.');

-- Email customer (Phase 2)
```

> [!NOTE]
> Service reports are generated as PDFs and stored externally. Access via authenticated API endpoint `/api/tickets/{id}/report`.

---

## 10. Customer Cancellation (US-017)

**Constraint:** Customer can cancel ONLY when `status = 'new'` (or by policy with reason)

```sql
-- Validate status first
SELECT status FROM tickets WHERE id = 1001 AND customer_id = 1;
-- Must return 'new'

UPDATE tickets
SET status = 'canceled'
WHERE id = 1001 AND status = 'new';

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values, note)
VALUES (1, 'public', 'ticket.canceled', 'ticket', 1001, '{"status": "new"}', '{"status": "canceled"}', 'Issue resolved on my own');

-- Create In-App Notifications for ALL Technicians in same company
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
SELECT u.company_id, u.id, 1001, 'ticket_canceled', 'Ticket Canceled', 'Customer canceled ticket #1001'
FROM users u
WHERE u.role = 'technician' AND u.company_id = 1;

-- Email technicians (Phase 2)
```

---

## 11. Manager Dashboard (US-032)

### Metrics Query

```sql
SELECT
    COUNT(CASE WHEN status = 'new' THEN 1 END) as unassigned,
    COUNT(CASE WHEN status IN ('assigned', 'in_progress') THEN 1 END) as in_progress,
    COUNT(CASE WHEN status = 'on_hold' THEN 1 END) as on_hold,
    COUNT(CASE WHEN status = 'pending_signoff' THEN 1 END) as pending_signoff,
    COUNT(CASE WHEN status = 'closed' AND DATE(updated_at) = CURDATE() THEN 1 END) as closed_today
FROM tickets
WHERE company_id = :current_user_company_id;
```

### Technician Workload

```sql
SELECT
    u.full_name,
    COUNT(CASE WHEN t.status = 'assigned' THEN 1 END) as assigned,
    COUNT(CASE WHEN t.status = 'in_progress' THEN 1 END) as in_progress,
    (SELECT COUNT(*) FROM audit_logs al
     WHERE al.actor_id = u.id AND al.action = 'ticket.closed'
     AND DATE(al.created_at) = CURDATE()) as closed_today
FROM users u
LEFT JOIN tickets t ON t.assigned_to = u.id
WHERE u.role = 'technician' AND u.company_id = :current_user_company_id
GROUP BY u.id;
```

---

## 12. Manager Priority Override (US-034)

Only `service_manager` or `system_admin` can override:

```sql
-- Verify role
SELECT role FROM users WHERE id = 20;  -- Must be 'service_manager'

-- Override priority
UPDATE tickets SET priority = 'critical' WHERE id = 1001 AND company_id = :current_user_company_id;

INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values, note)
VALUES (20, 'public', 'ticket.priority_changed', 'ticket', 1001, '{"priority": "high"}', '{"priority": "critical"}', 'Escalated per customer request');

-- Create In-App Notification for Assigned Technician
INSERT INTO notifications (company_id, user_id, ticket_id, type, title, message)
VALUES (1, 10, 1001, 'priority_changed', 'Priority Escalated', 'Ticket #1001 escalated to CRITICAL');

-- Email assigned technician (Phase 2)
```

---

## 13. Complete Ticket Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           TICKET LIFECYCLE                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  CUSTOMER                    TECHNICIAN                    MANAGER              │
│  ────────                    ──────────                    ───────              │
│                                                                                 │
│  ┌─────────┐                                                                    │
│  │ CREATE  │ ──────────────────────────────────────────────────────────────┐    │
│  └────┬────┘                                                               │    │
│       │                                                                    │    │
│       ▼                                                                    │    │
│  ┌─────────┐           ┌─────────┐                                         │    │
│  │   NEW   │──────────▶│  CLAIM  │                                         │    │
│   └────┬────┘           └────┬────┘                                         │    │
│        │                     │                                              │    │
│        │ cancel              ▼                                              │    │
│        │              ┌──────────┐         ┌────────────┐                   │    │
│        ▼              │ ASSIGNED │────────▶│ START WORK │                   │    │
│   ┌──────────┐        └────┬─────┘         └─────┬──────┘                   │    │
│   │ CANCELED │             │                     │                          │    │
│   └──────────┘             │                     ▼                          │    │
│                            │              ┌─────────────┐      ┌─────────┐  │    │
│                           │              │ IN PROGRESS │◀────▶│ ON HOLD │  │    │
│                            │              └──────┬──────┘      └─────────┘  │    │
│                            │                     │                          │    │
│                            │                     ▼                          │    │
│                            │         ┌───────────────────┐                  │    │
│                            │         │ PENDING SIGN-OFF  │                  │    │
│                            │         └─────────┬─────────┘                  │    │
│                            │                   │                            │    │
│   ┌─────────────────┐      │                   │    ┌───────────────────┐   │    │
│   │ REMOTE CONFIRM  │◀─────┼───────────────────┼───▶│ PHYSICAL SIGNATURE│   │    │
│   └────────┬────────┘      │                   │    └─────────┬─────────┘   │    │
│            │               │                   │             │              │    │
│            └───────────────┴───────────────────┴─────────────┘              │    │
│                                       │                                     │    │
│                                       ▼                                     │    │
│                               ┌──────────────┐                              │    │
│                               │    CLOSED    │                              │    │
│                               └──────┬───────┘                              │    │
│                                      │                                      │    │
│                                      ▼                                      │    │
│                            ┌──────────────────┐                             │    │
│                            │ SERVICE REPORT   │                             │    │
│                            │ (Auto-generated) │                             │    │
│                            └──────────────────┘                             │    │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 14. Tenant Isolation Summary

| Table         | Customer Access  | Technician Access                      | Manager Access |
| ------------- | ---------------- | -------------------------------------- | -------------- |
| `tickets`     | Own company only | Unassigned (own company) + Own claimed | All in company |
| `messages`    | Own tickets      | Assigned tickets                       | All in company |
| `attachments` | Own tickets      | Assigned tickets                       | All in company |

**Isolation Query Pattern:**

```sql
-- Customer viewing tickets
WHERE company_id = :current_user_company_id

-- Technician viewing my tickets
WHERE assigned_to = :current_user_id AND company_id = :current_user_company_id

-- Technician viewing unassigned pool (preview fields ONLY)
WHERE status = 'new' AND company_id = :current_user_company_id
```

> [!IMPORTANT]
> Every query MUST include `company_id` filter. System Admin is the only role that bypasses this.

---

## 15. Deriving Timestamps from Audit Logs

Since timestamps are stored in `audit_logs`, use these queries:

> [!WARNING]
> **TENANT LEAKAGE PREVENTION:** AUDIT_LOG is global (no company_id). Always verify ticket ownership via JOIN before querying audit data.

```sql
-- SAFE: Get claimed_at for a ticket (with ownership check)
SELECT al.created_at as claimed_at
FROM tickets t
JOIN audit_logs al ON al.target_type = 'ticket' AND al.target_id = t.id
WHERE t.id = :ticket_id
  AND t.company_id = :user_company_id  -- CRITICAL: tenant check
  AND al.action = 'ticket.claimed'
LIMIT 1;

-- SAFE: Get closed_at for a ticket
SELECT al.created_at as closed_at
FROM tickets t
JOIN audit_logs al ON al.target_type = 'ticket' AND al.target_id = t.id
WHERE t.id = :ticket_id
  AND t.company_id = :user_company_id
  AND al.action = 'ticket.closed'
LIMIT 1;

-- SAFE: Get full timeline for a ticket (customer-visible events only)
SELECT al.action, al.old_values, al.new_values, al.note, al.created_at
FROM tickets t
JOIN audit_logs al ON al.target_type = 'ticket' AND al.target_id = t.id
WHERE t.id = :ticket_id
  AND t.company_id = :user_company_id  -- Tenant isolation
  AND al.visibility = 'public'
ORDER BY al.created_at ASC;
```

---

## 16. Attachment Scopes

```sql
-- Ticket-level attachments (initial problem photos, fixed photos, signature)
SELECT * FROM attachments WHERE ticket_id = ? AND message_id IS NULL;

-- Message inline attachments
SELECT * FROM attachments WHERE message_id = ?;

-- All attachments for a ticket (both scopes)
SELECT a.*, m.content as message_content
FROM attachments a
LEFT JOIN messages m ON a.message_id = m.id
WHERE a.ticket_id = ?
ORDER BY a.created_at ASC;
```

**AttachmentType values:** `problem_photo`, `fixed_photo`, `signature`, `other`

---

## 17. System Administration

### 17.1 System Admin Dashboard

**Metrics Query (cross-company):**

```sql
SELECT
    (SELECT COUNT(*) FROM companies) as companies_count,
    (SELECT COUNT(*) FROM users) as users_count,
    (SELECT COUNT(*) FROM tickets WHERE status NOT IN ('closed', 'canceled')) as active_tickets,
    (SELECT COUNT(*) FROM tickets WHERE DATE(created_at) = CURDATE()) as tickets_today,
    (SELECT COUNT(*) FROM tickets WHERE priority = 'critical' AND status NOT IN ('closed', 'canceled')) as critical_tickets,
    (SELECT COUNT(*) FROM tickets WHERE status = 'closed') as closed_tickets;
```

**Tickets by Priority:**

```sql
SELECT priority, COUNT(*) as count
FROM tickets
WHERE status NOT IN ('closed', 'canceled')
GROUP BY priority
ORDER BY FIELD(priority, 'critical', 'high', 'medium', 'low');
```

**Tickets by Status:**

```sql
SELECT status, COUNT(*) as count
FROM tickets
GROUP BY status
ORDER BY FIELD(status, 'new', 'assigned', 'in_progress', 'on_hold', 'pending_signoff', 'closed', 'canceled');
```

---

### 17.2 Company Management

**Create Company:**

```sql
INSERT INTO companies (name, address, contact_info, service_type)
VALUES ('Acme Corporation', '123 Industrial Rd', 'contact@acme.com', 'software');
-- Returns: company_id
```

**Suspend Company:**

```sql
UPDATE companies SET is_active = FALSE WHERE id = ?;
```

**Audit Log Entry (visibility = 'admin' for security events):**

```sql
INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, new_values, ip_address)
VALUES (?, 'admin', 'company.suspended', 'company', ?, '{"reason": "Payment overdue"}', ?);
```

---

### 17.3 User Management (Cross-Company)

**Create User (any company):**

```sql
INSERT INTO users (company_id, email, password_hash, full_name, phone, role)
VALUES (?, ?, ?, ?, ?, ?);
```

**Update User:**

```sql
UPDATE users
SET full_name = ?, role = ?, is_active = ?
WHERE id = ?;
```

**Audit Log Entry:**

```sql
INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values, ip_address)
VALUES (?, 'admin', 'user.updated', 'user', ?,
    '{"role": "customer"}',
    '{"role": "technician"}', ?);
```

---

### 17.4 Category Management

**Create Category:**

```sql
INSERT INTO categories (name, description, priority_default, sort_order)
VALUES ('Emergency Repair', 'Critical system failure', 'critical', 1);
```

**Update Category Priority:**

```sql
UPDATE categories SET priority_default = 'critical' WHERE id = ?;
```

**Audit Log Entry:**

```sql
INSERT INTO audit_logs (actor_id, visibility, action, target_type, target_id, old_values, new_values)
VALUES (?, 'admin', 'category.updated', 'category', ?,
    '{"priority_default": "high"}',
    '{"priority_default": "critical"}');
```

---

### 17.5 System Settings

**Update Polling Interval:**

```sql
INSERT INTO system_settings (setting_key, setting_value, updated_by)
VALUES ('polling_interval', '30', ?)
ON DUPLICATE KEY UPDATE
    setting_value = '30',
    updated_by = ?,
    updated_at = NOW();
```

**Update SLA Warning Threshold:**

```sql
INSERT INTO system_settings (setting_key, setting_value, updated_by)
VALUES ('sla_warning_hours', '2', ?)
ON DUPLICATE KEY UPDATE
    setting_value = '2',
    updated_by = ?,
    updated_at = NOW();
```

---

### 17.6 Audit Log Queries

> [!IMPORTANT]
> **System Admin Only:** The query below is for `system_admin` role, which has cross-company access.
> For tenant-scoped audit queries (e.g., ticket timeline), always JOIN from the tenant-scoped table first. See [Section 15](#15-deriving-timestamps-from-audit-logs) for safe patterns.

**Get Audit Log (with filters) – system_admin only:**

```sql
SELECT
    al.*,
    u.full_name as actor_name,
    c.name as company_name
FROM audit_logs al
LEFT JOIN users u ON al.actor_id = u.id
LEFT JOIN companies c ON u.company_id = c.id
WHERE 1=1
    AND (? IS NULL OR al.action = ?)
    AND (? IS NULL OR al.target_type = ?)
    AND (? IS NULL OR DATE(al.created_at) >= ?)
    AND (? IS NULL OR DATE(al.created_at) <= ?)
ORDER BY al.created_at DESC
LIMIT 50 OFFSET ?;
```

**Audit Log Action Format:** `resource.action` (e.g., `ticket.created`, `user.updated`, `company.suspended`, `category.updated`, `settings.updated`)

---

## 18. Key Takeaways

1. **Priority is auto-set** from category, only Manager can override
2. **Status changes are EXPLICIT** - messages don't auto-change status
3. **Cancel only when NEW** - or by policy with reason
4. **Closure requires sign-off** - signature photo (on-site) OR remote confirmation
5. **Single source of truth** - `audit_logs` stores all timestamps with `visibility` field
6. **work_summary on ticket** - final summary of work performed stored on ticket
7. **Message attachments** - use `message_id` FK for inline attachments
8. **Phase 1 uses in-app notifications** - `notifications` table with polling
9. **Phase 2 adds email notifications** - SendGrid/AWS SES integration
10. **on_hold_reason is structured** - ENUM with specific values
11. **First-claim-wins** - atomic DB operation prevents race conditions
12. **System Admin is super-tenant** - bypasses company filtering
13. **All actions are audited** - unified `audit_logs` with `visibility` (public/admin)
14. **Pre-claim visibility** - technicians see only preview fields before claiming
15. **Tenant isolation** - every query MUST include `company_id` filter
16. **No ticket DELETE in MVP** - only Cancel status change preserves evidence
17. **Audit query safety** - always JOIN from tenant-scoped ticket to audit_logs
18. **Port for MySQL: 3636** - internal port, not exposed to public
