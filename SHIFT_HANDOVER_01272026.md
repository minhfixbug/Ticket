# SHIFT HANDOVER REPORT
**Date:** 27/01/2026
**Topic:** Real-time Chat & Notifications, Avatar, Sign-off Flow

## 1. Những công việc, chức năng đã hoàn thành (Completed Features)

### Real-time Communication (Socket.IO)
- **Messaging System:**
  - Implemented backend WebSocket events (`join`, `leave`, `new_message`).
  - Built Chat UI for **Customer** and **Technician** Ticket Detail pages.
  - Real-time message broadcasting without page reload.
- **Notification System:**
  - Implemented Global Notification Bell & Badge.
  - Real-time Toast Notifications for:
    - New Ticket (to Technicians).
    - Ticket Claimed (to Customer & other Technicians).
    - Status Changes (to Customer).
    - Sign-off Request/Confirmation.
  - Dashboard Auto-refresh via WebSocket signals.

### Ticket Workflow & Logic
- **Customer Sign-off Flow:**
  - Technician completes ticket -> Status: `pending_signoff`.
  - Customer can **Confirm** (Status: `closed`) or **Reject** (Status: `in_progress`).
  - Strict policy: Technician cannot release ticket once claimed.
- **Global Claiming Policy (First-Claim-Wins):**
  - Updated logic: Technicians can claim tickets from **ANY** company if unassigned.
  - Real-time removal of ticket from other technicians' dashboards upon claim.

### User Profile
- **Avatar Management:**
  - Added `avatar_url` to Database.
  - Implemented Avatar Upload & Delete (stored locally in `static/uploads`).
  - Integrated Avatar display in Navbar, Dashboard, and Chat.

### Testing
- **Verification:**
  - Passed Full Functionality Test script covering full ticket lifecycle.
  - Verified cross-company claiming and real-time updates.
  - Cleaned up all test data.

---

## 2. Những API đã hoàn thiện (Finalized APIs)

### Authentication & Profile
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/avatar` | Upload user profile picture (Multipart form) |
| `DELETE` | `/auth/avatar` | Remove current avatar |

### Ticket Operations
| Method | Endpoint | Description |
|--------|----------|-------------|
| `PUT` | `/api/tickets/{id}/claim` | Claim ticket (Updated: Cross-company allowed) |
| `PUT` | `/api/tickets/{id}/signoff` | Customer confirm/reject completion |
| `GET` | `/api/tickets/{id}/messages` | Get chat history |
| `POST` | `/api/tickets/{id}/messages` | Send new chat message |

### Notifications
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/notifications` | List user notifications |
| `PUT` | `/api/notifications/read-all` | Mark all notifications as read |

---

## 3. Notes / Issues

---

## 4. Fixes & Improvements
- **Security Fix:** Removed `release_ticket` functionality. Technicians can no longer "unclaim" a ticket, enforcing a "Complete or Escalate" policy (escalation via Manager).
- **Socket.IO Load Order:** Fixed issue where chat functions failed because `initWebSocket` ran before `socket.io.js` was fully loaded.
- **Lint Errors:** Fixed false positive lint errors in Jinja templates (optional chaining).
- **Authentication:** Fixed Password Hashing mismatch in test data seed.

## 5. System Configuration Changes
- **Port Changed:** System default port changed from `5000` to `4444`.
- **New Base URL:** `http://localhost:4444`

