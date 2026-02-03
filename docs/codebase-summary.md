# Tổng Quan Codebase

## Cấu Trúc Thư Mục

```
D:\ticket\
├── app/                          # Flask application package
│   ├── __init__.py              # Application factory + extensions init
│   ├── models/                  # SQLAlchemy models (data layer)
│   │   ├── __init__.py
│   │   ├── user.py             # User model + UserRole enum
│   │   ├── company.py          # Company model (multi-tenant)
│   │   ├── ticket.py           # Ticket model + enums (status, priority)
│   │   ├── category.py         # Category model
│   │   ├── message.py          # Message model (ticket chat)
│   │   ├── attachment.py       # Attachment model (file uploads)
│   │   ├── notification.py     # Notification model
│   │   └── audit_log.py        # AuditLog model (activity tracking)
│   ├── routes/                  # Blueprint routes (controller layer)
│   │   ├── __init__.py
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── pages.py            # HTML view routes
│   │   ├── tickets.py          # Ticket CRUD + messages
│   │   ├── categories.py       # Category management
│   │   ├── notifications.py    # Notification endpoints
│   │   ├── attachments.py      # File upload/download
│   │   ├── socket_events.py    # WebSocket event handlers
│   │   ├── admin.py            # Admin dashboard + user management
│   │   └── manager.py          # Manager dashboard + reports
│   ├── services/                # Business logic layer
│   │   ├── __init__.py
│   │   └── report_service.py   # PDF report generation
│   ├── templates/               # Jinja2 HTML templates
│   │   ├── base.html           # Base layout template
│   │   ├── auth/               # Login, register pages
│   │   │   ├── login.html
│   │   │   └── register.html
│   │   ├── customer/           # Customer portal templates
│   │   │   ├── dashboard.html
│   │   │   ├── tickets.html
│   │   │   ├── ticket_detail.html
│   │   │   ├── profile.html
│   │   │   └── settings.html
│   │   ├── technician/         # Technician portal templates
│   │   │   ├── dashboard.html
│   │   │   └── ticket_detail.html
│   │   ├── manager/            # Manager portal templates
│   │   │   └── dashboard.html
│   │   └── admin/              # Admin portal templates
│   │       └── dashboard.html
│   └── static/                  # Static assets
│       ├── css/
│       ├── js/
│       ├── images/
│       └── uploads/            # User-uploaded files
│           └── avatars/
├── migrations/                  # SQL migration scripts
│   ├── 001_init_schema.sql     # Initial database schema
│   ├── 002_add_avatar.sql
│   ├── 003_add_phones_json.sql
│   ├── 004_add_service_type.sql
│   ├── 005_update_location_fields.sql
│   └── 006_add_company_is_active.sql
├── frontend/prototypes/         # HTML/CSS prototypes
│   └── portals/                # Static HTML mockups
├── docs/                        # Documentation
├── db/                          # Database documentation
├── sop/                         # Standard Operating Procedures
├── plans/                       # Implementation plans
├── config.py                    # Flask configuration
├── run.py                       # Application entry point
├── requirements.txt             # Python dependencies
└── .env                         # Environment variables

```

## Entry Points

### 1. Application Start
**File**: `run.py`
- Import `create_app()` và `socketio` từ `app/__init__.py`
- Khởi tạo Flask app
- Chạy SocketIO server trên port 4444 (dev)
- Host: `0.0.0.0` (accessible từ network)
- Debug mode: True (dev only)
- Reloader: False (tránh conflict với eventlet)

### 2. Application Factory
**File**: `app/__init__.py`
- Function `create_app()` tạo Flask app instance
- Initialize extensions: SQLAlchemy, Flask-Login, Flask-Migrate, Flask-SocketIO
- Register blueprints (auth, pages, tickets, categories, notifications, attachments, admin, manager)
- Configure session security (HttpOnly, SameSite, Secure)
- Setup user loader callback cho Flask-Login
- Health check endpoints: `/health`, `/db-health`

## Core Modules

### Models Layer (app/models/)

