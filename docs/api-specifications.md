# API Specifications - Ticket System

> **Reference:** TEAMPL-SOP-033-Service Ticket System
> **Updated:** 2026-01-24 | **Version:** (Tenant Isolation Hardened)
> **Tech Stack:** Python/Flask + MySQL 8.0+

## Table of Contents

1. [General Information](#general-information)
2. [Authentication Endpoints](#authentication-endpoints)
3. [Company Endpoints](#company-endpoints)
4. [User Endpoints](#user-endpoints)
5. [Category Endpoints](#category-endpoints)
6. [Ticket Endpoints](#ticket-endpoints)
7. [Message Endpoints](#message-endpoints)
8. [Attachment Endpoints](#attachment-endpoints)
9. [Notification Endpoints](#notification-endpoints)
10. [Audit Log Endpoints](#audit-log-endpoints)
11. [System Settings Endpoints](#system-settings-endpoints)
12. [Dashboard Endpoints](#dashboard-endpoints)
13. [Error Codes](#error-codes)
14. [Data Models](#data-models)

---

## General Information

### Base URL

```
https://api.ticketsystem.com/api
```

### Content Type

All requests and responses use `application/json`.

### Authentication

- Session-based authentication (cookies)
- Login creates secure session cookie (HttpOnly, Secure, SameSite)
- Session expiration: 24 hours of inactivity (configurable via system_settings)
- Logout clears session cookie
- All authenticated endpoints require active session

### Rate Limiting

See [Security Notes](#security-notes) for resolved rate limit thresholds.

### Pagination

List endpoints support:

- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20, max: 100)
- Response: `{ "data": [], "total": 100, "page": 1, "limit": 20 }`

### Tenant Isolation

All endpoints automatically filter by user's company based on role:

- **Customer**: Own company only (`company_id = current_user.company_id`)
- **Technician**: Unassigned pool (**same company only**) + Own claimed tickets
- **Service Manager**: All tickets within own company
- **System Admin**: All data (super-tenant, no company filter)

> [!IMPORTANT]
> **No-Delete Policy (MVP):** There is NO `DELETE /api/tickets/{id}` endpoint. Tickets can only be **Canceled** (status change). This preserves evidence (signatures, photos) for compliance.

---

## Authentication Endpoints

### POST /auth/register

Register new customer (creates Company + User).

**Auth Required:** No (Public)

**Request Body:**

```json
{
  "company_name": "ABC Manufacturing",
  "address": "123 Industrial Rd",
  "contact_info": "contact@abc.com",
  "service_type": "hardware",
  "email": "john@abc.com",
  "password": "SecurePass123!",
  "full_name": "John Doe",
  "phone": "0901234567"
}
```

**Response (201):**

```json
{
  "user_id": 1,
  "company_id": 1,
  "user": {
    "id": 1,
    "email": "john@abc.com",
    "full_name": "John Doe",
    "role": "customer",
    "company_id": 1
  }
}
```

**Note:** Session cookie is automatically created on successful registration.

**Validation Rules:**

- **Email format**: Must match regex `^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$` (no `@@`, no `@.` prefix, no multiple dots like `.comm`)
- **Phone uniqueness**: Phone number must be unique within the same company (same company_id)
- **Password**: Min 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 special char

**Errors:**

- `400`: Validation error (invalid email format, weak password, duplicate phone in company)
- `409`: Email already exists
- `422`: Unprocessable entity (invalid data)

---

### POST /auth/login

Authenticate user.

**Auth Required:** No (Public)

**Request Body:**

```json
{
  "email": "john@abc.com",
  "password": "SecurePass123!"
}
```

**Response (200):**

```json
{
  "user": {
    "id": 1,
    "email": "john@abc.com",
    "full_name": "John Doe",
    "role": "customer",
    "company_id": 1,
    "phone": "0901234567",
    "is_active": true
  }
}
```

**Note:** Session cookie is automatically created on successful authentication.

**Errors:**

- `401`: Invalid credentials
- `403`: Account suspended/inactive
- `422`: Validation error

---

### POST /auth/logout

Logout user (clears session cookie).

**Auth Required:** Yes (Any role)

**Request Body:** None

**Response (200):**

```json
{
  "message": "Logged out successfully"
}
```

**Errors:**

- `401`: Not authenticated
  }

````

---

### GET /auth/me
Get current user profile.

**Auth Required:** Yes (Any role)

**Response (200):**
```json
{
  "id": 1,
  "email": "john@abc.com",
  "full_name": "John Doe",
  "phone": "0901234567",
  "role": "customer",
  "company_id": 1,
  "company": {
    "id": 1,
    "name": "ABC Manufacturing",
    "service_type": "hardware"
  },
  "is_active": true,
  "created_at": "2026-01-23T10:00:00Z",
  "unread_notifications": 5
}
````

---

## Company Endpoints

### GET /companies

List companies (admin only).

**Auth Required:** Yes (system_admin only)

**Query Parameters:**

- `is_active`: Filter by status (true/false)
- `service_type`: Filter by type (software/hardware)
- `search`: Search in name
- `page`: Page number
- `limit`: Items per page

**Response (200):**

```json
{
  "data": [
    {
      "id": 1,
      "name": "ABC Manufacturing",
      "address": "123 Industrial Rd",
      "contact_info": "contact@abc.com",
      "service_type": "hardware",
      "is_active": true,
      "created_at": "2026-01-23T10:00:00Z",
      "users_count": 5,
      "tickets_count": 12
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

**Errors:**

- `403`: Forbidden (not system_admin)

---

### GET /companies/{id}

Get company details.

**Auth Required:** Yes (system_admin only)

**Response (200):**

```json
{
  "id": 1,
  "name": "ABC Manufacturing",
  "address": "123 Industrial Rd",
  "contact_info": "contact@abc.com",
  "service_type": "hardware",
  "is_active": true,
  "created_at": "2026-01-23T10:00:00Z",
  "updated_at": "2026-01-23T10:00:00Z",
  "users": [
    {
      "id": 1,
      "email": "john@abc.com",
      "full_name": "John Doe",
      "role": "customer"
    }
  ]
}
```

**Errors:**

- `403`: Forbidden
- `404`: Company not found

---

### POST /companies

Create new company.

**Auth Required:** Yes (system_admin only)

**Request Body:**

```json
{
  "name": "Acme Corporation",
  "address": "456 Industrial Ave",
  "contact_info": "info@acme.com",
  "service_type": "software"
}
```

**Response (201):**

```json
{
  "id": 2,
  "name": "Acme Corporation",
  "address": "456 Industrial Ave",
  "contact_info": "info@acme.com",
  "service_type": "software",
  "is_active": true,
  "created_at": "2026-01-23T11:00:00Z"
}
```

**Errors:**

- `400`: Validation error
- `403`: Forbidden
- `409`: Company name already exists

---

### PUT /companies/{id}

Update company.

**Auth Required:** Yes (system_admin only)

**Request Body:**

```json
{
  "name": "Acme Corporation Inc",
  "address": "456 Industrial Ave, Suite 100",
  "contact_info": "updated@acme.com",
  "service_type": "software"
}
```

**Response (200):**

```json
{
  "id": 2,
  "name": "Acme Corporation Inc",
  "address": "456 Industrial Ave, Suite 100",
  "contact_info": "updated@acme.com",
  "service_type": "software",
  "is_active": true,
  "updated_at": "2026-01-23T12:00:00Z"
}
```

**Errors:**

- `400`: Validation error
- `403`: Forbidden
- `404`: Company not found

---

### PUT /companies/{id}/suspend

Suspend company (soft delete).

**Auth Required:** Yes (system_admin only)

**Request Body:**

```json
{
  "reason": "Payment overdue - Invoice #1234",
  "suspended_until": "2026-02-01T00:00:00Z"
}
```

**Response (200):**

```json
{
  "id": 2,
  "is_active": false,
  "suspended_at": "2026-01-23T12:00:00Z",
  "message": "Company suspended successfully"
}
```

> [!NOTE]
> **Storage:** `reason`, `suspended_at`, `suspended_until` are persisted to `audit_logs.new_values` (action='company.suspended'), NOT as separate columns on `companies` table. To derive current suspension state, query the latest audit log entry for the company.

**Errors:**

- `403`: Forbidden
- `404`: Company not found

---

### PUT /companies/{id}/activate

Activate suspended company.

**Auth Required:** Yes (system_admin only)

**Response (200):**

```json
{
  "id": 2,
  "is_active": true,
  "activated_at": "2026-01-23T13:00:00Z",
  "message": "Company activated successfully"
}
```

**Errors:**

- `403`: Forbidden
- `404`: Company not found

---

## User Endpoints

### GET /users

List users.

**Auth Required:** Yes (service_manager, system_admin)

**Query Parameters:**

- `company_id`: Filter by company
- `role`: Filter by role (customer/technician/service_manager/system_admin)
- `is_active`: Filter by status
- `search`: Search in email/full_name
- `page`: Page number
- `limit`: Items per page

**Response (200):**

```json
{
  "data": [
    {
      "id": 1,
      "email": "john@abc.com",
      "full_name": "John Doe",
      "phone": "0901234567",
      "role": "customer",
      "company_id": 1,
      "company_name": "ABC Manufacturing",
      "is_active": true,
      "created_at": "2026-01-23T10:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

**Errors:**

- `403`: Forbidden (insufficient role)

---

### GET /users/{id}

Get user details.

**Auth Required:** Yes (Any role - own profile, or service_manager/system_admin)

**Response (200):**

```json
{
  "id": 1,
  "email": "john@abc.com",
  "full_name": "John Doe",
  "phone": "0901234567",
  "role": "customer",
  "company_id": 1,
  "company": {
    "id": 1,
    "name": "ABC Manufacturing"
  },
  "is_active": true,
  "created_at": "2026-01-23T10:00:00Z",
  "updated_at": "2026-01-23T10:00:00Z"
}
```

**Errors:**

- `403`: Forbidden (accessing other user's profile)
- `404`: User not found

---

### POST /users

Create new user.

**Auth Required:** Yes (system_admin)

**Request Body:**

```json
{
  "company_id": 1,
  "email": "mike@abc.com",
  "password": "SecurePass123!",
  "full_name": "Mike Technician",
  "phone": "0909876543",
  "role": "technician"
}
```

**Response (201):**

```json
{
  "id": 2,
  "company_id": 1,
  "email": "mike@abc.com",
  "full_name": "Mike Technician",
  "phone": "0909876543",
  "role": "technician",
  "is_active": true,
  "created_at": "2026-01-23T14:00:00Z"
}
```

**Errors:**

- `400`: Validation error
- `403`: Forbidden
- `404`: Company not found
- `409`: Email already exists

---

### PUT /users/{id}

Update user.

**Auth Required:** Yes (Any role for own profile, system_admin for any)

**Request Body:**

```json
{
  "full_name": "Michael Technician",
  "phone": "0909876543",
  "email": "michael@abc.com"
}
```

**Response (200):**

```json
{
  "id": 2,
  "email": "michael@abc.com",
  "full_name": "Michael Technician",
  "phone": "0909876543",
  "role": "technician",
  "updated_at": "2026-01-23T15:00:00Z"
}
```

**Errors:**

- `400`: Validation error
- `403`: Forbidden
- `404`: User not found
- `409`: Email already exists

---

### PUT /users/{id}/change-password

Change password.

**Auth Required:** Yes (Any role for own password, system_admin for any)

**Request Body:**

```json
{
  "current_password": "OldPass123!",
  "new_password": "NewSecurePass456!"
}
```

**Response (200):**

```json
{
  "message": "Password changed successfully"
}
```

**Errors:**

- `400`: Validation error (weak password)
- `401`: Current password incorrect
- `403`: Forbidden
- `404`: User not found

---

### DELETE /users/{id}

Delete user (soft delete).

**Auth Required:** Yes (system_admin only)

**Response (200):**

```json
{
  "message": "User deactivated successfully"
}
```

**Errors:**

- `403`: Forbidden
- `404`: User not found
- `409`: Cannot delete user with active tickets

---

## Category Endpoints

### GET /categories

List categories.

**Auth Required:** Yes (Any role)

**Query Parameters:**

- `is_active`: Filter by active status (default: true)

**Response (200):**

```json
{
  "data": [
    {
      "id": 1,
      "name": "Emergency",
      "description": "Critical system failure requiring immediate attention",
      "priority_default": "critical",
      "sort_order": 1,
      "is_active": true
    },
    {
      "id": 2,
      "name": "Equipment Failure",
      "description": "Non-critical equipment malfunction",
      "priority_default": "high",
      "sort_order": 2,
      "is_active": true
    }
  ],
  "total": 2
}
```

**Note:** Sorted by `sort_order` ASC.

---

### GET /categories/{id}

Get category details.

**Auth Required:** Yes (Any role)

**Response (200):**

```json
{
  "id": 1,
  "name": "Emergency",
  "description": "Critical system failure requiring immediate attention",
  "priority_default": "critical",
  "sort_order": 1,
  "is_active": true,
  "created_at": "2026-01-23T00:00:00Z",
  "tickets_count": 5
}
```

**Errors:**

- `404`: Category not found

---

### POST /categories

Create new category.

**Auth Required:** Yes (system_admin only)

**Request Body:**

```json
{
  "name": "Network Issue",
  "description": "Network connectivity and configuration problems",
  "priority_default": "high",
  "sort_order": 7
}
```

**Response (201):**

```json
{
  "id": 7,
  "name": "Network Issue",
  "description": "Network connectivity and configuration problems",
  "priority_default": "high",
  "sort_order": 7,
  "is_active": true,
  "created_at": "2026-01-23T16:00:00Z"
}
```

**Errors:**

- `400`: Validation error
- `403`: Forbidden
- `409`: Category name already exists

---

### PUT /categories/{id}

Update category.

**Auth Required:** Yes (system_admin only)

**Request Body:**

```json
{
  "name": "Network Issues",
  "description": "Network connectivity problems",
  "priority_default": "critical",
  "sort_order": 2,
  "is_active": true
}
```

**Response (200):**

```json
{
  "id": 7,
  "name": "Network Issues",
  "description": "Network connectivity problems",
  "priority_default": "critical",
  "sort_order": 2,
  "is_active": true,
  "updated_at": "2026-01-23T17:00:00Z"
}
```

**Errors:**

- `400`: Validation error
- `403`: Forbidden
- `404`: Category not found

---

### DELETE /categories/{id}

Delete category (soft delete).

**Auth Required:** Yes (system_admin only)

**Response (200):**

```json
{
  "message": "Category deactivated successfully"
}
```

**Errors:**

- `403`: Forbidden
- `404`: Category not found
- `409`: Cannot delete category with active tickets

---

## Ticket Endpoints

### GET /tickets

List tickets (filtered by user role).

**Auth Required:** Yes (Any role)

**Query Parameters:**

- `status`: Filter by status (new/assigned/in_progress/on_hold/pending_signoff/closed/canceled)
- `priority`: Filter by priority (critical/high/medium/low)
- `category_id`: Filter by category
- `assigned_to`: Filter by assigned technician (manager/admin only)
- `customer_id`: Filter by customer (manager/admin only)
- `date_from`: Filter created after (YYYY-MM-DD)
- `date_to`: Filter created before (YYYY-MM-DD)
- `search`: Search in subject/description
- `page`: Page number
- `limit`: Items per page

**Role-based Filtering:**

- **Customer**: Own company tickets only
- **Technician**: Returns own claimed tickets by default (use `/tickets/unassigned` for pool)
- **Service Manager**: All tickets
- **System Admin**: All tickets

**Response (200):**

```json
{
  "data": [
    {
      "id": 1001,
      "subject": "CNC Machine Error",
      "description": "Machine shows E-501 error code...",
      "status": "new",
      "priority": "high",
      "category": {
        "id": 2,
        "name": "Equipment Failure"
      },
      "company": {
        "id": 1,
        "name": "ABC Manufacturing"
      },
      "customer": {
        "id": 1,
        "full_name": "John Doe"
      },
      "assigned_to": null,
      "technician": null,
      "resolution_type": null,
      "location_address": "123 Industrial Rd",
      "contact_phone": "0901234567",
      "response_due_at": "2026-01-23T14:00:00Z",
      "resolution_due_at": "2026-01-24T14:00:00Z",
      "created_at": "2026-01-23T12:00:00Z",
      "updated_at": "2026-01-23T12:00:00Z",
      "messages_count": 0,
      "attachments_count": 2
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

---

### GET /tickets/unassigned

List unassigned tickets (technician pool).

**Auth Required:** Yes (technician, service_manager, system_admin)

**Query Parameters:**

- `priority`: Filter by priority
- `category_id`: Filter by category
- `page`: Page number
- `limit`: Items per page

> [!CAUTION]
> **Pre-claim Visibility (SOP Table 14):** This endpoint returns **PREVIEW FIELDS ONLY**:
>
> - `ticket_id, subject, category, priority, site_area, created_at, attachments_count`
>
> **DO NOT return:** `location_address` (exact address), `description` (full), customer PII, photos, message thread.

**Note:** Shows tickets with `status = 'new'` from **SAME COMPANY ONLY** (`company_id = current_user.company_id`).

**Sorting:** Priority (critical→high→medium→low), then created_at ASC.

**Response (200):**

```json
{
  "data": [
    {
      "id": 1001,
      "subject": "CNC Machine Error",
      "priority": "high",
      "category": {
        "id": 2,
        "name": "Equipment Failure"
      },
      "site_area": "Building A",
      "created_at": "2026-01-23T12:00:00Z",
      "attachments_count": 2
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

**Note:** Full ticket details (description, location_address, customer info, attachments, messages) are only available AFTER claiming via `PUT /tickets/{id}/claim`.

---

### GET /tickets/my

List my tickets (technician only).

**Auth Required:** Yes (technician only)

**Query Parameters:**

- `status`: Filter by status
- `page`: Page number
- `limit`: Items per page

**Response (200):** Same as GET /tickets

---

### GET /tickets/{id}

Get ticket details.

**Auth Required:** Yes (Any role with access)

**Access Rules:**

- Customer: Own company tickets only
- Technician (assigned): Full ticket details
- Technician (unclaimed, status='new'): **PREVIEW ONLY** - same fields as `/tickets/unassigned`
- Technician (not assigned, status!='new'): **403 Forbidden**
- Service Manager/System Admin: All tickets (full details)

> [!WARNING]
> **Pre-claim Visibility:** If technician requests a ticket they are NOT assigned to and `status='new'`, return preview-only fields. If `status!='new'` and not assigned, return 403.

**Response (200):**

```json
{
  "id": 1001,
  "subject": "CNC Machine Error",
  "description": "Machine shows E-501 error code when starting. Error persists after restart.",
  "status": "assigned",
  "priority": "high",
  "resolution_type": null,
  "on_hold_reason": null,
  "location_address": "123 Industrial Rd",
  "contact_phone": "0901234567",
  "response_due_at": "2026-01-23T14:00:00Z",
  "resolution_due_at": "2026-01-24T14:00:00Z",
  "created_at": "2026-01-23T12:00:00Z",
  "updated_at": "2026-01-23T13:00:00Z",
  "category": {
    "id": 2,
    "name": "Equipment Failure",
    "priority_default": "high"
  },
  "company": {
    "id": 1,
    "name": "ABC Manufacturing"
  },
  "customer": {
    "id": 1,
    "full_name": "John Doe",
    "email": "john@abc.com",
    "phone": "0901234567"
  },
  "assigned_to": 10,
  "technician": {
    "id": 10,
    "full_name": "Mike Technician",
    "email": "mike@abc.com",
    "phone": "0909876543"
  },
  "attachments": [
    {
      "id": 1,
      "file_name": "error_screen.jpg",
      "download_url": "/api/attachments/1/download",
      "file_type": "image/jpeg",
      "file_size": 245000,
      "attachment_type": "problem_photo",
      "uploaded_by": 1,
      "uploader_name": "John Doe",
      "created_at": "2026-01-23T12:00:00Z"
    }
  ],
  "messages_count": 0,
  "timeline": [
    {
      "action": "ticket.created",
      "actor_name": "John Doe",
      "old_values": null,
      "new_values": { "status": "new" },
      "note": null,
      "created_at": "2026-01-23T12:00:00Z"
    },
    {
      "action": "ticket.claimed",
      "actor_name": "Mike Technician",
      "old_values": { "status": "new" },
      "new_values": { "status": "assigned", "assigned_to": 10 },
      "note": null,
      "created_at": "2026-01-23T13:00:00Z"
    }
  ]
}
```

**Errors:**

- `403`: Forbidden (no access)
- `404`: Ticket not found

---

### POST /tickets

Create new ticket.

**Auth Required:** Yes (customer only)

**Request Body:**

```json
{
  "category_id": 2,
  "subject": "CNC Machine Error",
  "description": "Machine shows E-501 error code when starting. Error persists after restart.",
  "location_address": "123 Industrial Rd",
  "contact_phone": "0901234567",
  "attachments": [
    {
      "file_name": "error_screen.jpg",
      "file_type": "image/jpeg",
      "file_size": 245000,
      "attachment_type": "problem_photo"
    },
    {
      "file_name": "machine_front.jpg",
      "file_type": "image/jpeg",
      "file_size": 312000,
      "attachment_type": "problem_photo"
    }
  ]
}
```

**Response (201):**

```json
{
  "id": 1001,
  "subject": "CNC Machine Error",
  "status": "new",
  "priority": "high",
  "response_due_at": "2026-01-23T14:00:00Z",
  "resolution_due_at": "2026-01-24T14:00:00Z",
  "created_at": "2026-01-23T12:00:00Z"
}
```

**Behavior:**

- Priority auto-set from `category.priority_default`
- Due dates calculated based on priority
- Notifications created for all technicians
- Audit log entry created (public)

**Errors:**

- `400`: Validation error
- `403`: Forbidden (not a customer)
- `404`: Category not found

---

### PUT /tickets/{id}/claim

Claim ticket (first-claim-wins).

**Auth Required:** Yes (technician only)

**Request Body:** Empty

**Response (200):**

```json
{
  "id": 1001,
  "status": "assigned",
  "assigned_to": 10,
  "claimed_at": "2026-01-23T13:00:00Z",
  "message": "Ticket claimed successfully"
}
```

**Response (409):**

```json
{
  "error": "ticket_already_claimed",
  "message": "This ticket has already been claimed by another technician"
}
```

**Behavior:**

> [!CAUTION]
> **TENANT ISOLATION (CRITICAL):** The atomic UPDATE MUST include `company_id` check to prevent cross-tenant claims:
>
> ```sql
> UPDATE tickets
> SET status = 'assigned', assigned_to = :tech_id
> WHERE id = :ticket_id
>   AND status = 'new'
>   AND assigned_to IS NULL
>   AND company_id = :tech_company_id  -- REQUIRED
> ```

- Atomic UPDATE with company_id check (prevents cross-tenant claim)
- Check affected rows = 0 means already claimed OR wrong company
- Notification created for customer
- Audit log entry created

**Errors:**

- `403`: Forbidden (not a technician, or ticket belongs to different company)
- `404`: Ticket not found
- `409`: Ticket already claimed

---

### PUT /tickets/{id}/start

Start work on ticket.

**Auth Required:** Yes (technician - assigned to ticket)

**Request Body:** Empty

**Response (200):**

```json
{
  "id": 1001,
  "status": "in_progress",
  "message": "Work started successfully"
}
```

**Behavior:**

- Status changes from `assigned` → `in_progress`
- Notification created for customer
- Audit log entry created

**Errors:**

- `400`: Invalid status transition
- `403`: Forbidden (not assigned technician)
- `404`: Ticket not found

---

### PUT /tickets/{id}/hold

Put ticket on hold.

**Auth Required:** Yes (technician - assigned to ticket)

**Request Body:**

```json
{
  "on_hold_reason": "WAITING_PARTS",
  "note": "Waiting for spare parts - Part #PB-4521 on order"
}
```

**on_hold_reason (required):** One of:

- `WAITING_CUSTOMER_REPLY` - Waiting for customer response
- `WAITING_PARTS` - Waiting for replacement parts
- `SCHEDULING` - Scheduling conflict
- `OTHER` - Other reason (note required)

**Response (200):**

```json
{
  "id": 1001,
  "status": "on_hold",
  "on_hold_reason": "WAITING_PARTS",
  "message": "Ticket put on hold successfully"
}
```

**Behavior:**

- Status changes to `on_hold`
- `on_hold_reason` stored on ticket
- Note stored in audit_log
- Notification created for customer
- Audit log entry created

**Errors:**

- `400`: Invalid status transition or missing on_hold_reason
- `403`: Forbidden
- `404`: Ticket not found

---

### PUT /tickets/{id}/resume

Resume ticket from hold.

**Auth Required:** Yes (technician - assigned to ticket)

**Request Body:** Empty

**Response (200):**

```json
{
  "id": 1001,
  "status": "in_progress",
  "message": "Ticket resumed successfully"
}
```

**Behavior:**

- Status changes from `on_hold` → `in_progress`
- Notification created for customer
- Audit log entry created

**Errors:**

- `400`: Invalid status transition
- `403`: Forbidden
- `404`: Ticket not found

---

### PUT /tickets/{id}/pending-signoff

Set ticket to pending sign-off status.

**Auth Required:** Yes (technician - assigned to ticket)

**Request Body:**

```json
{
  "work_summary": "Replaced faulty power board (Part #PB-4521). Tested all functions OK."
}
```

**work_summary (required):** Summary of work performed before requesting sign-off.

**Response (200):**

```json
{
  "id": 1001,
  "status": "pending_signoff",
  "work_summary": "Replaced faulty power board (Part #PB-4521). Tested all functions OK.",
  "message": "Ticket set to pending sign-off"
}
```

**Behavior:**

- Status changes from `assigned`/`in_progress`/`on_hold` → `pending_signoff`
- `work_summary` stored on ticket
- Notification created for customer ("Work completed. Awaiting sign-off.")
- Audit log entry created

> [!IMPORTANT]
> **No /confirm Endpoint (per SOP):** Customer confirms "Fixed" via **message thread**. Technician reads confirmation and clicks **Close** (with or without signature). There is NO separate `/confirm` endpoint.

**Errors:**

- `400`: Invalid status transition or missing work_summary
- `403`: Forbidden
- `404`: Ticket not found

---

### PUT /tickets/{id}/cancel

Cancel ticket (reason required).

**Auth Required:** Yes (session)

**Rules (per SOP):**

- **Customer**: may cancel **only when status = `new`** and ticket belongs to own company.
- **Service Manager / System Admin (policy-based)**: may cancel when status ∈ {`assigned`, `in_progress`, `on_hold`, `pending_signoff`} with **reason required**.

**Request Body:**

```json
{
  "reason": "Customer requested cancellation"
}
```

**Response (200):**

```json
{
  "id": 1001,
  "status": "canceled",
  "message": "Ticket canceled successfully"
}
```

**Errors:**

- `400`: Cannot cancel (not in 'new' status)
- `403`: Forbidden (not customer or not own ticket)
- `404`: Ticket not found

---

### PUT /tickets/{id}/close

Close ticket.

**Auth Required:** Yes (technician - assigned to ticket)

**Request Body (Option A - Onsite with customer present):**

```json
{
  "resolution_type": "onsite",
  "signature_attachment_id": 15,
  "work_summary": "Replaced faulty power board (Part #PB-4521). Tested all functions OK."
}
```

**Request Body (Option B - Onsite, customer not present → pending signoff):**

```json
{
  "resolution_type": "onsite",
  "pending_signoff": true,
  "work_summary": "Replaced faulty power board (Part #PB-4521). Tested all functions OK."
}
```

**Request Body (Option C - Remote resolution):**

```json
{
  "resolution_type": "remote",
  "work_summary": "Guided customer through controller reset procedure."
}
```

**work_summary (required):** Summary of work performed, including parts replaced.

**Response (200 - Closed):**

```json
{
  "id": 1001,
  "status": "closed",
  "resolution_type": "onsite",
  "work_summary": "Replaced faulty power board (Part #PB-4521). Tested all functions OK.",
  "closed_at": "2026-01-23T18:00:00Z",
  "message": "Ticket closed successfully"
}
```

**Response (200 - Pending signoff):**

```json
{
  "id": 1001,
  "status": "pending_signoff",
  "resolution_type": "onsite",
  "work_summary": "Replaced faulty power board (Part #PB-4521). Tested all functions OK.",
  "message": "Ticket pending customer sign-off"
}
```

**Behavior:**

- `resolution_type = "remote"`: Closes immediately (no signature required)
- `resolution_type = "onsite"`:
  - If `signature_attachment_id` provided: Closes immediately (signature photo uploaded)
  - If `pending_signoff = true`: Sets status to `pending_signoff` (customer will confirm)
  - If neither: Returns 400 error
- `work_summary` stored on ticket
- Notification created for customer
- Audit log entry created

**Errors:**

- `400`: Invalid data, missing work_summary, or onsite without signature/pending_signoff
- `403`: Forbidden
- `404`: Ticket not found

---

### PUT /tickets/{id}/priority

Override ticket priority.

**Auth Required:** Yes (service_manager, system_admin only)

**Request Body:**

```json
{
  "priority": "critical",
  "note": "Escalated per customer request - production line down"
}
```

**Response (200):**

```json
{
  "id": 1001,
  "priority": "critical",
  "message": "Priority updated successfully"
}
```

**Behavior:**

- Priority changed
- Due dates recalculated
- Notification created for assigned technician
- Audit log entry created

**Errors:**

- `400`: Invalid priority value
- `403`: Forbidden (not manager/admin)
- `404`: Ticket not found

---

## Message Endpoints

> [!IMPORTANT]
> **Message Access Rules (per SOP Table 14):**
>
> - **Customer (status=New):** Cannot POST messages (ticket not yet claimed). GET returns empty list.
> - **Customer (status!=New):** Can POST/GET messages on own tickets.
> - **Technician (assigned):** Can POST/GET messages on assigned tickets.
> - **Technician (unclaimed):** **403 Forbidden** for both GET and POST.
> - **Manager:** Can GET messages for any ticket in org (read-only oversight), cannot POST.

### GET /tickets/{id}/messages

List messages for ticket.

**Auth Required:** Yes (Any role with ticket access)

**Query Parameters:**

- `page`: Page number
- `limit`: Items per page

**Response (200):**

```json
{
  "data": [
    {
      "id": 501,
      "ticket_id": 1001,
      "content": "Can you confirm when the error first appeared? See attached guide.",
      "sender": {
        "id": 10,
        "full_name": "Mike Technician",
        "role": "technician"
      },
      "attachments": [
        {
          "id": 3,
          "file_name": "troubleshoot_guide.jpg",
          "download_url": "/api/attachments/3/download",
          "file_type": "image/jpeg",
          "file_size": 150000
        }
      ],
      "created_at": "2026-01-23T14:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

**Errors:**

- `403`: Forbidden (no ticket access)
- `404`: Ticket not found

---

### POST /tickets/{id}/messages

Send message on ticket.

**Auth Required:** Yes (customer - own tickets, technician - assigned tickets)

**Request Body:**

```json
{
  "content": "The error started after power outage yesterday. See attached photo.",
  "attachments": [
    {
      "file_name": "error_detail.jpg",
      "file_type": "image/jpeg",
      "file_size": 280000
    }
  ]
}
```

**Response (201):**

```json
{
  "id": 502,
  "ticket_id": 1001,
  "content": "The error started after power outage yesterday. See attached photo.",
  "sender_id": 1,
  "created_at": "2026-01-23T15:00:00Z",
  "attachments": [
    {
      "id": 4,
      "file_name": "error_detail.jpg",
      "download_url": "/api/attachments/4/download",
      "file_type": "image/jpeg",
      "file_size": 280000
    }
  ]
}
```

**Behavior:**

- Message created
- Attachments linked to message (inline)
- Notification created for recipient
- Audit log entry created (ticket.message_added)
- Does NOT change ticket status

**Errors:**

- `400`: Validation error (empty content)
- `403`: Forbidden (no ticket access)
- `404`: Ticket not found

---

## Attachment Endpoints

### POST /tickets/{id}/attachments

Upload attachment to ticket (ticket-level).

**Auth Required:** Yes (customer - own tickets, technician - assigned tickets)

**Request Body (multipart/form-data):**

```
file: [binary file]
attachment_type: "problem_photo" | "fixed_photo" | "signature" | "other"
```

**attachment_type values:**

- `problem_photo` - Customer uploads at ticket creation
- `fixed_photo` - Technician uploads after resolution
- `signature` - Photo of signed service form (for onsite closure)
- `other` - General attachments, message inline attachments

**Response (201):**

```json
{
  "id": 5,
  "ticket_id": 1001,
  "file_name": "machine_fixed.jpg",
  "download_url": "/api/attachments/5/download",
  "file_type": "image/jpeg",
  "file_size": 320000,
  "attachment_type": "fixed_photo",
  "uploaded_by": 10,
  "created_at": "2026-01-23T16:00:00Z"
}
```

**Behavior:**

- `message_id` = NULL (ticket-level attachment)
- Audit log entry created

**Errors:**

- `400`: Invalid file or attachment_type
- `403`: Forbidden (no ticket access)
- `404`: Ticket not found
- `413`: File too large (max 10MB)

---

### GET /tickets/{id}/attachments

List all attachments for ticket.

**Auth Required:** Yes (Any role with ticket access)

**Response (200):**

```json
{
  "data": [
    {
      "id": 1,
      "ticket_id": 1001,
      "message_id": null,
      "file_name": "error_screen.jpg",
      "download_url": "/api/attachments/1/download",
      "file_type": "image/jpeg",
      "file_size": 245000,
      "attachment_type": "problem_photo",
      "uploaded_by": 1,
      "uploader_name": "John Doe",
      "created_at": "2026-01-23T12:00:00Z"
    },
    {
      "id": 3,
      "ticket_id": 1001,
      "message_id": 501,
      "file_name": "troubleshoot_guide.jpg",
      "download_url": "/api/attachments/3/download",
      "file_type": "image/jpeg",
      "file_size": 150000,
      "attachment_type": "other",
      "uploaded_by": 10,
      "uploader_name": "Mike Technician",
      "created_at": "2026-01-23T14:00:00Z"
    }
  ],
  "total": 2
}
```

---

> [!IMPORTANT]
> **No Attachment Delete (MVP Compliance):** There is NO `DELETE /attachments/{id}` endpoint. Attachments (especially signatures) are evidence and cannot be deleted to preserve compliance and audit trail.

## Notification Endpoints

### GET /notifications

List notifications for current user.

**Auth Required:** Yes (Any role)

**Query Parameters:**

- `unread_only`: Filter unread only (true/false)
- `type`: Filter by type
- `page`: Page number
- `limit`: Items per page

**Response (200):**

```json
{
  "data": [
    {
      "id": 101,
      "user_id": 1,
      "ticket_id": 1001,
      "type": "ticket_assigned",
      "title": "Technician Assigned",
      "message": "Technician Mike has claimed your ticket.",
      "is_read": false,
      "created_at": "2026-01-23T13:00:00Z",
      "ticket": {
        "id": 1001,
        "subject": "CNC Machine Error",
        "status": "assigned"
      }
    }
  ],
  "total": 5,
  "unread_count": 3,
  "page": 1,
  "limit": 20
}
```

---

### GET /notifications/count

Get unread notification count.

**Auth Required:** Yes (Any role)

**Response (200):**

```json
{
  "unread_count": 5
}
```

---

### PUT /notifications/{id}/read

Mark notification as read.

**Auth Required:** Yes (Any role - own notifications only)

**Response (200):**

```json
{
  "id": 101,
  "is_read": true,
  "message": "Notification marked as read"
}
```

**Errors:**

- `403`: Forbidden (not own notification)
- `404`: Notification not found

---

### PUT /notifications/read-all

Mark all notifications as read.

**Auth Required:** Yes (Any role)

**Response (200):**

```json
{
  "message": "All notifications marked as read",
  "marked_count": 5
}
```

---

### DELETE /notifications/{id}

Delete notification.

**Auth Required:** Yes (Any role - own notifications only)

**Response (200):**

```json
{
  "message": "Notification deleted successfully"
}
```

**Errors:**

- `403`: Forbidden
- `404`: Notification not found

---

## Audit Log Endpoints

### GET /tickets/{id}/timeline

Get ticket timeline (public audit log).

**Auth Required:** Yes (Any role with ticket access)

**Response (200):**

```json
{
  "data": [
    {
      "id": 1001,
      "action": "ticket.created",
      "actor": {
        "id": 1,
        "full_name": "John Doe"
      },
      "target_type": "ticket",
      "target_id": 1001,
      "old_values": null,
      "new_values": { "status": "new" },
      "note": null,
      "created_at": "2026-01-23T12:00:00Z"
    },
    {
      "id": 1002,
      "action": "ticket.claimed",
      "actor": {
        "id": 10,
        "full_name": "Mike Technician"
      },
      "target_type": "ticket",
      "target_id": 1001,
      "old_values": { "status": "new" },
      "new_values": { "status": "assigned", "assigned_to": 10 },
      "note": null,
      "created_at": "2026-01-23T13:00:00Z"
    },
    {
      "id": 1003,
      "action": "ticket.message_added",
      "actor": {
        "id": 10,
        "full_name": "Mike Technician"
      },
      "target_type": "ticket",
      "target_id": 1001,
      "old_values": null,
      "new_values": null,
      "note": "Technician message sent",
      "created_at": "2026-01-23T14:00:00Z"
    }
  ],
  "total": 3
}
```

**Note:** Only shows `visibility = 'public'` entries.

> [!WARNING]
> **TENANT LEAKAGE PREVENTION:** AUDIT_LOG is a global table (no company_id). This endpoint MUST verify ticket ownership (`ticket.company_id = current_user.company_id`) BEFORE querying audit_logs. Query pattern: JOIN from tenant-scoped ticket to audit_logs.

---

### GET /tickets/{id}/history

Get ticket history (alias for timeline).

**Auth Required:** Yes (Any role with ticket access)

> [!NOTE]
> This endpoint returns the same data as `/tickets/{id}/timeline`. It exists for backward compatibility.

**Response (200):** Same as GET /tickets/{id}/timeline

**Errors:**

- `403`: Forbidden (no ticket access, or technician pre-claim)
- `404`: Ticket not found

---

### GET /tickets/{id}/report

Download service report PDF.

**Auth Required:** Yes (Customer - own ticket, Technician - assigned, Manager, Admin)

**Response (200):**

```
Content-Type: application/pdf
Content-Disposition: attachment; filename="service_report_1001.pdf"

[binary PDF data]
```

**Report Contains:**

- Ticket details (ID, subject, description, priority, category)
- Customer info (name, company, contact)
- Technician info (name)
- Timeline of status changes
- Work summary
- Resolution type and date
- Signature (if onsite)

**Behavior:**

- PDF generated synchronously (no queue, per SOP Table 26)
- Only available when ticket status = 'closed'

**Errors:**

- `400`: Ticket not closed yet
- `403`: Forbidden (no ticket access)
- `404`: Ticket not found

---

### GET /admin/audit-log

Get system audit log (admin only).

**Auth Required:** Yes (system_admin only)

**Query Parameters:**

- `action`: Filter by action (e.g., ticket.created, user.updated)
- `target_type`: Filter by target type (ticket, user, company, category, settings)
- `target_id`: Filter by target ID
- `actor_id`: Filter by actor
- `visibility`: Filter by visibility (public/admin)
- `date_from`: Filter from date (YYYY-MM-DD)
- `date_to`: Filter to date (YYYY-MM-DD)
- `page`: Page number
- `limit`: Items per page

**Response (200):**

```json
{
  "data": [
    {
      "id": 5001,
      "action": "user.created",
      "actor": {
        "id": 1,
        "full_name": "System Admin"
      },
      "target_type": "user",
      "target_id": 5,
      "old_values": null,
      "new_values": { "email": "newuser@abc.com", "role": "technician" },
      "note": null,
      "ip_address": "192.168.1.100",
      "created_at": "2026-01-23T10:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "limit": 50
}
```

**Errors:**

- `403`: Forbidden (not system_admin)

---

## System Settings Endpoints

### GET /admin/settings

Get system settings.

**Auth Required:** Yes (system_admin only)

**Response (200):**

```json
{
  "polling_interval": 30,
  "email_enabled": false,
  "email_from": "noreply@ticketsystem.com",
  "sla_warning_hours": 2,
  "maintenance_mode": false,
  "max_file_size_mb": 10,
  "session_timeout_hours": 24
}
```

**Errors:**

- `403`: Forbidden (not system_admin)

---

### PUT /admin/settings

Update system settings.

**Auth Required:** Yes (system_admin only)

**Request Body:**

```json
{
  "polling_interval": 60,
  "email_enabled": true,
  "email_from": "notifications@ticketsystem.com",
  "sla_warning_hours": 4
}
```

**Response (200):**

```json
{
  "polling_interval": 60,
  "email_enabled": true,
  "email_from": "notifications@ticketsystem.com",
  "sla_warning_hours": 4,
  "maintenance_mode": false,
  "updated_at": "2026-01-23T20:00:00Z"
}
```

**Behavior:**

- Settings updated
- Audit log entry created (settings.updated)

**Errors:**

- `400`: Validation error
- `403`: Forbidden (not system_admin)

---

## Dashboard Endpoints

### GET /technician/dashboard

Get technician's personal dashboard (technician only).

**Auth Required:** Yes (technician only)

**Response (200):**

```json
{
  "my_tickets": {
    "new": 5,
    "assigned": 3,
    "in_progress": 2,
    "on_hold": 1,
    "pending_signoff": 1
  },
  "closed_today": 2,
  "unassigned_pool": 5,
  "notifications_unread": 3
}
```

**Errors:**

- `403`: Forbidden (not a technician)

---

### GET /customer/dashboard

Get customer's dashboard (customer only).

**Auth Required:** Yes (customer only)

**Response (200):**

```json
{
  "my_tickets": {
    "new": 1,
    "assigned": 2,
    "in_progress": 1,
    "on_hold": 0,
    "pending_signoff": 1,
    "closed": 15
  },
  "tickets_created_this_month": 5,
  "notifications_unread": 2
}
```

**Errors:**

- `403`: Forbidden (not a customer)

---

### GET /dashboard/metrics

Get dashboard metrics.

**Auth Required:** Yes (service_manager, system_admin)

**Response (200):**

```json
{
  "unassigned": 5,
  "assigned": 3,
  "in_progress": 8,
  "on_hold": 2,
  "pending_signoff": 1,
  "closed_today": 4,
  "tickets_today": 7,
  "critical_tickets": 2,
  "high_tickets": 5,
  "medium_tickets": 8,
  "low_tickets": 3
}
```

**Errors:**

- `403`: Forbidden (not manager/admin)

---

### GET /dashboard/workload

Get technician workload.

**Auth Required:** Yes (service_manager, system_admin)

**Response (200):**

```json
{
  "data": [
    {
      "technician_id": 10,
      "technician_name": "Mike Technician",
      "assigned_count": 2,
      "in_progress_count": 3,
      "on_hold_count": 1,
      "closed_today": 2,
      "total_assigned": 6
    },
    {
      "technician_id": 11,
      "technician_name": "Sarah Technician",
      "assigned_count": 1,
      "in_progress_count": 2,
      "on_hold_count": 0,
      "closed_today": 1,
      "total_assigned": 3
    }
  ]
}
```

**Errors:**

- `403`: Forbidden (not manager/admin)

---

### GET /admin/dashboard

Get system admin dashboard.

**Auth Required:** Yes (system_admin only)

**Response (200):**

```json
{
  "companies": {
    "total": 10,
    "active": 9,
    "suspended": 1
  },
  "users": {
    "total": 45,
    "by_role": {
      "customer": 25,
      "technician": 15,
      "service_manager": 3,
      "system_admin": 2
    }
  },
  "tickets": {
    "total": 250,
    "active": 25,
    "closed": 220,
    "canceled": 5,
    "created_today": 7
  },
  "by_priority": {
    "critical": 2,
    "high": 5,
    "medium": 12,
    "low": 6
  },
  "by_status": {
    "new": 5,
    "assigned": 3,
    "in_progress": 10,
    "on_hold": 4,
    "pending_signoff": 3,
    "closed": 220,
    "canceled": 5
  },
  "recent_audit_log": [
    {
      "action": "user.created",
      "actor_name": "System Admin",
      "created_at": "2026-01-23T10:00:00Z"
    }
  ]
}
```

**Errors:**

- `403`: Forbidden (not system_admin)

---

## Error Codes

### HTTP Status Codes

| Code | Description                                          |
| ---- | ---------------------------------------------------- |
| 200  | OK - Request successful                              |
| 201  | Created - Resource created successfully              |
| 400  | Bad Request - Invalid input or validation error      |
| 401  | Unauthorized - Authentication required or failed     |
| 403  | Forbidden - Insufficient permissions                 |
| 404  | Not Found - Resource not found                       |
| 409  | Conflict - Resource already exists or state conflict |
| 413  | Payload Too Large - File size exceeds limit          |
| 422  | Unprocessable Entity - Semantic errors               |
| 429  | Too Many Requests - Rate limit exceeded              |
| 500  | Internal Server Error - Server error                 |
| 503  | Service Unavailable - Maintenance mode               |

### Error Response Format

```json
{
  "error": "error_code",
  "message": "Human readable error message",
  "details": {
    "field": "Additional error details"
  }
}
```

### Common Error Codes

| Error Code                  | Description                                   |
| --------------------------- | --------------------------------------------- |
| `invalid_credentials`       | Email or password incorrect                   |
| `account_suspended`         | User account is suspended                     |
| `email_exists`              | Email already registered                      |
| `weak_password`             | Password does not meet security requirements  |
| `invalid_token`             | Session token is invalid or expired           |
| `insufficient_permissions`  | User lacks required role/permission           |
| `resource_not_found`        | Requested resource does not exist             |
| `invalid_status_transition` | Cannot transition to that status              |
| `ticket_already_claimed`    | Ticket has been claimed by another technician |
| `invalid_file_type`         | Uploaded file type not allowed                |
| `file_too_large`            | File size exceeds maximum allowed             |
| `maintenance_mode`          | System is in maintenance mode                 |

---

## Data Models

### User

```typescript
interface User {
  id: number;
  company_id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: "customer" | "technician" | "service_manager" | "system_admin";
  is_active: boolean;
  created_at: string; // ISO 8601
  updated_at: string; // ISO 8601
}
```

### Company

```typescript
interface Company {
  id: number;
  name: string;
  address: string | null;
  contact_info: string | null;
  service_type: "software" | "hardware";
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
```

### Category

```typescript
interface Category {
  id: number;
  name: string;
  description: string | null;
  priority_default: "critical" | "high" | "medium" | "low";
  sort_order: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
```

### Ticket

```typescript
interface Ticket {
  id: number;
  company_id: number;
  customer_id: number;
  assigned_to: number | null;
  category_id: number;
  subject: string;
  description: string;
  work_summary: string | null; // Final summary of work performed
  priority: "critical" | "high" | "medium" | "low";
  status:
    | "new"
    | "assigned"
    | "in_progress"
    | "on_hold"
    | "pending_signoff"
    | "closed"
    | "canceled";
  on_hold_reason:
    | "WAITING_CUSTOMER_REPLY"
    | "WAITING_PARTS"
    | "SCHEDULING"
    | "OTHER"
    | null; // Required when status = on_hold
  resolution_type: "onsite" | "remote" | null;
  location_address: string; // Exact service address
  site_area: string; // Coarse label for pre-claim preview (no exact address)
  contact_phone: string;
  response_due_at: string | null;
  resolution_due_at: string | null;
  created_at: string;
  updated_at: string;
}
```

### Message

```typescript
interface Message {
  id: number;
  company_id: number; // Tenant isolation
  ticket_id: number;
  sender_id: number;
  content: string;
  created_at: string;
}
```

### Attachment

```typescript
interface Attachment {
  id: number;
  company_id: number; // Tenant isolation
  ticket_id: number;
  message_id: number | null; // If attached to message (inline)
  uploaded_by: number;
  file_name: string;
  download_url: string; // e.g. "/api/attachments/{id}/download" - requires auth
  file_type: string;
  file_size: number;
  attachment_type: "problem_photo" | "fixed_photo" | "signature" | "other";
  created_at: string;
}
```

> [!WARNING]
> `download_url` is an **authenticated endpoint**, NOT a public URL. Clients must include session cookie when requesting this URL.

### AuditLog

```typescript
interface AuditLog {
  id: number;
  actor_id: number;
  visibility: "public" | "admin";
  action: string;
  target_type: string | null;
  target_id: number | null;
  old_values: object | null;
  new_values: object | null;
  note: string | null;
  ip_address: string | null;
  created_at: string;
}
```

### Notification

```typescript
interface Notification {
  id: number;
  company_id: number; // Tenant isolation
  user_id: number;
  ticket_id: number | null;
  type:
    | "system"
    | "ticket_created"
    | "ticket_assigned"
    | "status_changed"
    | "message_received"
    | "sla_warning"
    | "pending_signoff"
    | "ticket_closed"
    | "ticket_canceled"
    | "priority_changed";
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}
```

---

## Status Transition Matrix

| Current Status               | Next Status       | Who Can Change | Endpoint                          | Conditions                                      |
| ---------------------------- | ----------------- | -------------- | --------------------------------- | ----------------------------------------------- |
| `new`                        | `canceled`        | Customer       | PUT /tickets/{id}/cancel          | Only from 'new'                                 |
| Any (except closed/canceled) | `canceled`        | Manager/Admin  | PUT /tickets/{id}/cancel          | Policy cancel (reason required)                 |
| `new`                        | `assigned`        | Technician     | PUT /tickets/{id}/claim           | First-claim-wins                                |
| `assigned`                   | `in_progress`     | Technician     | PUT /tickets/{id}/start           | Assigned to self                                |
| `assigned`                   | `pending_signoff` | Technician     | PUT /tickets/{id}/pending-signoff | Direct to pending (work done immediately)       |
| `in_progress`                | `on_hold`         | Technician     | PUT /tickets/{id}/hold            | Requires on_hold_reason                         |
| `on_hold`                    | `in_progress`     | Technician     | PUT /tickets/{id}/resume          | -                                               |
| `in_progress`                | `pending_signoff` | Technician     | PUT /tickets/{id}/pending-signoff | Work complete, awaiting sign-off                |
| `on_hold`                    | `pending_signoff` | Technician     | PUT /tickets/{id}/pending-signoff | Per SOP Table 7                                 |
| `in_progress`                | `closed`          | Technician     | PUT /tickets/{id}/close           | With signature_attachment_id (onsite) or remote |
| `on_hold`                    | `closed`          | Technician     | PUT /tickets/{id}/close           | With signature_attachment_id (onsite) or remote |
| `pending_signoff`            | `closed`          | **Technician** | PUT /tickets/{id}/close           | After customer confirms "Fixed" via message     |
| Any (except closed/canceled) | Priority change   | Manager/Admin  | PUT /tickets/{id}/priority        | service_manager or system_admin                 |

> [!IMPORTANT]
> **No Customer `/confirm` Endpoint (per SOP):** Customer confirms "Fixed" via **message thread**. Technician reads confirmation and clicks **Close**. There is NO separate `/confirm` endpoint for customers.

---

## Priority SLA (Due Dates)

> [!NOTE]
> SLA values are **configurable** via `system_settings`. The values below are **defaults** and may vary per deployment.

| Priority   | Response Due (default) | Resolution Due (default) |
| ---------- | ---------------------- | ------------------------ |
| `critical` | Configurable           | Configurable             |
| `high`     | Configurable           | Configurable             |
| `medium`   | Configurable           | Configurable             |
| `low`      | Configurable           | Configurable             |

**Behavior:**

- `response_due_at` and `resolution_due_at` are calculated from `priority` + SLA settings at ticket creation.
- Manager can override priority, which recalculates due dates.

---

## File Upload Constraints

- **Max File Size:** 10MB
- **Allowed Types:** jpg, jpeg, png, pdf, doc, docx, txt
- **Attachment Types:**
  - `problem_photo`: Customer uploads at ticket creation
  - `fixed_photo`: Technician uploads after resolution
  - `signature`: Photo of signed service form (for onsite closure)
  - `other`: General attachments, message inline attachments

> [!WARNING]
> **Storage Security (MVP Constraint):**
>
> - `file_url` is an **internal path** (e.g., `/attachments/{id}/download`), NOT a public CDN URL.
> - All attachment downloads require **authenticated access** via session cookie.
> - Never expose guessable/public URLs. Never return `storage_key` to clients.

---

## Rate Limiting

> See [Security Notes](#security-notes) for resolved rate limit thresholds.

**Response Headers (when limit applied):**

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642948800
```

---

## WebSocket (Phase 2 - Future)

Real-time notifications via WebSocket (not implemented in Phase 1).

**Endpoint:** `wss://api.ticketsystem.com/ws`
**Protocol:** Session cookie is automatically included in WebSocket handshake
**Note:** Session must be established via regular HTTP before WebSocket connection

**Events:**

```typescript
// Server → Client
{
  event: "notification.new",
  data: Notification
}

{
  event: "ticket.updated",
  data: { ticket_id: number, changes: object }
}

{
  event: "message.new",
  data: Message
}
```

---

## Notification Triggers (In-App Only)

| Trigger                        | Action              | Recipients                             |
| ------------------------------ | ------------------- | -------------------------------------- |
| Ticket created                 | Create notification | All technicians **in same company**    |
| Ticket claimed                 | Create notification | Customer                               |
| Status changed                 | Create notification | Customer                               |
| Message posted (tech→customer) | Create notification | Customer                               |
| Message posted (customer→tech) | Create notification | Assigned Technician                    |
| On Hold                        | Create notification | Customer (includes on_hold_reason)     |
| Pending Sign-Off               | Create notification | Customer ("Work completed. Sign-off.") |
| Ticket closed                  | Create notification | Customer ("Report available.")         |
| Priority changed               | Create notification | Assigned Technician                    |
| Ticket canceled                | Create notification | All technicians **in same company**    |

**Implementation:** In-app notifications only (per SOP). Polling every 30s. No email notifications in Phase 1.

---

## Security Notes

1. **SQL Injection:** All queries MUST use parameterized statements
2. **No SELECT \***: Explicitly list required columns only
3. **Character Set:** `utf8mb4` mandatory for MySQL
4. **Password Hashing:** Use bcrypt with appropriate cost factor
5. **CSRF Protection:** Required for ALL state-changing requests (POST/PUT/DELETE)
6. **Rate Limiting:**
   - Login: 5 attempts/min per IP+account
   - Create ticket: 10/hour per account
   - General API: 100 requests/min per session
7. **Database Port:** MySQL on port 3636 (internal only, not exposed)
8. **Session Security:** HttpOnly, Secure, SameSite=Lax cookies

---

## OpenAPI/Swagger

OpenAPI 3.0 specification available at:

```
https://api.ticketsystem.com/swagger.json
```

Interactive documentation:

```
https://api.ticketsystem.com/docs
```

---

## Support

For API issues or questions, contact: api-support@ticketsystem.com
