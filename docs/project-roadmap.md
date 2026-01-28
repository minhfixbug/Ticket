# Project Roadmap - Service Ticket System

> **Reference:** TEAMPL-SOP-033-Service Ticket System
> **Updated:** 2026-01-24 | **Version:** 1.2 (SOP compliance)
> **Tech Stack:** Python/Flask + MySQL 8.0+

---

## Project Overview

Multi-tenant service ticket management system supporting company-based isolation, role-based access control, and full ticket lifecycle management from creation to closure.

**Core Features:**

- Customer self-registration with company creation
- Ticket creation with category-based priority assignment
- Technician claim workflow with first-claim-wins race condition protection
- Status transitions: New → Assigned → In Progress ⇄ On Hold → Pending Sign-Off → Closed (+ Canceled branch)
- In-app notifications (Phase 1) + Email notifications (Phase 2)
- Manager dashboard with metrics and priority override
- System admin panel for cross-company management

---

## Completed Work

### Documentation (100%)

- [x] Database Schema v1.3 - Unified AUDIT_LOG (public + admin events)
- [x] API Specification - All endpoints documented
- [x] Test Cases - Unit, integration, E2E scenarios defined
- [x] Walkthrough - Complete ticket lifecycle documented

### UI Prototypes (100%)

- [x] Login/Register pages (dark theme)
- [x] Customer Portal
- [x] Technician Portal
- [x] Service Manager Portal
- [x] System Admin Portal

### Database Design (100%)

- [x] Schema v1.3 finalized with unified AUDIT_LOG
- [x] Multi-tenant isolation rules defined
- [x] Seed data for categories

---

## Implementation Phases

### Phase 1: Foundation Setup (Est: 8h)

**Status:** Pending
**Priority:** P0 - Blocks all development

**Objectives:**

- Initialize Git repository with proper structure
- Set up Python virtual environment
- Configure MySQL database (port 3636)
- Establish project skeleton

**Deliverables:**

```
ticket/
├── .git/                          # Git repository initialized
├── .env.example                   # Environment template
├── requirements.txt               # Python dependencies
├── config.py                      # Flask configuration
├── run.py                         # Application entry point
└── app/
    ├── __init__.py
    ├── models/
    ├── routes/
    ├── services/
    └── templates/
```

**Tasks:**

1. Initialize Git repo with .gitignore
2. Create Python venv (Python 3.10+)
3. Install dependencies (Flask, Flask-Migrate, pymysql, bcrypt)
4. Create MySQL database on port 3636
5. Set up project folder structure
6. Configure environment variables
7. Create base Flask app factory

**Dependencies:** None
**Blocks:** Phase 2

---

### Phase 2: Backend Core (Est: 16h)

**Status:** Pending
**Priority:** P0 - Core functionality

**Objectives:**

- Implement database models (ORM)
- Create authentication system
- Build RBAC middleware
- Implement audit logging

**Deliverables:**

- 9 Model classes (Company, User, Category, Ticket, Attachment, Message, AuditLog, Notification, SystemSettings)
- Session-based authentication
- Password hashing (bcrypt)
- Role-based access control decorator
- Unified audit logging service

**Key Models:**

```python
app/models/
├── company.py          # Company (service_type, is_active)
├── user.py             # User (role enum: customer|technician|service_manager|system_admin)
├── category.py         # Category (priority_default, sort_order)
├── ticket.py           # Ticket (status enum, priority enum, resolution_type)
├── attachment.py       # Attachment (message_id FK for inline)
├── message.py          # Message (ticket conversation)
├── audit_log.py        # AuditLog (visibility enum: public|admin)
├── notification.py     # Notification (in-app alerts)
└── system_settings.py  # SystemSettings (JSON config)
```

**Dependencies:** Phase 1
**Blocks:** Phase 3

---

### Phase 3: API Implementation (Est: 24h)

**Status:** Pending
**Priority:** P1 - Business logic

**Objectives:**

- Implement all REST endpoints
- Add request validation
- Handle error responses
- Implement tenant isolation filters

**API Modules:**

```
app/routes/
├── auth.py              # POST /register, /login, /logout
├── tickets.py           # CRUD + status transitions
├── messages.py          # GET/POST /tickets/{id}/messages
├── attachments.py       # File upload/download
├── categories.py        # GET /categories
├── notifications.py     # GET /notifications, /read, /read-all
├── dashboard.py         # Manager metrics
├── admin.py             # System admin (CRUD companies, users, categories, settings, audit-log)
└── reports.py           # Service report PDF generation (required for Close per SOP)
```

**Key Endpoints:**

