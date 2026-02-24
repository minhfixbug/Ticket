# SYSTEM ARCHITECTURE
## Service Ticket System

> **Version:** 1.0 | **Updated:** 2026-02-23 | **Stack:** Python/Flask + MySQL + Docker

---

## 1. Infrastructure & Deployment

### Docker Services

| Service | Container | Image | Port | Role |
|---|---|---|---|---|
| flask-app | ticket-flask-app | python:3.12-slim (custom) | 8000 | Application server (Gunicorn + eventlet) |
| mysql-db | ticket-mysql | mysql:8.0 | 3306 | Primary database |
| redis | ticket-redis | redis:7-alpine | 6379 | SocketIO message queue |
| nginx | ticket-nginx | nginx:alpine | 80/443 | Reverse proxy + SSL termination |

### Network & Volumes

```
ticket-network (bridge)
  ├── flask-app
  ├── mysql-db
  ├── redis
  └── nginx

Volumes:
  mysql_data     → /var/lib/mysql
  redis_data     → /data
  uploads_data   → /app/app/static/uploads
  certbot_data   → /etc/letsencrypt
  certbot_www    → /var/www/certbot
```

### Deployment Architecture

```
Internet
  └── Cloudflare Tunnel (optional)
        └── nginx:80/443 (SSL termination)
              └── flask-app:8000 (Gunicorn, 4 workers)
                    ├── mysql-db:3306
                    └── redis:6379
```

---

## 2. Page Structure

### Server-Rendered Routes (Jinja2 Templates)

| Route | Template | Access Control |
|---|---|---|
| `/` | Redirect to role dashboard | Public (redirects) |
| `/login` | `auth/login.html` | Public |
| `/register` | `auth/register.html` | Public |
| `/dashboard` | Redirect by role | Authenticated |
| `/customer/dashboard` | `customer/dashboard.html` | CUSTOMER |
| `/customer/tickets/<id>` | `customer/ticket_detail.html` | CUSTOMER |
| `/customer/profile` | `customer/profile.html` | CUSTOMER |
| `/customer/settings` | `customer/settings.html` | CUSTOMER |
| `/technician/dashboard` | `technician/dashboard.html` | TECHNICIAN |
| `/technician/tickets/<id>` | `technician/ticket_detail.html` | TECHNICIAN |
| `/technician/profile` | `technician/profile.html` | TECHNICIAN |
| `/technician/settings` | `technician/settings.html` | TECHNICIAN |
| `/manager/dashboard` | `manager/dashboard.html` | SERVICE_MANAGER, SYSTEM_ADMIN |
| `/manager/tickets` | `manager/all_tickets.html` | SERVICE_MANAGER, SYSTEM_ADMIN |
| `/manager/profile` | `manager/profile.html` | SERVICE_MANAGER, SYSTEM_ADMIN |
| `/manager/settings` | `manager/settings.html` | SERVICE_MANAGER, SYSTEM_ADMIN |
| `/admin/dashboard` | `admin/dashboard.html` | SYSTEM_ADMIN |
| `/admin/profile` | `admin/profile.html` | SYSTEM_ADMIN |
| `/admin/settings` | `admin/settings.html` | SYSTEM_ADMIN |
| `/auth/forgot-password` | `auth/forgot_password.html` | Public |
| `/auth/reset-password` | `auth/reset_password.html` | Public |
| `/health` | JSON response | Public |
| `/db-health` | JSON response | Public |

---

## 3. Environment Variables

| Variable | Default | Description |
|---|---|---|
| `FLASK_ENV` | `development` | Environment mode |
| `SECRET_KEY` | *(required)* | Flask session secret |
| `APP_ENV` | `dev` | App environment flag (`dev`/`prod`) |
| `APP_URL` | `https://ticket.oanhhong.xyz` | Base URL for email links |
| `APP_TIMEZONE` | `US/Eastern` | App timezone |
| `DATABASE_URL` | *(constructed)* | Full SQLAlchemy URI |
| `DB_HOST` | `127.0.0.1` | MySQL host |
| `DB_PORT` | `3636` | MySQL port |
| `DB_NAME` | `ticket_system` | MySQL database name |
| `DB_USER` | `ticket_app` | MySQL user |
| `DB_PASSWORD` | *(required)* | MySQL password |
| `MYSQL_ROOT_PASSWORD` | *(required in Docker)* | MySQL root password |
| `MYSQL_DATABASE` | `ticket_db` | MySQL database (Docker) |
| `MYSQL_USER` | `ticket_user` | MySQL user (Docker) |
| `MYSQL_PASSWORD` | *(required in Docker)* | MySQL user password |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `MAIL_SERVER` | `smtp.gmail.com` | SMTP server |
| `MAIL_PORT` | `587` | SMTP port |
| `MAIL_USE_TLS` | `true` | SMTP TLS |
| `MAIL_USERNAME` | *(required)* | SMTP username |
| `MAIL_PASSWORD` | *(required)* | SMTP password |
| `MAIL_DEFAULT_SENDER` | *(required)* | From address |
| `BOSS_EMAIL` | *(optional)* | Registration notification recipient |

