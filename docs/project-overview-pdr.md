# Project Overview & Product Development Requirements
## Service Ticket System

> **Version:** 2.0 | **Updated:** 2026-02-23 | **Reference:** TEAMPL-SOP-033

---

## Product Overview

**Product Name:** Service Ticket System
**Organization:** TEAMPL
**URL:** https://ticket.oanhhong.xyz

A multi-tenant service ticket management system enabling companies to submit, track, and resolve service requests. Supports four distinct user roles with real-time communication via WebSocket.

### Target Users

| Role | Description |
|---|---|
| Customer | Company staff submitting service requests |
| Technician | Service staff claiming and resolving tickets |
| Service Manager | Oversight of team workload, SLA compliance, ticket assignment |
| System Admin | Platform administration: companies, users, settings, audit logs |

---

## Key Features

### Core Ticket Lifecycle
- Customer self-registration with automatic company creation
- Ticket creation with category-based priority assignment
- Technician first-claim-wins pool (atomic race-condition safe)
- Full status workflow: NEW → ASSIGNED → IN_PROGRESS → ON_HOLD → PENDING_SIGNOFF → CLOSED (+ CANCELED branch)
- Customer sign-off confirmation before closure

### SLA Tracking
- Auto-calculated response and resolution deadlines based on priority
- Hold time excluded from effective resolution duration
- SLA result recorded: `on_time`, `late`, or `pending`
- Manager can override priority and set custom deadlines

### Real-Time Communication
- WebSocket-based chat per ticket (Flask-SocketIO + Redis)
- In-app notification system with unread badge counts
- Dashboard auto-refresh on ticket events
- Company-wide and role-based broadcast rooms

### Multi-Tenant Architecture
- Company-based tenant isolation (all queries filtered by `company_id`)
- System Admin operates cross-tenant
- Ticket IDs scoped per company: `TKT-{COMPANY_CODE}-{SEQ}`

### File Attachments
- Upload problem photos, fixed photos, signatures, and documents
- Ticket-level and message-level attachments
- Authenticated download only (no public URLs)

### Audit Trail
- All CRUD operations logged with actor, timestamp, old/new values
- Dual visibility: `PUBLIC` (customer-visible timeline) and `ADMIN` (security events)

---

## Technical Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Flask 3.1.2, Flask-SocketIO |
| ORM | SQLAlchemy 2.0.46, Flask-SQLAlchemy 3.1.1 |
| Database | MySQL 8.0 (Docker), PyMySQL 1.1.2 |
| Auth | Flask-Login 0.6.3, bcrypt 5.0.0 |
| Frontend | Jinja2 3.1.6, Bootstrap, vanilla JS |
| WebSocket | Flask-SocketIO + Redis 7 (message queue) |
| Email | Flask-Mail 0.10.0 |
| Migrations | Alembic 1.18.1, Flask-Migrate 4.1.0 |
| Validation | Flask-WTF 1.2.2, Pydantic 2.x |
| Deployment | Docker Compose, Gunicorn, Nginx, Cloudflare Tunnel |

---

## Architecture Overview

```
Browser
  └── Nginx (SSL termination)
        └── Flask app (Gunicorn, eventlet)
              ├── REST API (blueprints: auth, tickets, admin, manager, notifications, attachments)
              ├── Page routes (Jinja2 server-rendered HTML)
              ├── WebSocket (Flask-SocketIO via Redis)
              ├── MySQL 8.0 (SQLAlchemy ORM)
              └── File storage (app/static/uploads/)
```

### Application Factory Pattern

`create_app()` in `app/__init__.py` initializes extensions, registers blueprints, and configures middleware:
- `db` — SQLAlchemy
- `migrate` — Flask-Migrate
- `login_manager` — Flask-Login
- `socketio` — Flask-SocketIO (async_mode=eventlet)
- `mail` — Flask-Mail
- `ProxyFix` — Cloudflare X-Forwarded header trust

---

## Functional Requirements

### User Management
- Self-service customer registration (creates company + user atomically)
- Admin creates technician/manager/admin accounts
- Profile: name, phone(s), bio, address, avatar upload
- Password change with current password verification
- Email verification token flow (forgot/reset password)
- Soft deactivation (is_active flag, no hard deletes)

### Ticket Management
- Create with: subject, description, category, priority, location, site area, contact phone
- Ticket ID auto-generated: `TKT-{CODE}-{SEQ:03d}`
- Status transitions enforced server-side per role
- On-hold reasons: WAITING_CUSTOMER_REPLY, WAITING_PARTS, SCHEDULING, OTHER
- Resolution types: REMOTE, ONSITE
- Work summary recorded at pending_signoff

### Dashboard & Reporting
- Customer: own tickets list + create button
- Technician: unassigned pool + assigned tickets + activity timeline
- Manager: SLA metrics, team efficiency, chart data, all tickets
- Admin: system-wide stats, user/company/category management, audit logs

---

## Non-Functional Requirements

### Security
- bcrypt password hashing (auto-salt)
- HttpOnly, SameSite=Lax, Secure (prod) session cookies
- RBAC enforcement on every endpoint
- Tenant isolation: `company_id` filter on all queries
- SQL injection protection via SQLAlchemy ORM
- File type whitelist + size limits on uploads
- CSRF protection via Flask-WTF
- Session inactivity timeout (configurable, default 30 min)

### Performance
- Database indexes: `company_id`, `status`, `priority`, `created_at`
- Pagination: default 20 items/page
- WebSocket via Redis adapter (scalable multi-worker)

### Reliability
- ACID transactions (MySQL InnoDB)
- Atomic ticket claim (first-claim-wins via single UPDATE)
- Soft deletes only for tickets (preserve audit evidence)
- Foreign key constraints enforced

---

## SLA Definitions

| Priority | Response SLA | Resolution SLA |
|---|---|---|
| CRITICAL | 1 hour | 4 hours |
| HIGH | 2 hours | 24 hours |
| MEDIUM | 4 hours | 48 hours |
| LOW | 8 hours | 72 hours |

---

## Data Model Summary

| Model | Table | Purpose |
|---|---|---|
| Company | `companies` | Multi-tenant boundary |
| User | `users` | All roles (customer/technician/manager/admin) |
| Ticket | `tickets` | Core service request entity |
| Category | `categories` | Problem type classification |
| Message | `messages` | Ticket conversation thread |
| Attachment | `attachments` | File uploads (ticket & message level) |
| Notification | `notifications` | In-app alerts |
| AuditLog | `audit_logs` | Activity tracking |
| SystemSetting | `system_settings` | Key-value config store |
| TicketHoldInterval | `ticket_hold_intervals` | Hold time tracking for SLA |
| UserPreference | `user_preferences` | Per-user notification preferences |

---

## Out of Scope (Current Version)

- SMS notifications
- Mobile native app
- Auto-assignment algorithm
- Recurring tickets
- Knowledge base
- Multi-language support (i18n)
- Third-party integrations (Slack, Teams, Zapier)

---

## Unresolved Questions

1. WebSocket scaling strategy beyond single server (Redis adapter configured but needs load test)
2. File storage migration path: local disk to S3/CDN
3. Rate limiting implementation: nginx or Flask-Limiter
4. Monitoring and alerting setup (Sentry, Prometheus, etc.)
5. Database backup frequency and retention policy
