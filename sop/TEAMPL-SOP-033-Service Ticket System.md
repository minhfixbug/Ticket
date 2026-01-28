## 1. EXECUTIVE SUMMARY

This document is the SOP and BPD for the Service Ticket System (STS), defining the end-to-end workflow, technical requirements, and operating procedures from ticket submission to closure.

## 1.1 Document Objectives

- Standardize how tickets are created, handled, and closed.

- Clarify roles and responsibilities for customers, technicians, and managers/admins.

- Document the end-to-end workflow and core business rules for field service operations.

- Provide the key technical requirements for development and integration.

- Support consistent service quality and verifiable customer confirmation records.

## 1.2 Key Highlights

| Aspect | Details |
| --- | --- |
| Target Users | Customers (authenticated), Field Technicians, Service Managers. |
| System Type | Web Application (Responsive Design for Field Use). |
| Key Features | Ticket submission, technician claim (Unassigned Pool), on-site/remote service, paper sign-off evidence (upload photo/scan), service reports. |
| Authentication | Required - Customer login for individual tracking and history. |
| Expected Benefits | Faster response times, improved tracking, professional documentation, customer satisfaction. |

# 2. PURPOSE

The purpose of this document is to establish a standardized framework for the Service Ticket System that ensures:

- Efficient handling of customer service requests from submission to resolution.

- Clear communication channels between customers and service teams.

- Accurate tracking and documentation of all service activities.

- Professional service delivery with verifiable completion records.

- Basic visibility for service improvement and resource planning (via audit log and service reports).

- Customer-specific service history for personalized support.

# 3. SCOPE

## 3.1 In Scope

This document covers the following:

- Customer ticket submission portal (authenticated access).

- Problem categorization and description.

- Photo and documentation upload.

- Customer sign-off on paper with photo/scan uploaded as evidence.

- Automated service report generation.

- Service history (audit log and service reports).

- Customer notification system.

## 3.2 Out of Scope

- Asset/machine selection from inventory list.

- Manager dispatch/assignment workflow (direct to technician).

- Billing and invoicing (handled by separate system).

- Parts inventory management.

- Warranty claim processing.

- Third-party contractor management.

Note: For now, customers will describe the issue without choosing from an asset list.

## 3.3 Customer Coverage

| Customer Type | Access Level | Features |
| --- | --- | --- |
| Registered Customers | Full Access (Login Required). | Submit tickets, view history, track status, view notifications. |
| Contract Customers (Future) | Priority Access. | All features + Priority routing + SLA guarantees. |
| New Customers | Registration Required. | Must create account before submitting tickets. |

# 4. SYSTEM ARCHITECTURE

## 4.1 Architecture Overview

The Service Ticket System is a web-based application. Customers use a customer portal, and technicians use a dedicated technician portal (responsive for tablet/laptop field use). All access requires authentication to keep customer records and service history separated and traceable.

## 4.2 Tech Stack

### 4.2.1 Backend

- Language: Python

- Framework: Flask (API-first) with modular Blueprints.

- ORM: SQLAlchemy.

- Database migrations: Alembic (via Flask-Migrate).

- Validation: Pydantic for request/response schemas (strict input validation).

- Authentication: Session-based authentication using secure HttpOnly cookies.

- Library: Flask-Login.

- Session cookie settings: HttpOnly, Secure, SameSite=Lax (or Strict if compatible with flows).

- CSRF protection required for all state-changing requests (including HTMX requests).

- Authorization: RBAC + object-level access control (tenant isolation by company_id on every query).

### 4.2.2 Frontend

- Rendering: Server-rendered Jinja templates.

- Interactivity: HTMX for partial updates (inbox refresh, message thread updates, notification feed).

- UI framework: Bootstrap 5.

### 4.2.3 Environment, Development, CI/CD

- Local development (MVP): Python venv + MySQL 8.0+ (preferred).

- Runtime: Gunicorn behind Nginx reverse proxy.

- Configuration: environment variables (.env for local only).

- Target deployment (MVP): Deploy under an existing company domain as a subdomain (example: app.tempusent.com) via Nginx reverse proxy on a single VM.

## 4.3 System Components

