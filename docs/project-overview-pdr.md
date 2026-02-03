# Tổng Quan Dự Án - Product Development Requirements

## Thông Tin Cơ Bản

**Tên dự án**: Ticket Management System (Service Ticket System)
**Framework**: Flask 3.1.2 + SQLAlchemy 2.0.46
**Database**: MySQL 8.0+ (Port 3636)
**Tech Stack**: Python, Flask, Flask-SocketIO, Flask-Login, Jinja2, PyMySQL
**Architecture**: Multi-tenant web application with real-time features

## Mục Tiêu Dự Án

Xây dựng hệ thống quản lý ticket dịch vụ (service request) cho công ty TEAMPL, hỗ trợ:
- Khách hàng tạo và theo dõi yêu cầu dịch vụ
- Kỹ thuật viên nhận và xử lý ticket
- Quản lý SLA, ưu tiên, workflow ticket
- Real-time communication qua WebSocket
- Multi-tenant isolation (mỗi company độc lập)
- Role-based access control (RBAC)

## Phạm Vi Chức Năng (MVP)

### 1. User Management
- **Roles**: customer, technician, service_manager, system_admin
- **Authentication**: Email/password + bcrypt hashing
- **Registration**: Self-service customer registration (auto-create company)
- **Profile Management**: Update name, phone, password, avatar
- **Multi-tenant**: Company-based isolation (except system_admin)

### 2. Ticket Lifecycle
- **Status Flow**: new → assigned → in_progress → on_hold → pending_signoff → closed/canceled
- **Priority Levels**: critical, high, medium, low
- **SLA Tracking**: Response và resolution deadlines theo priority
- **Categories**: Equipment Failure, Maintenance, Software Issue, Network, Hardware, Other
- **First-claim-wins**: Kỹ thuật viên claim ticket từ pool chung
- **Customer Actions**: Create, cancel (khi new), sign-off
- **Technician Actions**: Claim, start, hold, complete, release
- **Manager/Admin Actions**: Assign, reassign, force close, cancel with reason

### 3. Communication
- **Real-time Messaging**: Chat thread per ticket (WebSocket)
- **Attachments**: Upload file đính kèm (problem photos, fixed photos, signature)
- **Notifications**: In-app notifications cho ticket events
- **Audit Trail**: Track toàn bộ thay đổi ticket (public timeline)

### 4. Dashboards
- **Customer Dashboard**: View own tickets, create new, track status
- **Technician Dashboard**: Available tickets pool, assigned tickets, workload
- **Manager Dashboard**: Company tickets overview, technician performance, SLA compliance
- **Admin Dashboard**: System-wide stats, user management, company management

### 5. Reporting
- **Service Report PDF**: Auto-generate khi ticket closed (ticket info, timeline, messages, work summary)
- **Export**: Download service report PDF per ticket

## Yêu Cầu Phi Chức Năng

### Security
- Password hashing: bcrypt (12 rounds salt)
- Session security: HttpOnly, SameSite=Lax cookies
- HTTPS enforcement (production)
- Email validation: Strict TLD whitelist
- File upload validation: Type + size checks
- RBAC: Role-based endpoint protection
- SQL injection protection: SQLAlchemy ORM

### Performance
- Database indexing: company_id, status, priority, created_at
- Pagination: Default 20 items/page, max 100
- Real-time updates: SocketIO với eventlet async mode
- Static file caching

### Scalability
- Multi-tenant architecture (tenant isolation via company_id)
- Horizontal scaling ready (stateless sessions)
- Database connection pooling (SQLAlchemy)

### Reliability
- Transaction management: ACID compliance
- Foreign key constraints: Preserve data integrity
- Soft deletes: is_active flags (no hard deletes cho tickets)
- Audit logging: Comprehensive activity tracking

### Usability
- Responsive UI (HTML templates + Bootstrap)
- Real-time notifications (WebSocket)
- Intuitive status transitions
- Clear error messages

## Data Model Summary

### Core Entities
1. **companies**: Multi-tenant boundary
2. **users**: All roles (customer, technician, service_manager, system_admin)
3. **categories**: Problem types
4. **tickets**: Core entity (service requests)
5. **messages**: Conversation thread per ticket
6. **attachments**: Files (ticket-level or message-level)
7. **notifications**: In-app alerts
8. **audit_logs**: Activity tracking (public + admin visibility)
9. **system_settings**: Global config (JSON storage)

### Relationships
- User → Company (many-to-one, NULL for system_admin)
- Ticket → Company (many-to-one, tenant isolation)
- Ticket → Customer (many-to-one)
- Ticket → Technician (many-to-one, NULL when unassigned)
- Ticket → Category (many-to-one)
- Message → Ticket (many-to-one)
- Attachment → Ticket (many-to-one)
- Attachment → Message (many-to-one, NULL for ticket-level)
- Notification → User + Ticket (many-to-one)
- AuditLog → User (actor_id)

## SLA Definitions

### Response SLA (First Response)
- Critical: 1 hour
- High: 2 hours
- Medium: 4 hours
- Low: 8 hours

