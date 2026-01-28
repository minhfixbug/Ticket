# Ticket System - Test Cases

> **Version:** 1.3 | **Updated:** 2026-01-23
> **Coverage:** Unit, Integration, E2E, Edge Cases
> **Reference:** TEAMPL-SOP-033-Service Ticket System

---

## Table of Contents

1. [Authentication](#1-authentication)
2. [Customer Registration](#2-customer-registration)
3. [Role-Based Access Control](#3-role-based-access-control)
4. [Ticket Creation](#4-ticket-creation)
5. [Ticket Claim & Assignment](#5-ticket-claim--assignment)
6. [Ticket Status Transitions](#6-ticket-status-transitions)
7. [Messaging](#7-messaging)
8. [Attachments](#8-attachments)
9. [On Hold Flow](#9-on-hold-flow)
10. [Remote Guidance Flow](#10-remote-guidance-flow)
11. [On-Site Service & Closure](#11-on-site-service--closure)
12. [Customer Cancellation](#12-customer-cancellation)
13. [Manager Functions](#13-manager-functions)
14. [Notifications](#14-notifications)
15. [Service Reports](#15-service-reports)
16. [Tenant Isolation](#16-tenant-isolation)
17. [API Security](#17-api-security)
18. [Performance](#18-performance)
19. [Database Integrity](#19-database-integrity)

---

## 1. Authentication

### 1.1 Login/Logout

| ID       | Test Case               | Precondition                         | Steps                | Expected Result                                                         |
| -------- | ----------------------- | ------------------------------------ | -------------------- | ----------------------------------------------------------------------- |
| AUTH-001 | Customer login success  | User exists (correct company), creds | POST /auth/login     | 200 OK, sets session cookie (Set-Cookie) + returns user info (no token) |
| AUTH-002 | Login wrong password    | User exists                          | Login wrong password | 401 Unauthorized                                                        |
| AUTH-003 | Login non-existent user | email not in DB                      | Login attempt        | 401 Unauthorized                                                        |
| AUTH-004 | Session expired         | Session expired/cleared              | Access protected API | 401 Unauthorized                                                        |
| AUTH-005 | Invalid session         | Tampered/invalid session cookie      | Any protected API    | 401 Unauthorized                                                        |
| AUTH-006 | Logout                  | User logged in                       | POST /auth/logout    | Session invalidated + cookie cleared (Set-Cookie expiry), 200 OK        |

### 1.2 Password Security

| ID       | Test Case                | Expected Result                              |
| -------- | ------------------------ | -------------------------------------------- |
| AUTH-007 | Password hashed (bcrypt) | password_hash != plaintext                   |
| AUTH-008 | Password minimum length  | Reject weak passwords                        |
| AUTH-009 | Concurrent sessions      | Allow multiple devices - both sessions valid |

---

## 2. Customer Registration

### 2.1 Registration Flow

| ID      | Test Case                        | Precondition    | Steps                                | Expected Result                             |
| ------- | -------------------------------- | --------------- | ------------------------------------ | ------------------------------------------- |
| REG-001 | Register new customer            | email not in DB | POST /auth/register (company + user) | 201 Created, company + user created         |
| REG-002 | Register duplicate email         | email exists    | POST /auth/register                  | 409 Conflict                                |
| REG-003 | Register invalid email format    | -               | invalid email                        | 400 Validation error (or 422 Unprocessable) |
| REG-004 | Register missing company_name    | -               | company_name missing                 | 400 Bad Request                             |
| REG-005 | Register missing required fields | -               | missing email/password/full_name     | 400 Bad Request                             |
| REG-006 | Company created on registration  | New customer    | Register                             | companies row created                       |
| REG-007 | User linked to company           | New customer    | Register                             | user.company_id = new company.id            |
| REG-008 | Default role is customer         | New customer    | Register                             | user.role = 'customer'                      |

---

## 3. Role-Based Access Control

### 3.1 Permission Matrix

| ID       | Test Case                                                         | Role       | Action                         | Expected                       |
| -------- | ----------------------------------------------------------------- | ---------- | ------------------------------ | ------------------------------ |
| RBAC-001 | Customer create ticket                                            | Customer   | POST /api/tickets              | 201 Created                    |
| RBAC-002 | Customer view own tickets                                         | Customer   | GET /api/tickets               | Only own org tickets           |
| RBAC-003 | Customer view other org                                           | Customer   | GET /api/tickets (other org)   | 403 Forbidden                  |
| RBAC-004 | Customer claim ticket                                             | Customer   | PUT /api/tickets/{id}/claim    | 403 Forbidden                  |
| RBAC-005 | Technician can list Unassigned Pool tickets (preview fields only) | tech       | GET /api/tickets/unassigned    | 200 + preview list             |
| RBAC-007 | Technician update status                                          | Technician | PUT /api/tickets/{id}/start    | 200 OK                         |
| RBAC-008 | Technician close ticket                                           | Technician | PUT /api/tickets/{id}/close    | 200 OK                         |
| RBAC-009 | Manager view all tickets                                          | Manager    | GET /api/tickets               | All tickets visible within org |
| RBAC-010 | Manager override priority                                         | Manager    | PUT /api/tickets/{id}/priority | 200 OK                         |
| RBAC-011 | Customer override priority                                        | Customer   | PUT /api/tickets/{id}/priority | 403 Forbidden                  |
| RBAC-012 | Technician override priority                                      | Technician | PUT /api/tickets/{id}/priority | 403 Forbidden                  |

---

## 4. Ticket Creation

### 4.1 Create Ticket Flow

| ID      | Test Case                     | Input                               | Expected                       |
| ------- | ----------------------------- | ----------------------------------- | ------------------------------ |
| TKT-001 | Create ticket success         | Valid category, description, photos | 201 Created, status='new'      |
| TKT-002 | Priority auto-set by category | category_id=2 (Equipment Failure)   | priority='high'                |
| TKT-003 | Priority auto-set Emergency   | category_id=1 (Emergency)           | priority='critical'            |
| TKT-004 | Priority auto-set Maintenance | category_id=3 (Maintenance)         | priority='medium'              |
| TKT-005 | Priority auto-set Inspection  | category_id=5 (Inspection)          | priority='low'                 |
| TKT-006 | Missing category              | No category_id                      | 400 Bad Request                |
| TKT-007 | Missing description           | No description                      | 400 Bad Request                |
| TKT-008 | Description min length        | description < 10 chars              | 400 Bad Request                |
| TKT-009 | Location pre-filled           | -                                   | Default from company.address   |
| TKT-010 | Contact phone editable        | Custom phone                        | Stored in ticket.contact_phone |

### 4.2 Due Date Calculation

| ID      | Test Case                 | Priority | Expected       |
| ------- | ------------------------- | -------- | -------------- |
| TKT-011 | Response due - critical   | critical | NOW + 1 hour   |
| TKT-012 | Response due - high       | high     | NOW + 2 hours  |
| TKT-013 | Response due - medium     | medium   | NOW + 4 hours  |
| TKT-014 | Response due - low        | low      | NOW + 8 hours  |
| TKT-015 | Resolution due - critical | critical | NOW + 4 hours  |
| TKT-016 | Resolution due - high     | high     | NOW + 24 hours |
| TKT-017 | Resolution due - medium   | medium   | NOW + 48 hours |
| TKT-018 | Resolution due - low      | low      | NOW + 72 hours |

> **⚠️ NOTE:** Due Date values (TKT-011 to TKT-018) are **assumptions** - SOP Section 5.2 mentions "Target Response SLA" but does NOT define specific hours. **Confirm with stakeholder before implementation.**
> **MVP gating:** Treat TKT-011..TKT-018 as **Non-blocking / Future** unless stakeholder explicitly approves exact hour mapping.

### 4.3 Ticket Creation Side Effects

| ID      | Test Case                   | Expected                                                                        |
| ------- | --------------------------- | ------------------------------------------------------------------------------- |
| TKT-019 | Audit log created           | audit_log entry with action='ticket.created'                                    |
| TKT-020 | Notification to technicians | Verify all technicians in SAME company_id receive 'ticket_created' notification |
| TKT-021 | Ticket in unassigned pool   | Visible in GET /api/tickets/unassigned                                          |

---

## 5. Ticket Claim & Assignment

### 5.1 Claim Flow (First-Claim-Wins)

| ID        | Test Case               | Precondition                   | Action                      | Expected                               |
| --------- | ----------------------- | ------------------------------ | --------------------------- | -------------------------------------- |
| CLAIM-001 | Claim new ticket        | status='new', assigned_to=NULL | PUT /api/tickets/{id}/claim | status='assigned', assigned_to=tech_id |
| CLAIM-002 | Claim already assigned  | status='assigned'              | PUT /api/tickets/{id}/claim | 409 Conflict                           |
| CLAIM-003 | Claim non-new status    | status='in_progress'           | PUT /api/tickets/{id}/claim | 400 Bad Request                        |
| CLAIM-004 | Claim creates audit log | Successful claim               | Check audit_log             | action='ticket.claimed' logged         |
| CLAIM-005 | Claim notifies customer | Successful claim               | Check notification          | Customer receives 'ticket_assigned'    |

### 5.2 Atomic Claim Verification

| ID        | Test Case                | SQL                                               | Expected                   |
| --------- | ------------------------ | ------------------------------------------------- | -------------------------- |
| CLAIM-007 | Atomic WHERE condition   | UPDATE WHERE status='new' AND assigned_to IS NULL | affected_rows=1 on success |
| CLAIM-008 | Race condition returns 0 | Second UPDATE                                     | affected_rows=0            |

---

## 6. Ticket Status Transitions

### 6.1 Valid Transitions

| ID       | From Status     | To Status       | Actor      | Endpoint                                       | Expected                                                               |
| -------- | --------------- | --------------- | ---------- | ---------------------------------------------- | ---------------------------------------------------------------------- |
| STAT-001 | new             | assigned        | Technician | PUT /claim                                     | 200 OK                                                                 |
| STAT-002 | new             | canceled        | Customer   | PUT /cancel                                    | 200 OK                                                                 |
| STAT-003 | assigned        | in_progress     | Technician | PUT /start                                     | 200 OK                                                                 |
| STAT-004 | in_progress     | on_hold         | Technician | PUT /hold                                      | 200 OK                                                                 |
| STAT-005 | in_progress     | pending_signoff | Technician | PUT /pending-signoff (onsite, customer absent) | 200 OK                                                                 |
| STAT-006 | in_progress     | closed          | Technician | PUT /close (with signature evidence)           | 200 OK                                                                 |
| STAT-007 | on_hold         | in_progress     | Technician | PUT /resume                                    | 200 OK                                                                 |
| STAT-008 | on_hold         | pending_signoff | Technician | PUT /pending-signoff                           | 200 OK (per SOP Table 7)                                               |
| STAT-009 | pending_signoff | closed          | Technician | PUT /close (after customer confirms or signs)  | 200 OK (per SOP: Technician closes, not Customer)                      |
| STAT-018 | assigned        | pending_signoff | Technician | PUT /pending-signoff                           | 200 OK (per SOP Table 7: Assigned can go directly to Pending Sign-Off) |
| STAT-019 | assigned        | on_hold         | Technician | PUT /hold                                      | 200 OK (per SOP Table 7)                                               |

### 6.2 Invalid Transitions

| ID       | From Status | To Status   | Actor      | Expected                                   |
| -------- | ----------- | ----------- | ---------- | ------------------------------------------ |
| STAT-010 | assigned    | closed      | Technician | 400 Bad Request (must start first)         |
| STAT-011 | new         | in_progress | Technician | 400 Bad Request (must claim first)         |
| STAT-012 | closed      | any         | Any        | 400 Bad Request (final state)              |
| STAT-013 | canceled    | any         | Any        | 400 Bad Request (final state)              |
| STAT-014 | assigned    | canceled    | Customer   | 400 Bad Request (can only cancel from new) |

### 6.4 Policy-Based Cancellation (Manager/Admin)

> [!NOTE]
> Per SOP + API spec: Service Manager and System Admin may cancel tickets **from any non-terminal status** with a **reason required**.

| ID       | From Status     | Actor           | Input                          | Expected                                           |
| -------- | --------------- | --------------- | ------------------------------ | -------------------------------------------------- |
| CANC-001 | assigned        | Service Manager | reason="Customer unresponsive" | 200 OK, status='canceled'                          |
| CANC-002 | in_progress     | Service Manager | reason="Contract terminated"   | 200 OK, status='canceled'                          |
| CANC-003 | on_hold         | Service Manager | reason="Duplicate ticket"      | 200 OK, status='canceled'                          |
| CANC-004 | pending_signoff | Service Manager | reason="Customer refused sign" | 200 OK, status='canceled'                          |
| CANC-005 | assigned        | System Admin    | reason="Policy override"       | 200 OK, status='canceled'                          |
| CANC-006 | any non-closed  | Manager/Admin   | reason missing or empty        | 400 Bad Request (reason required for policy-based) |
| CANC-007 | closed          | Manager/Admin   | reason="Reopen needed"         | 400 Bad Request (terminal state)                   |
| CANC-008 | canceled        | Manager/Admin   | reason="Re-cancel"             | 400 Bad Request (terminal state)                   |
| CANC-009 | assigned        | Manager         | Policy-cancel other company    | 403 Forbidden (tenant isolation)                   |
| CANC-010 | any             | Manager/Admin   | Policy-cancel success          | audit_log entry with reason, notification created  |

### 6.3 Status Change Side Effects

| ID       | Test Case                       | Expected                                        |
| -------- | ------------------------------- | ----------------------------------------------- |
| STAT-015 | Status change creates audit log | audit_log entry with old_values, new_values     |
| STAT-016 | Status change notifies customer | Customer receives 'status_changed' notification |
| STAT-017 | Message does NOT change status  | POST message → status unchanged                 |

---

## 7. Messaging

### 7.1 Send Message

| ID      | Test Case                                | Actor      | Precondition                             | Input                          | Expected                                                                   |
| ------- | ---------------------------------------- | ---------- | ---------------------------------------- | ------------------------------ | -------------------------------------------------------------------------- |
| MSG-001 | Technician sends message                 | Technician | Ticket assigned to this tech             | content, optional attachments  | 201 Created                                                                |
| MSG-002 | Customer sends message (assigned ticket) | Customer   | Ticket status != New (has assigned tech) | content, optional attachments  | 201 Created                                                                |
| MSG-003 | Empty message                            | Any        | -                                        | content=""                     | 400 Bad Request                                                            |
| MSG-004 | Message with attachment                  | Any        | Ticket assigned                          | content + file                 | Message + attachment created                                               |
| MSG-011 | Customer sends message (New status)      | Customer   | Ticket status = New (no tech assigned)   | content                        | 403 Forbidden (per SOP Table 14: message thread unlocked only after claim) |
| MSG-012 | Customer views messages (New status)     | Customer   | Ticket status = New                      | GET /api/tickets/{id}/messages | 200 OK, read-only view allowed                                             |
| MSG-013 | Technician sends message (unclaimed)     | Technician | Ticket not assigned to this tech         | content                        | 403 Forbidden                                                              |

### 7.2 Message Notifications

| ID      | Test Case                      | Actor            | Expected                                |
| ------- | ------------------------------ | ---------------- | --------------------------------------- |
| MSG-005 | Tech message notifies customer | Technician sends | Customer receives 'message_received'    |
| MSG-006 | Customer message notifies tech | Customer sends   | Technician receives 'message_received'  |
| MSG-007 | Message creates audit log      | Any              | audit_log action='ticket.message_added' |

### 7.3 View Messages

| ID      | Test Case                                            | Expected                                                                         |
| ------- | ---------------------------------------------------- | -------------------------------------------------------------------------------- |
| MSG-008 | Messages sorted chronologically                      | Oldest first                                                                     |
| MSG-009 | Customer sees all messages                           | All messages visible                                                             |
| MSG-010 | Technician sees all messages (assigned tickets only) | 200 OK for assigned-to-current-tech; 403 (or 404) if ticket not claimed/assigned |

---

## 8. Attachments

### 8.1 Upload Attachments

| ID      | Test Case                   | Input                     | Expected                                |
| ------- | --------------------------- | ------------------------- | --------------------------------------- |
| ATT-001 | Upload image                | jpg, < 10MB               | 201 Created                             |
| ATT-002 | Upload multiple images      | 5 files                   | All saved                               |
| ATT-003 | File too large              | > 10MB                    | 413 Payload Too Large                   |
| ATT-004 | Invalid file type           | .exe                      | 400 Bad Request                         |
| ATT-005 | Upload with ticket creation | Files on submit           | attachment_type='problem_photo'         |
| ATT-006 | Upload with message         | File with reply           | attachment_type='other', message_id set |
| ATT-007 | Upload fixed photo          | Technician completes work | attachment_type='fixed_photo'           |

### 8.2 Attachment Types

| ID      | Type          | Context                      |
| ------- | ------------- | ---------------------------- |
| ATT-008 | problem_photo | Ticket creation (customer)   |
| ATT-009 | fixed_photo   | Work completion (technician) |
| ATT-010 | other         | Message attachment           |

### 8.3 Attachment Access Control

| ID      | Test Case                                        | Precondition                     | Expected                                                                     |
| ------- | ------------------------------------------------ | -------------------------------- | ---------------------------------------------------------------------------- |
| ATT-011 | Customer downloads own ticket attachment         | Ticket belongs to customer's org | 200 OK                                                                       |
| ATT-012 | Technician downloads assigned ticket attachment  | Ticket assigned to this tech     | 200 OK                                                                       |
| ATT-013 | Manager downloads any attachment (same org)      | Ticket in manager's org          | 200 OK                                                                       |
| ATT-014 | Technician downloads unclaimed ticket attachment | Ticket status=New, not claimed   | 403 Forbidden (per SOP Table 14: attachment download disabled until claimed) |
| ATT-015 | Technician views attachment count (pre-claim)    | Ticket status=New                | 200 OK, returns count only (no actual files)                                 |
| ATT-016 | Manager downloads unclaimed ticket attachment    | Ticket status=New, manager's org | 200 OK (per SOP Table 14: Service Manager per RBAC)                          |

---

## 9. On Hold Flow

### 9.1 Put On Hold

| ID       | Test Case                  | Input                                          | Expected                 |
| -------- | -------------------------- | ---------------------------------------------- | ------------------------ |
| HOLD-001 | Put on hold with reason    | on_hold_reason='WAITING_PARTS' (optional note) | 200 OK, status='on_hold' |
| HOLD-002 | Put on hold missing reason | Missing on_hold_reason field                   | 400 Bad Request          |
| HOLD-003 | Put on hold empty reason   | on_hold_reason='' (empty string)               | 400 Bad Request          |
| HOLD-004 | Put on hold from assigned  | status='assigned' + valid on_hold_reason       | 200 OK, status='on_hold' |

### 9.2 Resume From Hold

| ID       | Test Case                | Precondition      | Expected                                  |
| -------- | ------------------------ | ----------------- | ----------------------------------------- |
| HOLD-005 | Resume to in_progress    | status='on_hold'  | status='in_progress', on_hold_reason=NULL |
| HOLD-006 | Resume creates audit log | Successful resume | audit_log entry created                   |
| HOLD-007 | Resume notifies customer | Successful resume | Customer notified                         |

---

## 10. Remote Guidance Flow

### 10.1 Remote Resolution

| ID         | Test Case                    | Steps                                    | Expected                               |
| ---------- | ---------------------------- | ---------------------------------------- | -------------------------------------- |
| REMOTE-001 | Technician provides guidance | Send message with instructions           | Message created                        |
| REMOTE-002 | Set on hold waiting reply    | PUT /hold with 'Waiting Customer Reply'  | status='on_hold'                       |
| REMOTE-003 | Customer confirms fixed      | Customer sends "It worked"               | Message created                        |
| REMOTE-004 | Close as remote              | PUT /close with resolution_type='remote' | status='closed', no signature required |

### 10.2 Remote Closure Validation

| ID         | Test Case                           | Expected                    |        |
| ---------- | ----------------------------------- | --------------------------- | ------ |
| REMOTE-005 | Remote closure no signature needed  | Close without signature_url | 200 OK |
| REMOTE-006 | Remote closure sets resolution_type | resolution_type='remote'    |        |

---

## 11. On-Site Service & Closure

### 11.1 On-Site with Physical Signature

| ID         | Test Case                     | Steps                            | Expected                                  |
| ---------- | ----------------------------- | -------------------------------- | ----------------------------------------- |
| ONSITE-001 | Upload fixed photos           | Upload after repair              | attachment_type='fixed_photo'             |
| ONSITE-002 | Close with physical signature | Customer signs paper, PUT /close | status='closed', resolution_type='onsite' |
| ONSITE-003 | Signature photo uploaded      | Paper signature scanned          | attachment created                        |

### 11.2 On-Site with Remote Confirmation

| ID         | Test Case                         | Steps                                 | Expected                                         |
| ---------- | --------------------------------- | ------------------------------------- | ------------------------------------------------ |
| ONSITE-004 | Set pending_signoff               | Customer absent, PUT /pending-signoff | status='pending_signoff'                         |
| ONSITE-005 | Pending signoff notifies customer | Tech sets pending                     | Customer receives 'pending_signoff' notification |

> **Note:** ONSITE-006 (Customer rejects signoff → revert to in_progress) was **REMOVED**. Per SOP Table 7, Pending Sign-Off can only transition to Closed or Canceled. There is no "reject" flow that reverts to In Progress. If customer disputes, it should be handled via messaging or policy-based cancellation.

### 11.3 Closure Validation

| ID         | Test Case                 | Expected                                       |
| ---------- | ------------------------- | ---------------------------------------------- |
| ONSITE-007 | Closure notifies customer | Customer receives 'ticket_closed' notification |
| ONSITE-008 | Closure creates audit log | action='closed' logged                         |
| ONSITE-009 | Closed ticket is final    | Cannot change status after closed              |

---

## 12. Customer Cancellation

### 12.1 Cancel Flow

| ID         | Test Case               | Precondition         | Input                             | Expected          |
| ---------- | ----------------------- | -------------------- | --------------------------------- | ----------------- |
| CANCEL-001 | Cancel from new         | status='new'         | reason='Issue resolved on my own' | status='canceled' |
| CANCEL-002 | Cancel without reason   | status='new'         | Missing reason                    | 400 Bad Request   |
| CANCEL-003 | Cancel from assigned    | status='assigned'    | -                                 | 400 Bad Request   |
| CANCEL-004 | Cancel from in_progress | status='in_progress' | -                                 | 400 Bad Request   |
| CANCEL-005 | Cancel from on_hold     | status='on_hold'     | -                                 | 400 Bad Request   |

### 12.2 Cancel Side Effects

| ID         | Test Case                           | Expected                                                                         |
| ---------- | ----------------------------------- | -------------------------------------------------------------------------------- |
| CANCEL-006 | Cancel removes from unassigned pool | Not visible in unassigned                                                        |
| CANCEL-007 | Cancel notifies technicians         | Verify all technicians in SAME company_id receive 'ticket_canceled' notification |
| CANCEL-008 | Cancel creates audit log            | action='canceled' with note                                                      |
| CANCEL-009 | Cancel reason options               | Dropdown: Issue resolved, Submitted by mistake, No longer needed, Other          |

---

## 13. Manager Functions

### 13.1 Dashboard Metrics

| ID      | Test Case             | Query                                      | Expected      |
| ------- | --------------------- | ------------------------------------------ | ------------- |
| MGR-001 | Count unassigned      | status='new'                               | Correct count |
| MGR-002 | Count in_progress     | status IN ('assigned','in_progress')       | Correct count |
| MGR-003 | Count on_hold         | status='on_hold'                           | Correct count |
| MGR-004 | Count pending_signoff | status='pending_signoff'                   | Correct count |
| MGR-005 | Count closed today    | status='closed' AND DATE(updated_at)=TODAY | Correct count |

### 13.2 Technician Workload

| ID      | Test Case               | Expected                                     |
| ------- | ----------------------- | -------------------------------------------- |
| MGR-006 | Workload per technician | assigned, in_progress, closed_today per tech |
| MGR-007 | All technicians listed  | All users with role='technician'             |

### 13.3 Priority Override

| ID      | Test Case                    | Actor        | Input                     | Expected                               |
| ------- | ---------------------------- | ------------ | ------------------------- | -------------------------------------- |
| MGR-008 | Override priority            | Manager      | priority='critical', note | 200 OK, priority changed               |
| MGR-009 | Override without note        | Manager      | Missing note              | 400 Bad Request (optional)             |
| MGR-010 | Override notifies technician | Manager      | -                         | Technician receives 'priority_changed' |
| MGR-011 | Override creates audit log   | Manager      | -                         | action='priority_changed' with old/new |
| MGR-012 | Admin can override           | System Admin | -                         | 200 OK                                 |

---

## 14. Notifications

### 14.1 Notification Triggers

| Event                             | Recipients                                   | Channel | Expected             |
| --------------------------------- | -------------------------------------------- | ------- | -------------------- |
| ticket_created                    | Customer who created ticket                  | In-app  | Notification created |
| ticket_created                    | All Technicians in SAME company_id as ticket | In-app  | Notification created |
| ticket_claimed                    | Ticket Customer                              | In-app  | Notification created |
| message_received (tech->customer) | Ticket Customer                              | In-app  | Notification created |
| message_received (customer->tech) | Assigned Technician                          | In-app  | Notification created |
| ticket_closed                     | Ticket Customer                              | In-app  | Notification created |
| ticket_canceled                   | Ticket Customer                              | In-app  | Notification created |
| ticket_canceled                   | All Technicians in SAME company_id as ticket | In-app  | Notification created |

### 14.2 Notification API

| ID        | Test Case                | Request                            | Expected                     |
| --------- | ------------------------ | ---------------------------------- | ---------------------------- |
| NOTIF-010 | Get notifications        | GET /api/notifications             | List of user's notifications |
| NOTIF-011 | Filter unread            | GET /api/notifications?unread=true | Only unread                  |
| NOTIF-012 | Mark as read             | PUT /api/notifications/{id}/read   | is_read=true                 |
| NOTIF-013 | Mark all read            | PUT /api/notifications/read-all    | All is_read=true             |
| NOTIF-014 | Notification sorted DESC | GET /api/notifications             | Newest first                 |

### 14.3 Notification UI

| ID        | Test Case                 | Expected                   |
| --------- | ------------------------- | -------------------------- |
| NOTIF-015 | Bell icon badge           | Shows unread count         |
| NOTIF-016 | Polling refresh           | Updates every 30 seconds   |
| NOTIF-017 | Click navigates to ticket | Click → ticket detail page |

## 15. Service Reports

### 15.1 Report Generation

| ID      | Test Case                          | Precondition                   | Steps                                          | Expected                                                                                             |
| ------- | ---------------------------------- | ------------------------------ | ---------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| RPT-001 | Report generated on ticket closure | Ticket transitions to 'closed' | Close ticket (remote/onsite)                   | Service report created & linked to ticket, visible to customer                                       |
| RPT-002 | Report access control (org scoped) | Report exists                  | Customer/Assigned Tech/Manager requests report | 200 OK for allowed roles in same org; 403 for cross-org/unauthorized                                 |
| RPT-003 | Report immutability / versioning   | Report exists                  | Re-open not allowed; regenerate attempt        | Report remains consistent (idempotent) OR new version logged (per SOP decision), audit entry created |

## 16. Tenant Isolation (Multi-tenant)

> Rule: Every tenant-scoped query must enforce `company_id`.
> Exceptions (global tables) must still be accessed safely.

| ID         | Test Case                                     | Precondition                                 | Steps / Input                                         | Expected Result                                               |
| ---------- | --------------------------------------------- | -------------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------- |
| TENANT-001 | Company scope enforced (tickets)              | User A (company_id=1), User B (company_id=2) | User A GET /tickets/1005 (belongs to company_id=2)    | 404 Not Found (or 403)                                        |
| TENANT-002 | Company scope enforced (list)                 | User A (company_id=1)                        | GET /tickets                                          | Only tickets where tickets.company_id = 1                     |
| TENANT-003 | Company scope enforced (messages)             | Ticket in company_id=1                       | User from company_id=2 GET /tickets/{id}/messages     | 404/403                                                       |
| TENANT-004 | Company scope enforced (attachments download) | Attachment belongs to company_id=1           | User from company_id=2 GET /attachments/{id}/download | 404/403                                                       |
| TENANT-005 | Unassigned pool is company-scoped             | Tech A (company_id=1), Tech B (company_id=2) | Tech B GET /tickets/unassigned                        | Only NEW tickets where company_id = 2                         |
| TENANT-006 | Pre-claim preview only                        | Ticket NEW, unclaimed                        | Tech GET /tickets/{id} before claim                   | Preview fields only (no PII/address/photos/messages/download) |
| TENANT-007 | Claim atomic + company-safe                   | Ticket NEW in company_id=1                   | Tech from company_id=2 PUT /tickets/{id}/claim        | 404/403 (must not claim cross-company)                        |
| TENANT-008 | Audit timeline is company-safe                | audit_logs is global (no company_id column)  | Fetch ticket timeline must JOIN tickets(company_id=1) | Must not leak logs from other companies                       |
| TENANT-009 | System Admin can see all                      | system_admin session                         | system_admin GET any ticket/log                       | Allowed (super-tenant)                                        |

---

## 17. API Security

### 17.1 Authentication

| ID      | Test Case       | Request                                    | Expected         |
| ------- | --------------- | ------------------------------------------ | ---------------- |
| SEC-001 | No session      | Any protected endpoint (no session cookie) | 401 Unauthorized |
| SEC-002 | Invalid session | Tampered/invalid session cookie            | 401 Unauthorized |
| SEC-003 | Expired session | Expired session                            | 401 Unauthorized |

### 17.2 Input Validation

| ID      | Test Case          | Input                                    | Expected                       |
| ------- | ------------------ | ---------------------------------------- | ------------------------------ |
| SEC-004 | SQL injection      | subject: "'; DROP TABLE ticket;--"       | Sanitized, parameterized query |
| SEC-005 | XSS in description | description: "<script>alert(1)</script>" | Escaped in output              |
| SEC-006 | Oversized payload  | 50MB request                             | 413 Payload Too Large          |
| SEC-007 | Invalid ticket ID  | GET /api/tickets/not-an-id               | 400 Bad Request                |
| SEC-008 | IDOR attempt       | Access other org ticket ID               | 403 Forbidden                  |

### 17.3 Rate Limiting

| ID      | Test Case       | Limit   | Expected               |
| ------- | --------------- | ------- | ---------------------- |
| SEC-009 | Login attempts  | 5/min   | 429 after 5th attempt  |
| SEC-010 | Ticket creation | 10/hr   | 429 after 10th ticket  |
| SEC-011 | API general     | 100/min | 429 after 100 requests |

### 17.4 CSRF Protection (State-changing requests incl. HTMX)

| ID      | Test Case                                           | Precondition                          | Request / Steps                                                                    | Expected                                                                                            |
| ------- | --------------------------------------------------- | ------------------------------------- | ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| SEC-012 | Missing CSRF token blocks state-changing request    | User logged in (valid session cookie) | POST /api/tickets (or PUT /api/tickets/{id}/start) without CSRF token/header       | 403 Forbidden (or 400 Bad Request per implementation). No side effects (no ticket created/updated). |
| SEC-013 | Invalid CSRF token is rejected                      | User logged in                        | POST /api/tickets with invalid/expired CSRF token                                  | 403 Forbidden (or 400). No side effects.                                                            |
| SEC-014 | CSRF token required for HTMX state-changing request | User logged in                        | HTMX POST (HX-Request: true) e.g. POST /htmx/tickets/{id}/claim without CSRF token | 403 Forbidden (or 400). Ticket must remain unclaimed.                                               |
| SEC-015 | Valid CSRF token allows state change                | User logged in                        | Repeat SEC-012/014 but include valid CSRF token                                    | 201/200 OK. State change succeeds and audit/history updated.                                        |

## 18. Performance

### 18.1 Response Time

| ID       | Test Case            | Load             | Expected |
| -------- | -------------------- | ---------------- | -------- |
| PERF-001 | Dashboard load       | 20 concurrent    | < 500ms  |
| PERF-002 | Ticket list load     | 100 tickets      | < 1s     |
| PERF-003 | Unassigned pool load | 50 tickets       | < 500ms  |
| PERF-004 | Ticket detail load   | With 30 messages | < 500ms  |

### 18.2 Database Performance

| ID       | Test Case                     | Query                | Expected   |
| -------- | ----------------------------- | -------------------- | ---------- |
| PERF-005 | Index on ticket.status        | Filter by status     | Uses index |
| PERF-006 | Index on ticket.assigned_to   | Filter by technician | Uses index |
| PERF-007 | Index on notification.user_id | Filter by user       | Uses index |
| PERF-008 | Index on notification.is_read | Filter unread        | Uses index |

---

## 19. Database Integrity

### 19.1 Constraints

| ID     | Test Case               | Action                                    | Expected                       |
| ------ | ----------------------- | ----------------------------------------- | ------------------------------ |
| DB-001 | Unique username per org | Insert duplicate username within same org | Constraint error               |
| DB-002 | FK ticket→company       | Delete company with tickets               | RESTRICT (prevent deletion)    |
| DB-003 | FK ticket→category      | Delete category with tickets              | RESTRICT                       |
| DB-004 | FK message→ticket       | Delete ticket (if allowed)                | Cascade delete messages        |
| DB-005 | FK attachment→ticket    | Delete ticket (if allowed)                | Cascade delete attachments     |
| DB-006 | FK notification→ticket  | Delete ticket (if allowed)                | SET NULL on ticket_id          |
| DB-007 | **No DELETE endpoint**  | DELETE /api/tickets/{id}                  | **404 Not Found** (MVP policy) |

### 19.2 Data Consistency

| ID     | Test Case                | Scenario                         | Expected                         |
| ------ | ------------------------ | -------------------------------- | -------------------------------- |
| DB-008 | Atomic claim             | Two techs claim simultaneously   | One succeeds                     |
| DB-009 | Status transition atomic | Concurrent status updates        | One succeeds                     |
| DB-010 | Audit log always created | Any status change                | audit_logs record never missing  |
| DB-011 | Audit query tenant-safe  | Query audit without ticket check | Must use JOIN from tickets table |

---

## Test Data Seeds

### Categories

```sql
INSERT INTO categories (id, name, priority_default, sort_order) VALUES
(1, 'Emergency', 'critical', 1),
(2, 'Equipment Failure', 'high', 2),
(3, 'Maintenance', 'medium', 3),
(4, 'Installation', 'medium', 4),
(5, 'Inspection', 'low', 5),
(6, 'Consultation', 'low', 6);
```

### Companies

```sql
INSERT INTO companies (id, name, address, contact_info, service_type) VALUES
(1, 'ABC Manufacturing', '123 Industrial Rd', 'contact@abc.com', 'hardware'),
(2, 'XYZ Corp', '456 Business Ave', 'info@xyz.com', 'hardware');
```

### Users

```sql
INSERT INTO users (id, company_id, email, password_hash, full_name, phone, role, is_active) VALUES
(1, 1, 'john@abc.com', '$2b$...', 'John Doe', '0901234567', 'customer', 1),
(2, 2, 'jane@xyz.com', '$2b$...', 'Jane Smith', '0912345678', 'customer', 1),
(10, 1, 'mike_tech@abc.com', '$2b$...', 'Mike Tech', '0923456789', 'technician', 1),
(11, 2, 'sara_tech@xyz.com', '$2b$...', 'Sara Tech', '0934567890', 'technician', 1),
(20, 1, 'manager@abc.com', '$2b$...', 'Manager One', '0945678901', 'service_manager', 1),
(30, NULL, 'sysadmin@teampl.com', '$2b$...', 'System Admin', '0956789012', 'system_admin', 1);

```

### Tickets

```sql
INSERT INTO tickets (id, company_id, customer_id, category_id, assigned_to, subject, description, priority, status, location_address, site_area, contact_phone) VALUES
(1001, 1, 1, 2, NULL, 'CNC Machine Error', 'Machine shows E-501 error', 'high', 'new', 'Factory A - Line 3', 'Zone A', '0901234567'),
(1002, 1, 1, 2, 10, 'Conveyor Belt Issue', 'Belt is slipping', 'high', 'assigned', 'Factory A - Line 2', 'Zone A', '0901234567'),
(1003, 1, 1, 3, 10, 'Scheduled Maintenance', 'Monthly checkup', 'medium', 'in_progress', 'Factory A - Workshop', 'Zone B', '0901234567'),
(1004, 2, 2, 1, 11, 'Emergency Shutdown', 'Production line stopped', 'critical', 'on_hold', 'Plant B - Main line', 'Zone C', '0912345678'),
(1005, 1, 1, 6, 10, 'Technical Consultation', 'Need advice on upgrade', 'low', 'closed', 'Office A', 'Zone D', '0901234567');
```

---

## Test Execution Checklist

- [ ] Unit tests: Models, services, utils
- [ ] Integration tests: API endpoints
- [ ] E2E tests: Full user flows (Playwright/Cypress)
- [ ] Security tests: Auth, authz, injection
- [ ] Performance tests: Load, stress
- [ ] Tenant isolation tests: Cross-org access
- [ ] Race condition tests: Concurrent claims
- [ ] Mobile responsiveness: Viewport tests

---

## Resolved Decisions

| #   | Question                                     | Decision                                                                                                                                                                                                                               |
| --- | -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Technician access to unclaimed ticket detail | **PREVIEW ONLY** - Per SOP Table 14: Show Ticket ID, Category, Priority, short description, created time, site (no exact address), attachments count. Do NOT show customer PII, exact address, photos, or message thread before claim. |
| 2   | Cancel approved requests (Phase 2)           | **ALLOW WITH CONSTRAINTS** - Policy-based with reason required                                                                                                                                                                         |
| 3   | Concurrent session handling                  | **ALLOW MULTIPLE DEVICES**                                                                                                                                                                                                             |
| 4   | Rate limiting thresholds                     | **Login:** 5/min, **Create Ticket:** 10/hr, **API General:** 100/min                                                                                                                                                                   |