---

## 4. Authentication & Authorization

### Session-Based Auth Flow

```
1. POST /api/auth/login  {email, password}
2. Server: bcrypt.checkpw(password, stored_hash)
3. Flask-Login: login_user(user, remember=False)
4. Session cookie set (HttpOnly, SameSite=Lax, Secure in prod)
5. Subsequent requests: @login_required decorator validates session
6. Session timeout: configurable via SystemSetting (default 30 min)
7. POST /api/auth/logout → logout_user() + session.clear()
```

### RBAC (Role-Based Access Control)

| Role | Key | Permissions |
|---|---|---|
| Customer | `customer` | Create tickets, view own tickets, send messages, upload attachments, sign-off |
| Technician | `technician` | View assigned/unassigned pool, claim tickets, update status, send messages |
| Service Manager | `service_manager` | All ticket operations, assign technicians, override priority, set deadlines, view all tickets |
| System Admin | `system_admin` | Full access: CRUD companies/users/categories, system settings, audit logs, all manager capabilities |

### Session Security

| Setting | Value |
|---|---|
| `SESSION_COOKIE_HTTPONLY` | `True` |
| `SESSION_COOKIE_SAMESITE` | `Lax` |
| `SESSION_COOKIE_SECURE` | `True` (production), `False` (dev) |
| Inactivity timeout | 5–10080 min (configurable) |
| Proxy support | ProxyFix (Cloudflare X-Forwarded-* headers) |

---

## 5. API Routes

### Auth Blueprint (`/api/auth/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/auth/login` | Email + password login | Public |
| POST | `/api/auth/logout` | End session | Authenticated |
| GET | `/api/auth/me` | Get current user profile | Authenticated |
| PUT | `/api/auth/profile` | Update profile (name, phone, bio, address) | Authenticated |
| PUT | `/api/auth/password` | Change password | Authenticated |
| POST | `/api/auth/avatar` | Upload profile avatar | Authenticated |
| DELETE | `/api/auth/avatar` | Delete profile avatar | Authenticated |
| POST | `/api/auth/register` | Customer self-registration + company creation | Public |
| POST | `/api/auth/forgot-password` | Request password reset token | Public |
| POST | `/api/auth/reset-password` | Reset password with token | Public |

### Tickets Blueprint (`/api/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/tickets` | List tickets (role-filtered, paginated) | Authenticated |
| POST | `/api/tickets` | Create new ticket | CUSTOMER |
| GET | `/api/tickets/<id>` | Get ticket detail + timeline | Authenticated |
| PUT | `/api/tickets/<id>` | Update ticket (role-based actions) | Authenticated |
| PUT | `/api/tickets/<id>/claim` | Claim unassigned ticket (first-claim-wins) | TECHNICIAN |
| PUT | `/api/tickets/<id>/cancel` | Cancel ticket | CUSTOMER (new only), MANAGER, ADMIN |
| PUT | `/api/tickets/<id>/signoff` | Customer sign-off (confirm resolution) | CUSTOMER |
| GET | `/api/tickets/<id>/messages` | List ticket messages | Authenticated |
| POST | `/api/tickets/<id>/messages` | Post new message | Authenticated |
| GET | `/api/tickets/<id>/report` | Download service report PDF | Authenticated |
| GET | `/api/tickets/available` | List unassigned tickets (pool) | TECHNICIAN |

