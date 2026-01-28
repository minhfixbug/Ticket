# 14-Day Sprint Plan: Ticket System

**Start Date:** Day 1
**End Date:** Day 14 (2 weeks)
**Status:** Active

## Current State

| Component | Status |
|-----------|--------|
| Auth backend (login/register) | ✅ DONE |
| All UI prototypes | ✅ COMPLETE |
| Backend APIs | ⏳ IN PROGRESS |
| Frontend integration | ⏳ PENDING |
| Testing | ⏳ PENDING |

## Critical Dependencies

```
Auth (DONE) → Backend APIs → Frontend Integration → Testing → Deploy
```

**Risk:** 14 days is tight. Scope creep = project failure.

---

## Week 1: Backend Completion + Frontend Prep

| Day | Co-worker (Backend) | You (Frontend/Testing) | Deliverable |
|-----|---------------------|------------------------|-------------|
| **1** | Finish auth edge cases, error handling | Set up project structure, env vars | Auth working, frontend scaffolded |
| **2** | Ticket CRUD (create, read, update, delete) | Integrate login/register UI | Basic ticket operations working |
| **3** | Ticket status workflows, assignment | Connect ticket details page to API | Status updates, assignments work |
| **4** | Comments/messaging system | Integrate chat UI to real API | Messages flow end-to-end |
| **5** | File upload (attachments) | Connect image upload to backend | Attachments work |
| **6** | Audit logging, notifications | Build notification system UI | Activity tracking visible |
| **7** | **API lock**, documentation, bug fixes | **API integration sprint**, catch up | All backend features **frozen** |

---

## Week 2: Integration + Testing + Polish

| Day | Co-worker (Backend) | You (Frontend/Testing) | Deliverable |
|-----|---------------------|------------------------|-------------|
| **8** | Fix frontend-reported bugs | **E2E testing**, critical user flows | Happy path works |
| **9** | Fix bugs, optimize queries | Test edge cases, error states | Error handling solid |
| **10** | Performance tuning, security audit | Mobile responsiveness testing | Mobile works, no security holes |
| **11** | Final bug fixes | **Full regression test** | All known bugs fixed |
| **12** | Deploy to staging, monitor | QA on staging, document issues | Staging stable |
| **13** | **Buffer day**, critical fixes only | Final polish, UX tweaks | Production-ready |
| **14** | Deploy to production, smoke test | User acceptance sign-off | **PROJECT LIVE** |

---

## Backend API Checklist (Co-worker)

### Core APIs (Days 1-3)

**Authentication:**
- [ ] `POST /auth/login` - Session creation
- [ ] `POST /auth/logout` - Session destroy
- [ ] `POST /auth/register` - User signup
- [ ] `GET /auth/me` - Current session check

**Ticket CRUD:**
- [ ] `GET /tickets` - List tickets (filtered by role)
- [ ] `POST /tickets` - Create ticket
- [ ] `GET /tickets/:id` - Get ticket details
- [ ] `PUT /tickets/:id` - Update ticket
- [ ] `PATCH /tickets/:id/status` - Status change (with validation)
- [ ] `PATCH /tickets/:id/assign` - Assign technician

### Messaging APIs (Day 4)

- [ ] `GET /tickets/:id/messages` - Get conversation
- [ ] `POST /tickets/:id/messages` - Send message
- [ ] `POST /tickets/:id/messages/attachment` - Upload image

### Supporting APIs (Days 5-6)

- [ ] `GET /users/me` - Current user profile
- [ ] `PUT /users/me` - Update profile
- [ ] `GET /tickets/:id/timeline` - Audit log
- [ ] `GET /companies/:id/users` - Company users (for managers)
- [ ] `GET /notifications` - User notifications
- [ ] `PATCH /notifications/:id/read` - Mark notification read

### Admin APIs (Day 6)

- [ ] `GET /admin/companies` - List all companies
- [ ] `POST /admin/companies` - Create company
- [ ] `PUT /admin/companies/:id` - Update company
- [ ] `GET /admin/users` - List all users
- [ ] `POST /admin/users` - Create user
- [ ] `PUT /admin/users/:id` - Update user

**Target: ~30 endpoints by Day 7**

---

## Frontend Integration Checklist (You)

### Week 1: Integration

- [ ] **Day 1:**
  - [ ] Login page → `POST /auth/login`
  - [ ] Register page → `POST /auth/register`
  - [ ] Logout → `POST /auth/logout`
  - [ ] Session management (cookies)

- [ ] **Day 2:**
  - [ ] Customer portal ticket list → `GET /tickets`
  - [ ] Create ticket modal → `POST /tickets`
  - [ ] Ticket cards display

- [ ] **Day 3:**
  - [ ] Ticket details page → `GET /tickets/:id`
  - [ ] Status update dropdown → `PATCH /tickets/:id/status`
  - [ ] On Hold modal with reason validation
  - [ ] Close ticket modal

- [ ] **Day 4:**
  - [ ] Chat/conversation → `GET /tickets/:id/messages`
  - [ ] Send message → `POST /tickets/:id/messages`
  - [ ] Auto-scroll to latest message

- [ ] **Day 5:**
  - [ ] Image upload → `POST /tickets/:id/messages/attachment`
  - [ ] Image preview thumbnails
  - [ ] Remove attachment button