#### 1. User Model (`user.py`)
**Class**: `User(UserMixin, db.Model)`
**Table**: `users`
**Chức năng**:
- User authentication + authorization
- 4 roles: customer, technician, service_manager, system_admin
- Bcrypt password hashing + verification
- Multi-phone support (JSON array)
- Avatar upload support
- Flask-Login integration (UserMixin)

**Key Methods**:
- `verify_password(password)`: Verify bcrypt hash
- `hash_password(password)`: Generate bcrypt hash (static)
- `to_dict()`: Serialize to JSON (exclude password_hash)

**Relationships**:
- `company`: Many-to-one (NULL cho system_admin)
- `created_tickets`: One-to-many (customer role)
- `assigned_tickets`: One-to-many (technician role)

#### 2. Company Model (`company.py`)
**Class**: `Company(db.Model)`
**Table**: `companies`
**Chức năng**:
- Multi-tenant boundary
- Service type: software/hardware
- Soft delete via `is_active` flag

**Relationships**:
- `users`: One-to-many
- `tickets`: One-to-many

#### 3. Ticket Model (`ticket.py`)
**Class**: `Ticket(db.Model)`
**Table**: `tickets`
**Chức năng**:
- Core entity cho service requests
- Status workflow: new → assigned → in_progress → on_hold → pending_signoff → closed/canceled
- Priority levels: critical, high, medium, low
- SLA tracking: response_due_at, resolution_due_at
- On-hold reasons: WAITING_CUSTOMER_REPLY, WAITING_PARTS, SCHEDULING, OTHER
- Resolution types: remote, onsite

**Enums**:
- `TicketStatus`: 7 states
- `TicketPriority`: 4 levels
- `ResolutionType`: 2 types
- `OnHoldReason`: 4 reasons

**Key Methods**:
- `to_dict(include_relations)`: Full serialization
- `to_preview_dict()`: Limited fields (unassigned pool)

**Relationships**:
- `company`: Many-to-one
- `customer`: Many-to-one (User)
- `technician`: Many-to-one (User, nullable)
- `category`: Many-to-one
- `messages`: One-to-many
- `attachments`: One-to-many (ticket-level only)

#### 4. Message Model (`message.py`)
**Class**: `Message(db.Model)`
**Table**: `messages`
**Chức năng**:
- Conversation thread per ticket
- All messages visible to customer + technician (no internal notes)

**Relationships**:
- `ticket`: Many-to-one
- `sender`: Many-to-one (User)
- `attachments`: One-to-many

#### 5. Attachment Model (`attachment.py`)
**Class**: `Attachment(db.Model)`
**Table**: `attachments`
**Chức năng**:
- File uploads (photos, signatures, documents)
- Attachment types: problem_photo, fixed_photo, signature, other
- Two modes: ticket-level (message_id NULL) hoặc inline with message

**Relationships**:
- `ticket`: Many-to-one
- `message`: Many-to-one (nullable)
- `uploader`: Many-to-one (User)

#### 6. Notification Model (`notification.py`)
**Class**: `Notification(db.Model)`
**Table**: `notifications`
**Chức năng**:
- In-app notifications
- Types: ticket_created, ticket_assigned, status_changed, message_received, ticket_closed, priority_changed, ticket_canceled, pending_signoff
- Read/unread tracking

#### 7. AuditLog Model (`audit_log.py`)
**Class**: `AuditLog(db.Model)`
**Table**: `audit_logs`
**Chức năng**:
- Activity tracking (ticket workflow + admin actions)
- Visibility: public (customer-visible timeline) vs admin (security events)
- JSON storage: old_values, new_values
- Action format: `resource.action` (e.g., ticket.created, user.deleted)

#### 8. Category Model (`category.py`)
**Class**: `Category(db.Model)`
**Table**: `categories`
**Chức năng**:
- Problem type classification
- Default priority per category
- Sort order support
- Soft delete via `is_active`

### Routes Layer (app/routes/)

#### 1. Authentication Routes (`auth.py`)
**Blueprint**: `auth_bp` (prefix: `/auth`)
**Endpoints**:
- `POST /auth/login`: Email/password authentication
- `POST /auth/logout`: End session (API)
- `GET /auth/logout`: End session + redirect
- `GET /auth/me`: Current user profile
- `PUT /auth/profile`: Update profile (name, phone, password)
- `POST /auth/avatar`: Upload avatar image
- `DELETE /auth/avatar`: Delete avatar
- `POST /auth/register`: Customer self-registration + company creation