| Component | Description | Technology |
| --- | --- | --- |
| Customer Portal | Web interface for ticket submission and tracking. | Server-rendered web UI (Jinja templates) + HTMX + Bootstrap 5. |
| Technician Portal | Web interface for field service operations. | Server-rendered web UI (Jinja templates) + HTMX + Bootstrap 5. |
| Admin Dashboard | Management and reporting interface. | Server-rendered web UI (Jinja templates) + HTMX + Bootstrap 5. |
| Backend API | Business logic and data processing. | Python Flask (API-first) + SQLAlchemy ORM + Alembic/Flask-Migrate + Pydantic validation + Session-based auth (Flask-Login) + CSRF protection + RBAC. |
| Database | Data storage for tickets and customers. | MySQL 8.0+ (InnoDB, utf8mb4) with schema migrations via Alembic/Flask-Migrate. |
| File Storage | Photos, documents, and sign-off evidence. | Local storage on server (persistent folder). Store file metadata in the Attachments table. Enforce access control at download endpoints |
| Notification Service | Web app notifications. | In-app notifications (DB-backed) only. |

## 4.3 System Architecture Diagram

## ![](TEAMPL-SOP-033-Service Ticket System.clean.media/image_001.png)

# 5. DEFINITIONS AND GLOSSARY

## 5.1 Key Terms

| Term | Definition |
| --- | --- |
| STS | Service Ticket System - the software application for managing service requests. |
| Ticket | A service request submitted by a customer describing an issue requiring attention. |
| Customer | An authenticated user who submits service tickets and receives service. |
| Company | The tenant boundary for multi-tenant isolation. All tenant-scoped records (tickets, messages, attachments, notifications, users) are associated to a single company_id. |
| Audit Log | Immutable timeline of ticket lifecycle and key actions (e.g., created, claimed, status changes, message posted, attachment uploaded, report generated). Used for traceability and reporting. |
| Technician | Field service personnel who perform on-site repairs and maintenance. |
| Service Report | Auto-generated document summarizing work performed with photos. |
| Signature | Customer's paper signature confirming service completion. |
| Problem Category | Classification of issue type for routing and reporting. |

## 5.2 Problem Categories

| Category | Description | Priority |
| --- | --- | --- |
| Equipment Failure | Machine or equipment not functioning. | High |
| Maintenance | Scheduled or preventive maintenance. | Medium |
| Installation | New equipment setup or configuration. | Medium |
| Inspection | Safety or compliance inspection. | Low |
| Consultation | Technical advice or assessment. | Low |
| Emergency | Critical issue requiring immediate response. | Critical |

NOTE: Target Response SLA is measured from ticket submission (NEW) to first internal acknowledgement or first response posted in the ticket conversation thread (whichever happens first). Resolution timelines are tracked separately.

## 5.3 Ticket Status

| Status | Description | Next Possible Status |
| --- | --- | --- |
| New | Ticket created successfully and waiting in Unassigned Pool for a technician to claim. | Assigned, Canceled |
| Assigned | Technician has claimed/accepted the ticket (first acknowledgement). | In Progress, On Hold, Pending Sign-Off, Canceled |
| In Progress | Technician actively working (remote or on-site). | On Hold, Pending Sign-Off, Canceled |
| On Hold | Paused with reason: Waiting Customer Reply / Waiting Parts / Scheduling / Other. | In Progress, Pending Sign-Off, Canceled |
| Pending Sign-Off | Work completed, waiting for customer sign-off (on-site paper signature OR remote confirmation). | Closed, Canceled |
| Closed | Completed with customer sign-off recorded; report generated. | Final |
| Canceled | Canceled by Customer (only while New) or by policy (with reason). | Final |

# 6. USER ROLES AND RESPONSIBILITIES

## 6.1 Role Definitions

### 6.1.1 Customer

| Description | Authenticated user who requires service and submits tickets. |
| --- | --- |
| Access Level | Customer Portal (Login/Register Required). |
| Responsibilities | Register and maintain account information.
Submit accurate and detailed service requests.
Provide photos and documentation of issues.
Be available for scheduled service appointments.
Review completed work and provide paper signature. |
| System Capabilities | Create and manage account.
Submit new service tickets.
Upload photos and documents.
Track ticket status in real-time.
View service history.
Provide paper signature. |

### 6.1.2 Field Technician