- [ ] **Day 6:**
  - [ ] Notifications bell → `GET /notifications`
  - [ ] Mark as read → `PATCH /notifications/:id/read`
  - [ ] Timeline → `GET /tickets/:id/timeline`

- [ ] **Day 7:**
  - [ ] Buffer day - catch up on missing pieces
  - [ ] Verify all integrations work

### Week 2: Testing

- [ ] **Day 8:** E2E - Login → Create ticket → View ticket → Logout
- [ ] **Day 9:** Technician - Claim ticket → Update status → Add comment
- [ ] **Day 10:** Manager - Assign ticket → View team tickets → Metrics
- [ ] **Day 11:** Admin - Create company → View all tickets → User management
- [ ] **Day 12:** Mobile test (375px width), responsive design
- [ ] **Day 13:** Dark mode test, accessibility check
- [ ] **Day 14:** Final smoke test, production verification

---

## Scope Lock

### IN SCOPE (Must Complete)

| Feature | Priority |
|---------|----------|
| Core ticket CRUD | CRITICAL |
| Status workflows (Open → In Progress → On Hold → Pending Sign Off → Completed → Closed) | CRITICAL |
| Basic messaging (text + images) | CRITICAL |
| Role-based access (customer, technician, service_manager, system_admin) | CRITICAL |
| File upload (images only, max 10MB) | HIGH |
| Audit logging (read-only timeline) | HIGH |
| In-app notifications (no email) | MEDIUM |
| Session-based authentication | CRITICAL |

### OUT OF SCOPE (Defer to v2)

- ❌ Email notifications (use in-app only)
- ❌ WebSocket real-time (use polling instead)
- ❌ Advanced reporting/dashboards (basic lists only)
- ❌ Multi-language (English only)
- ❌ SMS/2FA (session auth only)
- ❌ File manager with preview (basic upload only)
- ❌ API versioning (/v2/*)
- ❌ Rate limiting (use server defaults)
- ❌ Caching layer (direct DB queries)

---

## Risk Management

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Co-worker burns out | Medium | HIGH | Daily standup (15 min), scope lock |
| API contract mismatch | High | Medium | Share OpenAPI spec Day 3 |
| Testing reveals major bugs | High | HIGH | Start testing Day 8, not Day 11 |
| Scope creep | Medium | CRITICAL | ANY new feature = defer to v2 |
| Integration conflicts | Medium | Medium | Use Git branches, merge daily |
| Deployment issues | Medium | HIGH | Test deployment Day 12 |

---

## Daily Standup (15 min)

**Every day at same time:**

1. What did you finish yesterday?
2. What will you finish today?
3. Any blockers? (escalate immediately)
4. API changes to announce?

**Escalate immediately if:**
- Backend endpoint not working by promised date
- Frontend can't integrate due to API mismatch
- Critical bug discovered
- Scope change requested

---

## Exit Criteria (Day 14)

### Must Have (Blocking)

- [ ] User can login → create ticket → view status
- [ ] Technician can claim ticket → update status → add comment
- [ ] Service Manager can assign tickets → view team metrics
- [ ] System Admin can manage companies → view all tickets
- [ ] No critical bugs (no crashes, no data loss)
- [ ] Works on mobile (375px) + desktop
- [ ] Deployed to production environment

### Nice to Have (If Time Permits)

- [ ] Dark mode polish
- [ ] Export tickets to CSV
- [ ] Advanced search/filters
- [ ] Avatar upload
- [ ] Password reset flow

---

## API Contract Template

**Share this format by Day 3:**

```yaml
# Example: GET /tickets
endpoint: /tickets
method: GET
auth: required
roles: [customer, technician, service_manager, system_admin]
response:
  - id: number
  - title: string
  - status: enum
  - priority: enum
  - created_at: datetime
  - customer: object
```

---

## Git Workflow

```
main (production)
  ↑
develop (staging)
  ↑
feature/backend-auth
feature/frontend-login
feature/ticket-crud
...
```

**Rules:**
- Create feature branch for each endpoint
- Merge to develop daily
- NO direct commits to main
- Tag releases: v1.0.0

---

## Unresolved Questions

1. **Backend stack?** Node/Express? Python/FastAPI? PHP/Laravel?
2. **Database deployed?** Is MySQL 8.0+ schema v1.3 running?
3. **Hosting environment?** Vercel? AWS? Shared hosting?
4. **Who deploys?** You? Co-worker? DevOps team?
5. **Domain ready?** SSL certificate configured?
6. **Test data?** Seed script available for QA?

---

## Next Actions (TODAY)

| Priority | Action | Owner |
|----------|--------|-------|
| 1 | Ask co-worker: "What's your backend stack?" | You |
| 2 | Ask co-worker: "When can I hit the login endpoint?" | You |
| 3 | Create OpenAPI spec template | Co-worker |
| 4 | Set up Git repository structure | You |
| 5 | Lock scope - document OUT items | Both |

---

## Emergency Contacts

**If project is at risk:**
- Escalate to: [Project Manager/Stakeholder]
- Criteria: Day 7 backend incomplete, Day 10 critical bugs unfixed

---

**Last Updated:** Day 0
**Version:** 1.0
**Status:** READY TO START