**Security Features**:
- Email validation: Strict TLD whitelist (60+ valid TLDs)
- Password strength: Min 8 characters
- Generic error messages (prevent user enumeration)
- Bcrypt hashing (12 rounds salt)
- Session management: Flask-Login

#### 2. Page Routes (`pages.py`)
**Blueprint**: `pages_bp` (no prefix)
**Endpoints**:
- `GET /`: Home (redirect to role-based dashboard)
- `GET /login`: Login page
- `GET /register`: Registration page
- `GET /dashboard`: Customer dashboard
- `GET /tickets`: My tickets list
- `GET /tickets/{id}`: Ticket detail
- `GET /profile`: User profile
- `GET /settings`: User settings
- `GET /technician`: Technician dashboard
- `GET /technician/tickets/{id}`: Technician ticket detail
- `GET /admin`: Admin dashboard
- `GET /manager`: Manager dashboard

**Role-based Routing**:
- Helper: `get_dashboard_url()` redirects based on user role
- RBAC checks: Redirect unauthorized users

#### 3. Ticket Routes (`tickets.py`)
**Blueprint**: `tickets_bp` (prefix: `/api`)
**Endpoints**:
- `GET /api/tickets/available`: List unassigned tickets (technician pool)
- `GET /api/tickets`: List tickets (role-filtered, paginated)
- `GET /api/tickets/{id}`: Ticket detail + timeline
- `POST /api/tickets`: Create ticket (customer only)
- `PUT /api/tickets/{id}`: Update ticket (role-based actions)
- `PUT /api/tickets/{id}/claim`: Claim ticket (first-claim-wins)
- `PUT /api/tickets/{id}/cancel`: Cancel ticket
- `PUT /api/tickets/{id}/signoff`: Customer sign-off
- `GET /api/tickets/{id}/messages`: List messages
- `POST /api/tickets/{id}/messages`: Add message
- `GET /api/tickets/{id}/report`: Download service report PDF

**Key Functions**:
- `calculate_due_dates(priority)`: SLA calculation
- `create_notification()`: Notification helper
- `create_audit_log()`: Audit trail helper

**Actions by Role**:
- Customer: create, cancel (new only), sign-off
- Technician: claim, start, hold, complete, release
- Manager/Admin: assign, reassign, force close, cancel with reason

#### 4. Notification Routes (`notifications.py`)
**Blueprint**: `notifications_bp` (prefix: `/api`)
**Endpoints**:
- `GET /api/notifications`: List user notifications (paginated)
- `PUT /api/notifications/{id}/read`: Mark as read
- `PUT /api/notifications/read-all`: Mark all as read

#### 5. Category Routes (`categories.py`)
**Blueprint**: `categories_bp` (prefix: `/api`)
**Endpoints**:
- `GET /api/categories`: List active categories

#### 6. Attachment Routes (`attachments.py`)
**Blueprint**: `attachments_bp` (prefix: `/api`)
**Endpoints**:
- `POST /api/attachments/upload`: Upload file (ticket-level or message-level)
- `GET /api/attachments/{id}`: Download file (authenticated)

**Security**:
- File type validation
- File size limits
- Authenticated access only
- Secure file storage (internal paths, not public URLs)

#### 7. Socket Events (`socket_events.py`)
**Module**: WebSocket event handlers (Flask-SocketIO)
**Events**:
- `connect`: Client connection (join user room)
- `disconnect`: Client disconnection
- `join_ticket`: Join ticket room (for real-time chat)
- `leave_ticket`: Leave ticket room
- `send_message`: Send chat message (real-time broadcast)

**Broadcast Functions**:
- `broadcast_message(ticket_id, message_data)`: Broadcast to ticket room
- `broadcast_notification(user_id, notification_data)`: Send to user room
- `broadcast_ticket_update(ticket_id, update_data)`: Broadcast ticket changes
- `broadcast_dashboard_refresh(user_id)`: Trigger dashboard refresh
- `broadcast_to_customer(customer_id, data)`: Send to customer