| Description | Field service personnel who perform on-site service and repairs. |
| --- | --- |
| Access Level | Technician Web Portal. |
| Responsibilities | View and claim tickets from the Unassigned Pool, then acknowledge and handle claimed tickets.
Travel to customer site promptly.
Perform professional repair/service work.
Document work with photos (before/after).
Obtain customer paper signature upon completion.
Mark Closed upon finish work.
Maintain professional conduct and appearance. |
| System Capabilities | View Unassigned Pool and claimed tickets with preview only.
Update ticket status.
Capture and upload photos.
Record work performed and upload evidence attachments.
Obtain customer paper signature on paper form; upload photo/scan of signed paper as evidence attachment.
Generate service completion report. |

### 6.1.3 Service Manager

| Description | Oversee service operations and technician performance. |
| --- | --- |
| Access Level | Admin Dashboard |
| Responsibilities | Monitor overall ticket queue.
Handle escalated issues and customer complaints.
Review service reports and quality metrics.
Ensure customer satisfaction. |
| System Capabilities | View all tickets across all statuses.
Override ticket priorities.
Access all service reports.
View technician status.
Access operational dashboard and reports (system configuration is reserved for System Administrator). |

### 6.1.4 System Administrator

| Description | IT staff responsible for system maintenance and configuration. |
| --- | --- |
| Access Level | Super Admin |
| Responsibilities | Manage user accounts and access rights.
Configure system settings and workflows.
Monitor system performance.
Manage problem categories.
Handle technical issues.
Maintain data backups and security. |
| System Capabilities | Full system configuration access.
User management.
Category and workflow configuration.
Integration management.
Database administration. |

# 7. PROCESS OVERVIEW

| Phase | Actor | Key Activities | Output |
| --- | --- | --- | --- |
| 1: Request | Customer | Login, select problem, describe issue, upload photos, submit. | New ticket created in system |
| 2: Execution | Technician | View Unassigned Pool / receive new-ticket notification, claim ticket, coordinate schedule, travel (optional), perform repair/service, document work. | Issue resolved, work documented |
| 3: Closure | Technician + Customer | Photo of fixed, paper signature, close ticket. | Closed ticket, service report generated |

# 8. DETAILS PROCEDURE

## 8.1 Phase 1: Request Phase (Customer)

Purpose: Enable customers to submit service requests with detailed issue information.

Trigger: Customer experiences an issue requiring service.

Preconditions: Customer has a registered account and is logged in.

| Step | Action | Description | System Response |
| --- | --- | --- | --- |
| 1 | Login to Portal | Customer accesses the Service Ticket Portal and logs in with registered credentials. | Authenticate user, display dashboard |
| 2 | Initiate New Ticket | Click "New Ticket" button. | Display ticket submission form |
| 3 | Select Problem Type | Choose problem category from dropdown (Equipment Failure, Maintenance, etc.). | Show category-specific fields, set priority |
| 4 | Enter Description | Provide detailed description of the issue, including symptoms and affected area. | Validate minimum character count |
| 5 | Upload Photos | Take or upload photos showing the issue (Required for faster and clearer diagnosis). | Accept images, preview thumbnails |
| 6 | Confirm Location | Verify or update service location from account profile. | Display address, allow edit if needed |
| 7 | Review & Submit | Review ticket summary and click "Submit" | Create ticket with status New and place it into the Unassigned Pool. Send in-app confirmation to the customer and notify technicians (in-app) that a new ticket is available to claim. |

Business Rule: Customer login is REQUIRED to submit tickets. This ensures proper tracking of customer-specific service history and enables personalized service delivery.

## 8.2 Phase 2: Execution Phase (Technician)

Purpose: Enable technicians to receive, travel to or provide remote guidance, and perform service.

Trigger: A ticket is created in the Unassigned Pool (status New) or already claimed by the technician (status Assigned).

Preconditions: The technician is logged in and available. The ticket is visible in the Unassigned Pool or in the technician’s claimed list (Assigned).

A. Initial Assessment