### Admin Blueprint (`/api/admin/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/admin/stats` | System-wide dashboard statistics | SYSTEM_ADMIN |
| GET | `/api/admin/users` | List all users (paginated, filterable) | SYSTEM_ADMIN |
| POST | `/api/admin/users` | Create user (any role) | SYSTEM_ADMIN |
| GET | `/api/admin/users/<id>` | Get user detail | SYSTEM_ADMIN |
| PUT | `/api/admin/users/<id>` | Update user | SYSTEM_ADMIN |
| DELETE | `/api/admin/users/<id>` | Deactivate user (soft delete) | SYSTEM_ADMIN |
| PUT | `/api/admin/users/<id>/activate` | Activate user | SYSTEM_ADMIN |
| GET | `/api/admin/companies` | List companies (paginated, searchable) | SYSTEM_ADMIN |
| POST | `/api/admin/companies` | Create company | SYSTEM_ADMIN |
| GET | `/api/admin/companies/<id>` | Get company detail with stats | SYSTEM_ADMIN |
| PUT | `/api/admin/companies/<id>` | Update company | SYSTEM_ADMIN |
| PUT | `/api/admin/companies/<id>/status` | Suspend/activate company | SYSTEM_ADMIN |
| GET | `/api/admin/categories` | List all categories | SYSTEM_ADMIN |
| POST | `/api/admin/categories` | Create category | SYSTEM_ADMIN |
| PUT | `/api/admin/categories/<id>` | Update category | SYSTEM_ADMIN |
| DELETE | `/api/admin/categories/<id>` | Delete category | SYSTEM_ADMIN |
| GET | `/api/admin/audit-logs` | List audit logs | SYSTEM_ADMIN |
| GET | `/api/admin/settings` | Get system settings | SYSTEM_ADMIN |
| PUT | `/api/admin/settings` | Update system settings | SYSTEM_ADMIN |
| GET | `/api/admin/tickets/all` | List all tickets (admin view) | SYSTEM_ADMIN |

### Manager Blueprint (`/api/manager/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/manager/stats` | Dashboard stats (SLA metrics, team efficiency) | MANAGER, ADMIN |
| POST | `/api/manager/tickets` | Create ticket for any company | MANAGER, ADMIN |
| GET | `/api/manager/tickets/all` | List all tickets (filterable, sortable, SLA data) | MANAGER, ADMIN |
| GET | `/api/manager/tickets/unassigned` | List unassigned tickets | MANAGER, ADMIN |
| PUT | `/api/manager/tickets/<id>/priority` | Override ticket priority | MANAGER, ADMIN |
| PUT | `/api/manager/tickets/<id>/assign` | Assign ticket to technician | MANAGER, ADMIN |
| GET | `/api/manager/companies/active` | List active companies (dropdown) | MANAGER, ADMIN |
| GET | `/api/manager/team` | List technicians with stats | MANAGER, ADMIN |
| GET | `/api/manager/team/<id>` | Get technician detail | MANAGER, ADMIN |
| GET | `/api/manager/team/<id>/tickets` | List technician's tickets | MANAGER, ADMIN |
| GET | `/api/manager/recent-activity` | Recent ticket activities | MANAGER, ADMIN |
| GET | `/api/manager/chart-data` | Dashboard chart data | MANAGER, ADMIN |

### Notifications Blueprint (`/api/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/notifications/notifications` | List user notifications (paginated) | Authenticated |
| PUT | `/api/notifications/notifications/read-all` | Mark all notifications as read | Authenticated |
| PUT | `/api/notifications/notifications/<id>/read` | Mark one notification as read | Authenticated |
| GET | `/api/notifications/notifications/count` | Get unread notification count | Authenticated |
| DELETE | `/api/notifications/notifications/<id>` | Delete notification | Authenticated |

### Attachments Blueprint (`/api/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/attachments/attachments` | Upload file attachment | Authenticated |
| GET | `/api/attachments/attachments/<id>/download` | Download attachment | Authenticated |
| GET | `/api/attachments/tickets/<id>/attachments` | List ticket attachments | Authenticated |

### Categories Blueprint (`/api/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/categories` | List active categories | Authenticated |

---

## 6. Business Logic Flows

### Ticket Lifecycle

| Status | Triggered By | Action |
|---|---|---|
| `new` | CUSTOMER creates ticket | Initial state; auto-calculates SLA deadlines |
| `assigned` | TECHNICIAN claims ticket | First-claim-wins atomic DB update; SLA timer starts |
| `in_progress` | TECHNICIAN starts work | Work begins; `sla_started_at` recorded |
| `on_hold` | TECHNICIAN pauses work | `TicketHoldInterval` record created; hold time excluded from SLA |
| `in_progress` (resume) | TECHNICIAN resumes | `TicketHoldInterval` closed; `hold_excluded_seconds` updated |
| `pending_signoff` | TECHNICIAN completes | `pending_signoff_at` recorded; `effective_resolution_seconds` calculated |
| `closed` | CUSTOMER confirms | `customer_confirmed_at` set; SLA result finalized |
| `canceled` | CUSTOMER (new only) or MANAGER/ADMIN | Requires cancellation reason |