**Real-time Features**:
- Ticket chat (instant messaging)
- Notification push (badge updates)
- Dashboard auto-refresh (ticket status changes)
- Ticket claim alerts (available pool updates)

#### 8. Admin Routes (`admin.py`)
**Blueprint**: `admin_bp` (prefix: `/api/admin`)
**Endpoints**:
- `GET /api/admin/stats`: System-wide statistics
- `GET /api/admin/users`: List all users (paginated, filterable)
- `POST /api/admin/users`: Create user (any role)
- `PUT /api/admin/users/{id}`: Update user
- `DELETE /api/admin/users/{id}`: Soft delete user
- `GET /api/admin/companies`: List companies
- `PUT /api/admin/companies/{id}/suspend`: Suspend company
- `PUT /api/admin/companies/{id}/activate`: Activate company

**RBAC**: system_admin only

#### 9. Manager Routes (`manager.py`)
**Blueprint**: `manager_bp` (prefix: `/api/manager`)
**Endpoints**:
- `GET /api/manager/stats`: Company statistics
- `GET /api/manager/technicians`: List technicians (company-scoped)
- `GET /api/manager/reports/tickets`: Ticket report (date range)

**RBAC**: service_manager, system_admin

### Services Layer (app/services/)

#### 1. Report Service (`report_service.py`)
**Module**: PDF generation service
**Functions**:
- `generate_service_report(ticket, messages, audit_logs)`: Generate PDF report
- Uses ReportLab library (assumido, chưa verify trong dependencies)

**Report Content**:
- Ticket information (ID, subject, customer, technician, dates)
- Timeline (audit logs)
- Messages (conversation thread)
- Work summary
- Signature section (placeholder)

## Database Schema Summary

### Tables (9 core tables)
1. `companies` - Multi-tenant boundary
2. `users` - All roles (customer, technician, service_manager, system_admin)
3. `categories` - Problem types
4. `tickets` - Service requests
5. `messages` - Ticket conversation
6. `attachments` - File uploads
7. `notifications` - In-app alerts
8. `audit_logs` - Activity tracking
9. `system_settings` - Global config (JSON storage)

### Indexes
- `company_id`: Tenant isolation queries
- `status`: Ticket filtering
- `priority`: Ticket sorting
- `created_at DESC`: Recent-first ordering
- Composite: `(company_id, status, priority, created_at)` for unassigned pool

### Foreign Keys
- ON DELETE RESTRICT: Preserve data integrity (companies, users, categories)
- ON DELETE CASCADE: Clean up dependent data (messages, attachments)
- ON DELETE SET NULL: Optional relationships (assigned_to, ticket_id in notifications)

## Dependency Graph

### Import Patterns

**Models**:
```python
from app import db  # SQLAlchemy instance
from app.models.user import User, UserRole
from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.models.company import Company
# etc.
```

**Routes**:
```python
from flask import Blueprint, jsonify, request, render_template
from flask_login import current_user, login_required
from app import db
from app.models.* import *
from app.routes.socket_events import broadcast_*
```

**Services**:
```python
from app.models.* import *
# External libs: reportlab, etc.
```

### Extension Dependencies
- Flask 3.1.2: Core framework
- SQLAlchemy 2.0.46: ORM
- Flask-Login 0.6.3: Session management
- Flask-SocketIO: WebSocket (eventlet async mode)
- PyMySQL 1.1.2: MySQL driver
- bcrypt 5.0.0: Password hashing
- Jinja2 3.1.6: Template engine

## File Size Analysis

### Python Files (~22 files)
- `app/routes/tickets.py`: ~1,223 lines (largest file - consider splitting)
- `app/routes/auth.py`: ~502 lines
- `app/models/ticket.py`: ~213 lines
- `app/routes/admin.py`: ~300+ lines (estimated)
- `app/routes/manager.py`: ~200+ lines (estimated)
- Other files: <200 lines each