| Step | Action | Description | System Response |
| --- | --- | --- | --- |
| 1 | Receive Alert | Technician receives an in-app notification that a new ticket is available to claim (and/or sees it in the Unassigned Pool). | Send notification, update dashboard |
| 2 | View Preview (Pre-Claim) | Open ticket preview to view: Ticket ID, Category, Priority, short description, created time, site(no exact address), attachments count. Do NOT show customer PII, exact address, photos, or message thread before claim. | Display preview + “Claim” button. Hide/disable Comment/Message, attachment download, and full customer details until claimed |
| 3 | Acknowledge | If ticket is New, technician clicks Claim → system assigns the ticket to this technician and sets status to Assigned (records claimed time). Technician then acknowledges and proceeds. | Change Status to ASSIGNED; Record technician_id; Send in-app notification to customer. Ticket is removed/greyed out from Unassigned Pool for other technicians; they cannot open or act on it. System unlocks full details + attachments + message thread only for the claiming technician (and Service Manager per RBAC). |
| 4 | Determine Path | After Claim, technician reviews full details (description/photos/location) and chooses Remote (Section B) or On-site (Section C) | Enable “Message/Comment” and status actions only when ticket is assigned to the current technician (or Service Manager override). |

B. Execution - Case 1: Remote Resolution

| Step | Action | Description | System Response |
| --- | --- | --- | --- |
| B.1 | Send Guidance | Technician sends a message (guide/solution) via the Comment section to the Customer | Send in-app notification to Customer and log message. |
| B.2 | Update Resolution Type | Set resolution_type to “REMOTE” | Update Ticket metadata. |
| B.3 | Wait for confirm | Wait for customer feedback. If successful, proceed to Close. If fail, switch to Section C. | Update status to “ON_HOLD” with reason “Waiting Customer Reply”. |

C. Execution - Case 2: On-site Service

| Step | Action | Description | System Response |
| --- | --- | --- | --- |
| C.1 | Start Travel | Technician travels to customer site. | None – System stays in “ASSIGNED” status. |
| C.2 | Check-in / Diagnose | Arrive at site. Verify the issue physically. Update status to “IN_PROGRESS”. | Update Status to IN_PROGRESS; Set resolution_type to 'ON_SITE'. |
| C.3 | Perform Repair | Execute repair, replace parts, or maintenance work. | (None - Internal activity) |
| C.4 | Upload Evidence | Take photos of the result/report and upload to the ticket. | Save files to Attachments table; Record uploaded_at. |

## 8.3 Phase 3: Closure Phase (Technician + Customer)

Purpose: Formally complete the service with documentation and customer verification.

Trigger: Repair or service work is completed.

Preconditions: Issue has been resolved and customer is available for sign-off.

| Step | Action | Description | System Response |
| --- | --- | --- | --- |
| 1 | Capture "Fixed" Photo | Take photo(s) showing the completed repair or resolved issue. | Upload and attach to ticket. |
| 2 | Complete Work Summary | Enter final summary of work performed, including any parts replaced. | Save to ticket record. |
| 3 | Present to Customer | Show customer the completed work and explain what was done. | On-site activity. |
| 4 | Get Signature | Customer signs on the report paper; technician uploads a photo/scan of the signed paper as an evidence attachment. | None |
| 5 | Close Ticket | Choose "Closed " to finalize the service. | Update status to Closed, record timestamp. |
| 6 | Generate Service Report | System automatically generates comprehensive service report. | Create PDF; send in-app notification to customer; store records. |

Service Report Contents: Ticket ID, Customer info, Problem description, Work performed, Before/After photos, Parts used, Time on site, Technician name, Customer paper signature, Date/Time of completion.

# 9. USE CASES

## 9.1 Use Case: Submit Service Ticket

| Use Case ID | UC-STS-001 |
| --- | --- |
| Use Case Name | Submit Service Ticket |
| Primary Actor | Customer |
| Description | Customer logs in and submits a service request with problem details and photos. |
| Preconditions | 1. Customer has a registered account.
2. Customer is logged into the portal.
3. Customer has an issue requiring service. |
| Main Flow | 1. Customer navigates to "New Ticket".
2. Customer selects problem category.
3. Customer enters detailed description of the issue.
4. Customer uploads photos of the problem (Required).
5. Customer confirms service location.
6. Customer reviews the ticket summary and submits ticket.
7. System shows confirmation in the Customer Portal and creates an in-app notification that the ticket was submitted. |
| Alternative Flows | 2a. If Emergency selected: System flags as critical priority. |
| Postconditions | 1. Ticket created with unique ID.
2. Ticket added to Unassigned Pool and Technicians notified.
3. Customer sees confirmation and ticket number in the portal (in-app notification). |

## 9.2 Use Case: Provide Remote Guidance

