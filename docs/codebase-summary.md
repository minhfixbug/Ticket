# Codebase Summary
## Service Ticket System

> **Updated:** 2026-02-23 | **Stack:** Python 3.12 + Flask + MySQL

---

## Directory Structure

```
D:/ticket/
├── app/                          # Flask application package
│   ├── __init__.py               # App factory, extensions, blueprints
│   ├── models/                   # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── user.py               # User + UserRole enum
│   │   ├── company.py            # Company (multi-tenant boundary)
│   │   ├── ticket.py             # Ticket + status/priority enums
│   │   ├── category.py           # Category (problem classification)
│   │   ├── message.py            # Message (ticket chat thread)
│   │   ├── attachment.py         # Attachment (file uploads)
│   │   ├── notification.py       # Notification (in-app alerts)
│   │   ├── audit_log.py          # AuditLog (activity tracking)
│   │   ├── system_setting.py     # SystemSetting (key-value config)
│   │   ├── ticket_hold_interval.py # TicketHoldInterval (SLA hold tracking)
│   │   └── user_preference.py    # UserPreference (notification prefs)
│   ├── routes/                   # Flask blueprints (controller layer)
│   │   ├── __init__.py
│   │   ├── auth.py               # auth_bp + auth_api_bp
│   │   ├── pages.py              # pages_bp (server-rendered HTML)
│   │   ├── tickets.py            # tickets_bp (ticket CRUD + messages)
│   │   ├── categories.py         # categories_bp
│   │   ├── notifications.py      # notifications_bp
│   │   ├── attachments.py        # attachments_bp (file upload/download)
│   │   ├── socket_events.py      # WebSocket event handlers
│   │   ├── admin.py              # admin_bp (system admin panel)
│   │   └── manager.py            # manager_bp (service manager panel)
│   ├── services/                 # Business logic layer
│   │   ├── __init__.py
│   │   ├── email_service.py      # Email sending (Flask-Mail)
│   │   └── notification_preference_service.py # Notification pref logic
│   ├── templates/                # Jinja2 HTML templates
│   │   ├── base.html             # Root layout (nav, sidebar, scripts)
│   │   ├── auth/                 # Login, register, password reset
│   │   ├── customer/             # Customer portal templates
│   │   ├── technician/           # Technician portal templates
│   │   ├── manager/              # Manager portal templates
│   │   ├── admin/                # Admin portal templates
│   │   └── emails/               # Email template files
│   └── static/                   # Static assets
│       ├── css/
│       ├── js/
│       ├── images/
│       └── uploads/              # User-uploaded files
├── migrations/                   # SQL migration scripts (001–014)
├── nginx/                        # Nginx configuration files
├── cloudflared/                  # Cloudflare Tunnel config
├── docs/                         # Project documentation
├── db/                           # Database schema docs + ERD
├── sop/                          # Standard Operating Procedures
├── plans/                        # Implementation plans
├── frontend/prototypes/          # Static HTML UI prototypes
├── config.py                     # Flask Config class
├── run.py                        # Application entry point
├── requirements.txt              # Python dependencies
├── docker-compose.yml            # Docker development config
├── docker-compose.prod.yml       # Docker production config
├── Dockerfile                    # App container build
├── ecosystem.config.js           # PM2 config (optional)
└── env.example                   # Environment variable template
```

---

## Key Files

| File | Purpose |
|---|---|
| `app/__init__.py` | App factory (`create_app()`), extension init, blueprint registration |
| `config.py` | `Config` class loading env vars; builds `SQLALCHEMY_DATABASE_URI` |
| `run.py` | Entry point; calls `create_app()` + `socketio.run()` on port 4444 (dev) |
| `app/routes/socket_events.py` | All SocketIO event handlers + broadcast helper functions |
| `app/routes/tickets.py` | Ticket CRUD, status transitions, messaging, SLA calculation |
| `app/routes/auth.py` | Login, register, profile, password, avatar, reset password |
| `app/routes/admin.py` | Company/user/category/setting management for SYSTEM_ADMIN |
| `app/routes/manager.py` | SLA dashboard, team stats, ticket assignment for SERVICE_MANAGER |
| `app/services/email_service.py` | Sends email via Flask-Mail for notifications and password reset |