- **Auth:** `/api/auth/register`, `/api/auth/login`, `/api/auth/logout`
- **Tickets:** `/api/tickets` (POST create, GET list), `/api/tickets/{id}` (GET), `/api/tickets/{id}/claim` (PUT)
- **Status:** `/api/tickets/{id}/start`, `/hold`, `/resume`, `/close`, `/cancel`
- **Messages:** `/api/tickets/{id}/messages`
- **Notifications:** `/api/notifications`, `/api/notifications/read-all`
- **Admin:** `/api/admin/companies`, `/api/admin/users`, `/api/admin/categories`, `/api/admin/settings`

**Dependencies:** Phase 2
**Blocks:** Phase 4

---

### Phase 4: Frontend Integration (Est: 20h)

**Status:** Pending
**Priority:** P1 - User interface

**Objectives:**

- Convert HTML prototypes to Flask templates
- Integrate with backend APIs
- Implement session-based auth UI
- Build notification polling

**Templates:**

```
app/templates/
├── base.html             # Layout skeleton
├── auth/
│   ├── login.html
│   └── register.html
├── customer/
│   ├── dashboard.html
│   ├── create-ticket.html
│   ├── my-tickets.html
│   └── ticket-detail.html
├── technician/
│   ├── dashboard.html
│   ├── unassigned-pool.html
│   ├── my-tickets.html
│   └── ticket-detail.html
├── manager/
│   ├── dashboard.html
│   └── metrics.html
└── admin/
    ├── dashboard.html
    ├── organizations.html
    ├── users.html
    └── settings.html
```

**JavaScript Modules:**

- Notification polling (30s interval)
- Form validation
- AJAX for API calls
- File upload handlers

**Dependencies:** Phase 3
**Blocks:** Phase 5

---

### Phase 5: Testing & Validation (Est: 16h)

**Status:** Pending
**Priority:** P2 - Quality assurance

**Objectives:**

- Write unit tests for models
- Write integration tests for API
- Test tenant isolation
- Validate race condition prevention

**Test Coverage:**

```python
tests/
├── unit/
│   ├── test_models.py
│   ├── test_auth.py
│   └── test_services.py
├── integration/
│   ├── test_tickets.py
│   ├── test_messaging.py
│   └── test_admin.py
├── test_tenant_isolation.py
├── test_race_conditions.py
└── conftest.py          # pytest fixtures
```

**Key Test Scenarios:**

- Customer registration → company + user creation
- Ticket claim (first-claim-wins atomic operation)
- Status transition validation
- Tenant isolation (customer sees only own company)
- Manager priority override
- Concurrent ticket claim (race condition)

**Dependencies:** Phase 4
**Blocks:** Deployment

---

### Phase 6: Deployment Setup (Est: 8h)

**Status:** Pending
**Priority:** P2 - Production readiness

**Objectives:**

- Create deployment documentation
- Set up production database
- Configure environment variables
- Prepare for hosting

**Deliverables:**

- `docs/deployment-guide.md`
- Production database migration scripts
- Environment variable templates
- Backup/restore procedures

**Dependencies:** Phase 5

---

## Timeline Summary

| Phase     | Name                 | Effort  | Dependencies | Status  |
| --------- | -------------------- | ------- | ------------ | ------- |
| 1         | Foundation Setup     | 8h      | None         | Pending |
| 2         | Backend Core         | 16h     | Phase 1      | Pending |
| 3         | API Implementation   | 24h     | Phase 2      | Pending |
| 4         | Frontend Integration | 20h     | Phase 3      | Pending |
| 5         | Testing & Validation | 16h     | Phase 4      | Pending |
| 6         | Deployment Setup     | 8h      | Phase 5      | Pending |
| **Total** |                      | **92h** |              |         |

---

## Critical Milestones

1. **M1: Working Auth System** (End of Phase 2)
   - Users can register/login
   - Session management working
   - RBAC enforced

2. **M2: First Ticket Created** (End of Phase 3 - Week 1)
   - Customer can create ticket
   - Technicians can view unassigned pool
   - Claim mechanism working

3. **M3: Full Ticket Lifecycle** (End of Phase 4 - Week 2)
   - Create → Claim → Start → Close flow complete
   - Messages working
   - Notifications functioning

4. **M4: Production Ready** (End of Phase 5 - Week 3)
   - All tests passing
   - Tenant isolation validated
   - Race conditions handled

5. **M5: Deployed** (End of Phase 6 - Week 3)
   - Deployment guide ready
   - Production DB configured
   - System live

---

## Dependencies Diagram

```
Phase 1: Foundation Setup
    ↓
Phase 2: Backend Core
    ↓
Phase 3: API Implementation
    ↓
Phase 4: Frontend Integration
    ↓
Phase 5: Testing & Validation
    ↓
Phase 6: Deployment Setup
```