### Resolution SLA (Complete Fix)
- Critical: 4 hours
- High: 24 hours
- Medium: 48 hours
- Low: 72 hours

## Technical Constraints

### Environment
- Python 3.10+ (type hints support)
- MySQL 8.0+ (JSON column, window functions)
- Flask development server (dev) → Gunicorn/uWSGI (production)
- WebSocket: eventlet async mode

### Database
- Character set: utf8mb4 (full Unicode support)
- Collation: utf8mb4_unicode_ci
- Engine: InnoDB (ACID transactions)
- No cascade deletes on critical FK (RESTRICT to preserve data)

### File Storage
- Upload directory: app/static/uploads/
- Max file size: 5MB (avatars), configurable (attachments)
- Allowed formats: jpg, jpeg, png, gif, webp (images)
- Access control: Authenticated endpoint (no public URLs)

## Success Criteria

### MVP Launch
- [ ] All 4 roles functional (customer, technician, manager, admin)
- [ ] Ticket lifecycle complete (create → close)
- [ ] Real-time messaging + notifications working
- [ ] SLA tracking accurate
- [ ] Multi-tenant isolation verified
- [ ] PDF report generation working
- [ ] Authentication + authorization secure
- [ ] UI responsive on mobile/desktop

### Quality Metrics
- Test coverage: >80%
- Response time: <500ms (p95) for API endpoints
- WebSocket latency: <200ms
- Zero SQL injection vulnerabilities
- Zero XSS vulnerabilities
- Database foreign key constraints enforced

## Out of Scope (MVP)

- Email notifications (chỉ in-app)
- SMS notifications
- Advanced reporting (charts, analytics)
- Export to Excel/CSV
- Mobile app native
- Third-party integrations (Slack, Teams, etc.)
- Auto-assignment algorithm (manual claim only)
- Recurring tickets
- Knowledge base
- Customer portal customization
- Multi-language support
- Dark mode

## Future Enhancements (Post-MVP)

1. Email notifications khi ticket status thay đổi
2. Advanced analytics dashboard (charts, trends)
3. Export reports to Excel/CSV
4. Auto-assignment based on workload/skills
5. Customer satisfaction rating (CSAT)
6. Knowledge base integration
7. Mobile app (React Native/Flutter)
8. Third-party integrations (Zapier, Slack, Teams)
9. Custom fields per category
10. SLA escalation rules
11. Multi-language support (i18n)
12. Advanced search + filtering

## Technical Debt & Known Issues

- Repomix command not installed (codebase compaction tool)
- No automated tests currently (need to add pytest suite)
- No CI/CD pipeline setup
- No production deployment config
- Session management uses default Flask-Login (consider Redis for production)
- File uploads không có virus scanning
- Không có rate limiting cho API endpoints
- Không có request logging (access logs)

## Dependencies Management

### Core Dependencies
- Flask 3.1.2: Web framework
- Flask-SQLAlchemy 3.1.1: ORM
- Flask-Login 0.6.3: Session management
- Flask-Migrate 4.1.0: Database migrations
- Flask-SocketIO: Real-time WebSocket
- PyMySQL 1.1.2: MySQL driver
- bcrypt 5.0.0: Password hashing
- python-dotenv 1.2.1: Environment config

### Development Tools Needed
- pytest: Unit/integration testing
- black: Code formatting
- flake8: Linting
- mypy: Type checking (optional)

## Environment Variables (.env)

```bash
APP_ENV=dev|prod
SECRET_KEY=<random-secret>
DB_HOST=127.0.0.1
DB_PORT=3636
DB_NAME=ticket_system
DB_USER=ticket_app
DB_PASSWORD=<password>
DATABASE_URL=mysql+pymysql://user:pass@host:port/dbname
```

## Compliance & Standards

- SOP: TEAMPL-SOP-033 Service Ticket System (referenced in codebase)
- Data retention: Tickets never hard-deleted (preserve evidence per compliance)
- Audit trail: All actions logged with actor_id, timestamp, old/new values
- Privacy: No PII in audit logs (only IDs, not emails/phones)

## Liên Hệ & Tài Liệu

- API Spec: docs/api-specifications.md
- Test Cases: docs/test-cases.md
- Walkthrough: docs/ticket-system-walkthrough.md
- DB ERD: db/database-schema-erd.md
- DB Migrations: db/database-migrations.md
- SOP: sop/TEAMPL-SOP-033-Service Ticket System.md

## Câu Hỏi Chưa Giải Quyết

1. Production deployment strategy (Docker? VM? Cloud provider?)
2. Database backup strategy (frequency, retention)
3. WebSocket scaling strategy (sticky sessions? Redis adapter?)
4. File storage scaling (local disk? S3? CDN?)
5. Monitoring & alerting setup (Sentry? New Relic? Prometheus?)
6. Load balancing configuration
7. SSL certificate management
8. Email service provider (if implementing email notifications)
9. SMS gateway provider (if implementing SMS)
10. Disaster recovery plan