---

## Model Relationships

```
Company (1) ──────────────── (N) User
Company (1) ──────────────── (N) Ticket

User (1, customer) ──────── (N) Ticket [created_tickets]
User (1, technician) ─────── (N) Ticket [assigned_tickets]

Ticket (1) ─────────────────── (N) Message
Ticket (1) ─────────────────── (N) Attachment [ticket-level, message_id=NULL]
Ticket (1) ─────────────────── (N) TicketHoldInterval
Ticket (1) ─────────────────── (N) Notification

Message (1) ──────────────── (N) Attachment [message-level]
Message (N) ──────────────── (1) User [sender]

User (1) ─────────────────── (N) Notification
User (1) ─────────────────── (1) UserPreference

Category (1) ─────────────── (N) Ticket

AuditLog (N) ─────────────── (1) User [actor_id]
```

---

## Blueprint Registration

| Blueprint | Prefix | File |
|---|---|---|
| `auth_bp` | `/auth` | `routes/auth.py` |
| `auth_api_bp` | `/api/auth` | `routes/auth.py` |
| `pages_bp` | *(none)* | `routes/pages.py` |
| `categories_bp` | `/api` | `routes/categories.py` |
| `tickets_bp` | `/api` | `routes/tickets.py` |
| `notifications_bp` | `/api` | `routes/notifications.py` |
| `attachments_bp` | `/api` | `routes/attachments.py` |
| `admin_bp` | `/api/admin` | `routes/admin.py` |
| `manager_bp` | `/api/manager` | `routes/manager.py` |

---

## Key Enums

### UserRole (`app/models/user.py`)
`CUSTOMER` | `TECHNICIAN` | `SERVICE_MANAGER` | `SYSTEM_ADMIN`

### TicketStatus (`app/models/ticket.py`)
`NEW` | `ASSIGNED` | `IN_PROGRESS` | `ON_HOLD` | `PENDING_SIGNOFF` | `CLOSED` | `CANCELED`

### TicketPriority (`app/models/ticket.py`)
`CRITICAL` | `HIGH` | `MEDIUM` | `LOW`

### ResolutionType (`app/models/ticket.py`)
`REMOTE` | `ONSITE`

### OnHoldReason (`app/models/ticket.py`)
`WAITING_CUSTOMER_REPLY` | `WAITING_PARTS` | `SCHEDULING` | `OTHER`

---

## Migration Files

| File | Description |
|---|---|
| `001_init_schema.sql` | Initial schema (core tables) |
| `002_add_avatar.sql` | Add `avatar_url` to users |
| `003_add_phones_json.sql` | Add `phones_json` to users |
| `004_add_service_type.sql` | Add `service_type` to companies |
| `005_update_location_fields.sql` | Update ticket location fields |
| `006_add_company_is_active.sql` | Add `is_active` to companies |
| `008_enhanced_sla_tracking.sql` | SLA tracking fields on tickets |
| `009_add_user_address.sql` | Add `address` to users |
| `010_make_category_nullable.sql` | Make `category_id` nullable |
| `011_add_sla_ab_performance_fields.sql` | SLA performance fields |
| `012_add_user_preferences.sql` | `user_preferences` table |
| `013_add_user_bio.sql` | Add `bio` to users |
| `014_add_user_email_verification.sql` | Email verification fields |

---

## Extension Versions

| Package | Version |
|---|---|
| Flask | 3.1.2 |
| Flask-SQLAlchemy | 3.1.1 |
| Flask-Login | 0.6.3 |
| Flask-SocketIO | (latest) |
| Flask-Mail | 0.10.0 |
| Flask-Migrate | 4.1.0 |
| Flask-WTF | 1.2.2 |
| SQLAlchemy | 2.0.46 |
| PyMySQL | 1.1.2 |
| bcrypt | 5.0.0 |
| Pydantic | 2.12.5 |
| Alembic | 1.18.1 |
| Jinja2 | 3.1.6 |
| Werkzeug | 3.1.5 |