**Parallel Opportunities:**

- Phase 3 (API) and Phase 4 (Frontend) can overlap once API contracts are stable
- Testing can start in Phase 3 for completed endpoints

---

## Technical Decisions (YAGNI/KISS/DRY)

| Decision                           | Rationale                                     |
| ---------------------------------- | --------------------------------------------- |
| **Session-based auth**             | Simpler than JWT for server-side rendered UI  |
| **Unified AUDIT_LOG**              | Single table = simpler queries, DRY principle |
| **In-app notifications (Phase 1)** | Avoid WebSocket complexity, use polling       |
| **No internal notes**              | Customer sees all messages (YAGNI)            |
| **First-claim-wins via DB**        | Atomic UPDATE prevents race conditions        |
| **Bcrypt password hashing**        | Industry standard, built-in to Python         |
| **MySQL on port 3636**             | Isolated from public internet                 |
| **Dark theme UI**                  | Completed prototypes, no changes needed       |

---

## Risk Assessment

| Risk                           | Impact   | Mitigation                                                   |
| ------------------------------ | -------- | ------------------------------------------------------------ |
| Race condition on ticket claim | High     | Atomic DB WHERE clause, test with concurrent requests        |
| Cross-company data leakage     | Critical | RBAC middleware + tenant isolation filters + tests           |
| SQL injection                  | High     | Parameterized queries only, validate inputs                  |
| Session hijacking              | Medium   | Secure cookie flags, CSRF protection, IP validation          |
| File upload vulnerabilities    | Medium   | File type validation, size limits (10MB), sanitize filenames |
| Notification spam              | Low      | Rate limiting, unread count badge                            |

---

## Phase 2 Deferred Features

The following features are **NOT** in Phase 1 scope:

1. **Email notifications** - Phase 1 uses in-app only, Phase 2 adds SendGrid/AWS SES
2. **Customer satisfaction ratings** - Not in MVP
3. **WebSocket real-time updates** - Using 30s polling instead
4. **Multi-language support** - Vietnamese in future phases
5. **Mobile apps** - Responsive web only

> [!NOTE]
> **Clarifications:**
>
> - **Service Report PDF:** Required in Phase 1 per SOP (generated on ticket close)
> - **Policy-based cancellation:** Already defined in API spec (Manager/Admin can cancel from any status with reason)

---

## Success Criteria

### Phase 1 Complete

- [x] Git repository initialized
- [ ] Flask app runs locally with `python run.py`
- [ ] MySQL database connected on port 3636
- [ ] Environment variables loaded from .env

### Phase 2 Complete

- [ ] All 9 models created with relationships
- [ ] User registration creates Company + User
- [ ] Login sets session cookie
- [ ] RBAC decorator blocks unauthorized access
- [ ] Audit log records all state changes

### Phase 3 Complete

- [ ] All API endpoints documented in api-specifications.md implemented
- [ ] Request validation returns 400 for bad data
- [ ] Tenant isolation prevents cross-company access
- [ ] Atomic claim prevents race conditions

### Phase 4 Complete

- [ ] All UI prototypes converted to working templates
- [ ] Notification bell shows unread count
- [ ] Forms submit data successfully
- [ ] File uploads work (photos, attachments)

### Phase 5 Complete

- [ ] Unit test coverage > 80%
- [ ] All integration tests passing
- [ ] Tenant isolation tests passing
- [ ] Race condition tests passing

### Phase 6 Complete

- [ ] Deployment guide documented
- [ ] Production database migration script ready
- [ ] System deployed and accessible

---

## Next Steps

1. **Start Phase 1:** Initialize Git, set up venv, create folder structure
2. **Review Database Schema:** Verify schema v1.3 with team
3. **Confirm Tech Stack:** Python 3.10+, Flask 3.x, MySQL 8.0+
4. **Assign Developer:** Allocate resources for 92h total effort
5. **Set Up MySQL:** Configure database on port 3636
6. **Create Initial Models:** Begin with Company and User models

---

## Unresolved Questions

1. **SLA Hours:** Due date calculation (TKT-011 to TKT-018) needs stakeholder confirmation
2. **Hosting Environment:** VPS provider? Cloud platform?
3. **Domain Name:** What domain for production deployment?
4. **Email Service:** SendGrid or AWS SES for Phase 2?
5. **Backup Strategy:** Database backup frequency and retention?

---

## Reference Documents

- [Database Schema v1.3](./database-schema-erd_v2.md)
- [API Specification](./api-specifications.md)
- [Test Cases](./test-cases.md)
- [Ticket Walkthrough](./ticket-system-walkthrough_v2.md)
- [Database Migrations](./database-migrations_v2.md)