### Templates (~12 files)
- HTML templates range from 100-800 lines
- Base template: ~200 lines
- Dashboard templates: 300-600 lines each
- Detail templates: 400-800 lines

### Migrations (~7 files)
- SQL migration scripts: 50-250 lines each
- Total: ~341 lines

## Code Quality Observations

### Strengths
- Clear module separation (models, routes, services)
- Comprehensive docstrings (Google style)
- Type hints (Python 3.10+)
- Enum usage (status, priority, role)
- Factory pattern (app creation)
- Blueprint organization (modular routes)
- Security features (bcrypt, RBAC, input validation)

### Areas for Improvement
- `tickets.py` too large (1,223 lines) - consider splitting by resource
- No automated tests (need pytest suite)
- No logging configuration (debug only)
- No rate limiting
- No request/response validation schema (consider Pydantic or marshmallow)
- Hardcoded constants (SLA hours, file size limits) - move to config
- No caching layer (Redis for sessions, query results)

## Configuration Management

### Environment Variables (.env)
```bash
APP_ENV=dev|prod
SECRET_KEY=<random-secret>
DB_HOST=127.0.0.1
DB_PORT=3636
DB_NAME=ticket_system
DB_USER=ticket_app
DB_PASSWORD=<password>
```

### Config Class (`config.py`)
- Load from .env using python-dotenv
- Build SQLAlchemy URI with URL encoding
- Session cookie security settings
- Environment-specific configs (dev vs prod)

## Static Assets

### Directory Structure
```
app/static/
├── css/                # Stylesheets (Bootstrap, custom)
├── js/                 # JavaScript files (jQuery, custom)
├── images/             # Static images (logos, icons)
└── uploads/            # User-generated content
    └── avatars/        # User profile pictures
```

### Upload Handling
- Max file size: 5MB (avatars)
- Allowed formats: jpg, jpeg, png, gif, webp
- Unique filenames: `{user_id}_{uuid}.{ext}`
- Authenticated access only (no direct public URLs)

## Frontend Architecture

### Template Inheritance
```
base.html (root layout)
├── auth/login.html
├── auth/register.html
├── customer/dashboard.html
├── customer/ticket_detail.html
├── technician/dashboard.html
├── technician/ticket_detail.html
├── manager/dashboard.html
└── admin/dashboard.html
```

### JavaScript Libraries (assumed from templates)
- jQuery (AJAX, DOM manipulation)
- Bootstrap (UI framework)
- Socket.IO client (WebSocket connection)
- Custom scripts (dashboard.js, ticket_detail.js)

### Real-time Updates
- WebSocket connection on page load
- Auto-refresh on events: ticket_created, ticket_updated, message_received
- Notification badge updates
- Toast notifications

## Database Migrations

### Migration Strategy
- Manual SQL scripts (không dùng Alembic)
- Sequential numbering: 001, 002, 003...
- Idempotent migrations (IF NOT EXISTS checks)
- Rollback scripts (separate files hoặc comments)

### Migration Files
1. `001_init_schema.sql`: Initial schema (9 tables)
2. `002_add_avatar.sql`: Add avatar_url to users
3. `003_add_phones_json.sql`: Add phones_json to users
4. `004_add_service_type.sql`: Add service_type to companies
5. `005_update_location_fields.sql`: Update ticket location fields
6. `006_add_company_is_active.sql`: Add is_active to companies

## Key Algorithms & Business Logic

### SLA Calculation
**Function**: `calculate_due_dates(priority)`
**Location**: `app/routes/tickets.py`
**Logic**:
- Response SLA: Critical=1h, High=2h, Medium=4h, Low=8h
- Resolution SLA: Critical=4h, High=24h, Medium=48h, Low=72h
- Return tuple: (response_due_at, resolution_due_at)

### Ticket Workflow State Machine
**States**: new → assigned → in_progress → on_hold → pending_signoff → closed/canceled
**Transitions**:
- new → assigned: Technician claims
- assigned → in_progress: Technician starts work
- in_progress → on_hold: Waiting for customer/parts/scheduling
- on_hold → in_progress: Resume work
- in_progress → pending_signoff: Work complete, request sign-off
- pending_signoff → closed: Customer confirms
- pending_signoff → in_progress: Customer rejects
- any → canceled: Customer (new only) or manager/admin (with reason)