| Use Case ID | UC-STS-002 |
| --- | --- |
| Use Case Name | Provide Remote Guidance (Remote Support) |
| Primary Actor | Technician |
| Secondary Actor | Customer |
| Description | Technician identifies a simple issue from the ticket description/photos and provides instructions via comments to resolve it without a site visit. |
| Preconditions | 1. Ticket is Assigned to the current technician (If ticket is New, technician must Claim first).
2. After Claim, technician has reviewed full details/photos and determined it is solvable remotely.
3. After Claim, System displays full ticket details and enables message thread. |
| Main Flow | 1. If ticket is in New: Technician clicks Claim → system sets status to Assigned and assigns the ticket to this technician.
2. Technician selects "Add Comment".
3. Technician enters detailed troubleshooting steps (e.g., "Check power cable", "Restart device").
4. Technician updates status to "On Hold" with reason "Waiting Customer Reply".
5. System sends in-app notification to Customer with the guidance.
6. Customer follows the instructions and confirms resolution by replying: "Fixed" / "It worked".
7. Technician reviews the confirmation.
8. Technician closes the ticket by updating status to "Closed".
9. System generates service report and publishes it to Customer Portal immediately. |
| Alternative Flows | If customer replies "Still not working":
1. Technician updates status to "In Progress".
2. Technician proceeds to UC-STS-003 (Perform On-site Service). |
| Postconditions | 1. Ticket status is "Closed".
2. Resolution Type is recorded as "Remote Guidance".
3. Service report is generated and available in Customer Portal. |

## 9.3 Use Case: Perform On-Site Service

| Use Case ID | UC-STS-003 |
| --- | --- |
| Use Case Name | Perform On-Site Service |
| Primary Actor | Technician |
| Description | Technician travels to site, performs repair, and documents work |
| Preconditions | 1. Technician is logged into the portal.
2. Ticket status is "New" (in Unassigned Pool) OR "Assigned" (claimed by the current technician). |
| Main Flow | 1. Technician sees a new ticket with preview in the Unassigned Pool (and/or receives a notification) and claims it if needed.
2. Technician reviews ticket details.
3. Technician coordinates with customer to finalize the visit schedule.
4. Technician acknowledges and starts travel.
5. Technician diagnoses issue and performs repair.
6. Technician documents work performed.
7. Technician captures photo of completed work. |
| Alternative Flows | 6a. If parts needed: Place ticket On Hold, order parts.
6b. If cannot resolve: Escalate to senior technician. |
| Postconditions | 1. Issue resolved.
2. Work documented with notes and photos.
3. Ticket ready for closure. |

## 9.4 Use Case: Close Ticket with Customer Sign-off

| Use Case ID | UC-STS-004 |
| --- | --- |
| Use Case Name | Close Ticket with Customer Sign-off |
| Primary Actor | Technician, Customer |
| Description | Complete service engagement with customer verification and report generation. |
| Main Flow | 1. Technician presents completed work to customer.
2. Customer inspects the repair/service.
3. Technician requests paper signature.
4. Customer signs on the report paper; technician uploads a photo/scan of the signed paper as an evidence attachment.
5. Technician taps "Close" on the ticket.
6. System generates service report.
7. Report is automatically generated on Customer Portal .
8. System updates ticket status to Closed. |
| Business Rules | Paper signature is REQUIRED for On-site service closure (customer present).
For Remote Guidance closure, ticket can be closed after customer confirms “Fixed” in-app.
Service report is auto-generated upon ticket closure and is available immediately on the Customer Portal with an in-app notification. |
| Postconditions | 1. Ticket status is "Closed".
2. Service report generated and available in Customer Portal.
3. Customer signed the paper report; signed paper photo/scan uploaded as evidence attachment. |

# 10. EXCEPTION HANDLING

| Exception | Scenario | Resolution |
| --- | --- | --- |
| Parts Not Available | Repair requires parts not on hand. | Set ticket status to On Hold with reason “Waiting Parts”, record ETA (if known), and schedule follow-up visit once parts arrive. |
| App/System Down | Web app or system unavailable. | Complete service, document manually, enter into system when available. |

# 11. ROLE-BASED ACCESS CONTROL