### Ticket ID Generation

```
Format: TKT-{COMPANY_CODE}-{SEQUENCE:03d}
Example: TKT-GOOGLE-001

company.ticket_sequence auto-increments per ticket created
```

### SLA Calculation

| Priority | Response SLA | Resolution SLA |
|---|---|---|
| `critical` | 1 hour | 4 hours |
| `high` | 2 hours | 24 hours |
| `medium` | 4 hours | 48 hours |
| `low` | 8 hours | 72 hours |

SLA deadlines are set at ticket creation (`response_due_at`, `resolution_due_at`).
`deadline_source` records whether deadline was set by priority or manually by manager.

### Hold Time Tracking

```
ON_HOLD entry  → TicketHoldInterval(ticket_id, started_at=now)
Resume/Close   → interval.ended_at = now
                 hold_excluded_seconds += (ended_at - started_at).seconds
Effective time = (pending_signoff_at - sla_started_at) - hold_excluded_seconds
```

### First-Claim-Wins Algorithm

```
1. TECHNICIAN calls PUT /api/tickets/<id>/claim
2. DB atomic UPDATE WHERE status='new' AND assigned_to IS NULL
3. If rows_affected=0 → ticket already claimed → return 409 Conflict
4. If rows_affected=1 → claim successful → broadcast to all clients
```

---

## 7. WebSocket Events

### Flask-SocketIO Rooms

| Room | Members | Purpose |
|---|---|---|
| `user_{id}` | Single user | Personal notifications |
| `company_{id}` | Company users | Company-wide updates |
| `ticket_{id}` | Ticket participants | Real-time ticket chat |
| `role_{role}` | Role members | Role-based broadcasts |

### Client Events (Incoming)

| Event | Description |
|---|---|
| `connect` | Auto-join personal room, company room, role rooms |
| `disconnect` | Leave all rooms |
| `join_ticket` | Join ticket room for real-time messaging |
| `leave_ticket` | Leave ticket room |

### Server Broadcast Functions

| Function | Target | Payload |
|---|---|---|
| `broadcast_message` | `ticket_{id}` | New chat message data |
| `broadcast_notification` | `user_{id}` | Notification data |
| `broadcast_ticket_update` | `ticket_{id}` | Ticket field changes |
| `broadcast_dashboard_refresh` | `user_{id}` | Trigger dashboard reload |
| `broadcast_to_customer` | `user_{customer_id}` | Customer-specific events |
| Status change | Company room | Ticket status updated |
| Dashboard stats | Role rooms | Aggregate metric changes |

---

## 8. Error Handling & Security

### HTTP Status Codes

| Code | Meaning | When Used |
|---|---|---|
| 200 | OK | Successful GET/PUT |
| 201 | Created | Successful POST (resource created) |
| 400 | Bad Request | Validation failure, missing fields |
| 401 | Unauthorized | Not authenticated (session missing/expired) |
| 403 | Forbidden | Authenticated but insufficient role |
| 404 | Not Found | Resource does not exist |
| 409 | Conflict | Race condition (ticket already claimed) |
| 500 | Internal Server Error | Unhandled exception |

### API Response Format

```json
// Success
{"key": "value", ...}

// Error
{"error": "Human-readable message"}

// List with pagination
{
  "items": [...],
  "total": 100,
  "page": 1,
  "per_page": 20
}
```

### Security Controls

| Control | Implementation |
|---|---|
| Password hashing | bcrypt (auto-salt, 12 rounds) |
| Session cookies | HttpOnly, SameSite=Lax, Secure (prod) |
| SQL injection | SQLAlchemy ORM (parameterized queries) |
| XSS | Jinja2 auto-escaping |
| CSRF | Flask-WTF tokens on forms |
| File uploads | Type whitelist + size limits |
| Unique filenames | `{uuid}_{timestamp}.{ext}` (prevent overwrites) |
| RBAC enforcement | Per-endpoint role checks |
| Tenant isolation | All queries filtered by `company_id` |
| Proxy trust | ProxyFix for Cloudflare X-Forwarded headers |
| Session timeout | Inactivity-based logout (configurable) |
| Email validation | Strict TLD whitelist (60+ valid TLDs) |