### First-Claim-Wins Algorithm
**Location**: `PUT /api/tickets/{id}/claim`
**Logic**:
1. Check ticket status = NEW
2. Check assigned_to IS NULL
3. Atomic update: assigned_to = current_user.id, status = ASSIGNED
4. Database transaction ensures race condition safety
5. Broadcast to all clients (ticket no longer available)

### RBAC (Role-Based Access Control)
**Roles**: customer, technician, service_manager, system_admin
**Enforcement**:
- Decorator: `@login_required` (Flask-Login)
- Manual checks: `if current_user.role != UserRole.CUSTOMER: return 403`
- Tenant isolation: Filter by `company_id`
- Endpoint-level authorization (different actions per role)

## Testing Strategy (Currently Missing)

### Recommended Test Structure
```
tests/
├── unit/                   # Unit tests (models, utilities)
│   ├── test_user_model.py
│   ├── test_ticket_model.py
│   └── test_sla_calculation.py
├── integration/            # Integration tests (routes, database)
│   ├── test_auth_routes.py
│   ├── test_ticket_routes.py
│   └── test_websocket.py
└── e2e/                    # End-to-end tests (Selenium)
    ├── test_customer_flow.py
    └── test_technician_flow.py
```

### Test Coverage Goals
- Unit tests: >80% coverage
- Integration tests: All API endpoints
- E2E tests: Critical user flows (create ticket, claim, chat, close)

## Performance Considerations

### Database Query Optimization
- Indexed queries: company_id, status, priority, created_at
- Pagination: Limit 20-100 items per page
- Lazy loading: `lazy='dynamic'` for relationships
- Eager loading: `include_relations=True` when needed

### Caching Opportunities (Not Implemented)
- Session storage: Redis (scalability)
- Query results: Categories, system settings
- Template fragments: Base layout, static content

### WebSocket Scaling
- Current: Single server (eventlet)
- Production: Redis adapter (sticky sessions + multi-server)

## Security Checklist

### Authentication & Authorization
- ✅ Bcrypt password hashing (12 rounds)
- ✅ RBAC enforcement (role-based endpoints)
- ✅ Session security (HttpOnly, SameSite, Secure)
- ✅ Email validation (TLD whitelist)
- ❌ No rate limiting (brute force protection needed)
- ❌ No 2FA support

### Input Validation
- ✅ Email format validation
- ✅ Password strength (min 8 chars)
- ✅ File type validation
- ✅ File size limits
- ❌ No request schema validation (consider Pydantic)

### SQL Injection Protection
- ✅ SQLAlchemy ORM (parameterized queries)
- ✅ No raw SQL in routes (except migrations)

### XSS Protection
- ✅ Jinja2 auto-escaping
- ⚠️ Need to verify user input sanitization in templates

### CSRF Protection
- ⚠️ Need to verify Flask-WTF CSRF tokens in forms

### File Upload Security
- ✅ File type whitelist
- ✅ File size limits
- ✅ Unique filenames (prevent overwrites)
- ❌ No virus scanning
- ❌ No image resizing (large images consume memory)

## Câu Hỏi Chưa Giải Quyết

1. **Testing**: Không có test suite - khi nào bắt đầu viết tests?
2. **PDF Generation**: Library nào được dùng cho `report_service.py`? (ReportLab? WeasyPrint?)
3. **Logging**: Strategy cho production logging (file? Sentry? ELK stack?)
4. **Rate Limiting**: Implement ở đâu (nginx? Flask-Limiter?)
5. **File Storage**: Local disk có đủ không? Khi nào migrate sang S3/CDN?
6. **Session Storage**: Redis có cần thiết cho production không?
7. **WebSocket Scaling**: Khi nào implement Redis adapter cho SocketIO?
8. **Database Backups**: Automated backup strategy?
9. **Monitoring**: Metrics nào cần track? (response time, error rate, queue depth)
10. **Code Splitting**: `tickets.py` (1,223 lines) - split thành tickets_crud.py, tickets_messages.py, tickets_actions.py?