| Permission | Customer | Technician | Svc Mgr | Sys Admin |
| --- | --- | --- | --- | --- |
| Submit tickets | ✓ | X | ✓ | ✓ |
| View own tickets / history | ✓ | ✓ | ✓ | ✓ |
| View Unassigned Pool | X | ✓ | ✓ | ✓ |
| View all tickets | X | X | ✓ | ✓ |
| Edit ticket content | ✓ | X | ✓ | ✓ |
| Update ticket status / Close | X | ✓ | ✓ | ✓ |
| Generate / access reports | ✓ | ✓ | ✓ | ✓ |
| System configuration | X | X | X | ✓ |

# 12. SERVICE REPORT SPECIFICATION

The system automatically generates a service report upon ticket closure. The report contains the following sections:

## 12.1 Report Contents

| Section | Contents |
| --- | --- |
| Header | Company logo, Report title, Ticket ID, Date generated |
| Customer Information | Customer name, Company (if applicable), Address, Contact number |
| Service Request | Problem category, Description submitted, Photos uploaded by customer |
| Service Timeline | Ticket created time, Technician claimed/assigned time, Work start time, Travel start time, Completion time, Closed time (required) |
| Technician Details | Technician name, ID, Contact number |
| Work Performed | Detailed description of work, Parts used (if any), Recommendations |
| Footer | Terms and conditions, Warranty information, Customer support contact |

## 12.2 Report Delivery

- Generated automatically within 1 minute of ticket closure.

- Format: PDF document.

- Available for immediate view and download on Customer Portal.

- Notification: Customer receives an in-app alert upon generation.

- Stored in customer's service history (audit log).

- Accessible to customer via portal login.

- Retained for minimum 2 years.

# 13. IMPLEMENTATION PLAN

## 13.1 Implementation Phases

| Phase | Activities | Deliverables | Duration |
| --- | --- | --- | --- |
| 1: Planning | Requirements, design, architecture | Requirements doc, UI/UX designs, tech specs | N/A |
| 2: Core Dev | Customer portal, ticket workflow | Customer web portal, database, basic ticket flow | N/A |
| 3: Tech Portal | Technician portal development | Technician web portal (responsive for tablet/laptop), attachment upload for photos/evidence. | N/A |
| 4: Integration | Notifications, reports | In-app notifications, PDF generation, paper sign-off evidence upload | N/A |
| 5: Testing | QA, UAT, performance testing | Test reports, bug fixes | N/A |
| 6: Deployment | Training, pilot, go-live | Trained users, production system | N/A |

## 13.2 Delivery Roadmap

| Area | A (Backend/Infra) | B (Frontend/Product) |
| --- | --- | --- |
| Foundation Core | Implement ERD-based models.
Create migrations and seed data for roles and categories.
Implement RBAC guards and permission checks.
Implement ticket state machine and allowed transitions.
Implement atomic Claim flow first-claim-wins.
Implement Audit Log (ticket timeline) logging. | Build shared UI base layout and navigation.
Set up Bootstrap and UI styling conventions.
Set up HTMX patterns for modal confirm toast.
Implement standard empty error loading states.
Organize static assets and CSS structure. |
| Customer Portal | Login/logout flows. Password reset is Future.
Create ticket form category description attachments.
Ticket list and ticket detail views.
Customer thread customer-visible messages.
Remote confirmation flow if included in SOP.
View and download attachments.
View and download service report. |  |
| Technician Portal |  | Unassigned Pool page with filter and sort.
Claim ticket action.
Ticket detail page with actions by status.
On Hold reason UI and transitions.
Upload evidence attachments UI.
Close ticket flow on-site or remote per SOP. |
| Internal Portal (Manager) |  | Ticket search and filters
Report access UI.
Audit view read-only.
Policy actions cancel override only if SOP includes. |
| Notifications | Notifications table model and migrations.
Notification feed endpoints.
Trigger rules ticket created ticket claimed status changed report ready.
Unread read logic. | Bell icon UI.
Notifications list and unread badge.
Polling refresh behavior.
Empty error loading states. |
| Attachments (Direct Upload) | Direct upload endpoints handled by the application server.
Store attachment metadata.
Permission checks by role and ticket access. | Upload UI with progress and failure handling.
Attachment list preview download UI.
Use the same upload/download flow across all portals. |
| Service Report (PDF) | Report metadata model and storage.
Endpoints or links to access report.
Provide report data payload mapping from audit log (ticket timeline). | PDF template layout and content.
Report generation implementation (In-app, no worker/queue).
Report ready UX and view download placement. |
