# Code Standards
## Service Ticket System

> **Updated:** 2026-02-23 | **Python 3.12 + Flask 3.1.2**

---

## General Principles

- **YAGNI** — Only implement what is needed now
- **KISS** — Prefer simple, readable solutions
- **DRY** — Extract shared logic into helpers/services

---

## File Naming

| Type | Convention | Example |
|---|---|---|
| Python modules | `snake_case.py` | `ticket_hold_interval.py` |
| HTML templates | `snake_case.html` | `ticket_detail.html` |
| SQL migrations | `NNN_descriptive_name.sql` | `014_add_user_email_verification.sql` |
| Config/env | `snake_case` | `env.example` |
| Docs | `kebab-case.md` | `code-standards.md` |
| JS/CSS files | `kebab-case.js/.css` | `ticket-detail.js` |

---

## Python Conventions

### SQLAlchemy Models

Use `mapped_column` with explicit type hints (SQLAlchemy 2.x style):

```python
from sqlalchemy.orm import Mapped, mapped_column

class Ticket(db.Model):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    assigned_to: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=TicketStatus.NEW,
        index=True,
    )
```

### Enums

Define Python `enum.Enum` classes in the same file as the model:

```python
import enum

class TicketStatus(enum.Enum):
    NEW = "new"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
```

Use `.value` when serializing: `self.status.value`

### Serialization (`to_dict`)

Every model must have a `to_dict()` method that excludes sensitive fields:

```python
def to_dict(self, include_relations: bool = False) -> dict:
    data = {
        "id": self.id,
        "status": self.status.value,
        "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
    }
    if include_relations:
        data["company"] = {"id": self.company.id, "name": self.company.name}
    return data
```

### Docstrings

Use Google-style docstrings:

```python
def verify_password(self, password: str) -> bool:
    """
    Verify a plaintext password against stored hash.

    Args:
        password: Plaintext password to verify

    Returns:
        True if password matches, False otherwise
    """
```

---

## Blueprint Structure

Each blueprint file follows this pattern:

```python
from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from app import db
from app.models.ticket import Ticket, TicketStatus

tickets_bp = Blueprint("tickets", __name__)

@tickets_bp.get("/tickets")
@login_required
def list_tickets():
    """List tickets filtered by role."""
    ...
    return jsonify({"items": [...], "total": total})
```

### Blueprint Registration (app/__init__.py)

```python
app.register_blueprint(tickets_bp, url_prefix="/api")
app.register_blueprint(admin_bp, url_prefix="/api/admin")
```

---

## API Response Format

### Success (single object)
```json
{"id": 1, "subject": "Issue title", "status": "new"}
```

### Success (list with pagination)
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "per_page": 20
}
```

### Error
```json
{"error": "Human-readable error message"}
```

### Status code conventions

| Scenario | Code |
|---|---|
| Success GET/PUT | 200 |
| Created POST | 201 |
| Validation error | 400 |
| Not authenticated | 401 |
| Insufficient role | 403 |
| Not found | 404 |
| Race condition | 409 |
| Server error | 500 |

---

## RBAC Pattern

Role checks are done manually inside route functions:

```python
from app.models.user import UserRole

@tickets_bp.post("/tickets")
@login_required
def create_ticket():
    if current_user.role != UserRole.CUSTOMER:
        return jsonify({"error": "Customers only"}), 403
    ...
```

Tenant isolation — always filter by `company_id`:

```python
tickets = Ticket.query.filter_by(company_id=current_user.company_id).all()
```

System admins bypass company filter:

```python
if current_user.role == UserRole.SYSTEM_ADMIN:
    tickets = Ticket.query.all()
else:
    tickets = Ticket.query.filter_by(company_id=current_user.company_id).all()
```

---

## Database Patterns

### Transactions

Wrap multi-step writes in try/except:

```python
try:
    db.session.add(ticket)
    db.session.add(audit_log)
    db.session.commit()
except Exception:
    db.session.rollback()
    return jsonify({"error": "Database error"}), 500
```

### Soft Deletes

Never hard-delete users or companies. Use `is_active = False`.

Tickets are never deleted (preserve audit evidence).

### Indexes

Index all columns used in WHERE/ORDER BY:
- `company_id` — tenant isolation
- `status` — ticket filtering
- `priority` — sorting
- `created_at` — recent-first ordering

---

## Error Handling

```python
@bp.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404
```

Use generic messages for authentication errors to prevent user enumeration:

```python
# Good
return jsonify({"error": "Invalid credentials"}), 401

# Bad — reveals which field failed
return jsonify({"error": "Email not found"}), 401
```

---

## File Upload Security

```python
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp", "pdf"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
```

Filenames are always randomized before saving:

```python
import uuid
filename = f"{uuid.uuid4().hex}_{timestamp}.{ext}"
```

---

## File Size Limits

Keep individual Python files under 200 lines. When a file grows beyond this:

1. Identify logical boundaries (functions, resource types)
2. Extract to new module with descriptive name
3. Import and re-export from original if needed

Example split for `tickets.py`:
```
routes/tickets/
├── __init__.py        # blueprint definition
├── ticket-crud.py     # GET/POST/PUT ticket
├── ticket-messages.py # message sub-resource
└── ticket-actions.py  # claim/cancel/signoff
```

---

## Template Conventions

All templates extend `base.html`:

```html
{% extends "base.html" %}
{% block title %}Customer Dashboard{% endblock %}
{% block content %}
  <!-- page content -->
{% endblock %}
```

Jinja2 auto-escaping is enabled by default — never use `| safe` on user input.

AJAX calls use `fetch()` with JSON body and `Content-Type: application/json` header.

---

## WebSocket Pattern

Broadcast functions are defined in `app/routes/socket_events.py` and imported into route handlers:

```python
from app.routes.socket_events import broadcast_ticket_update, broadcast_notification

# After status change:
broadcast_ticket_update(ticket.id, {"status": ticket.status.value})
broadcast_notification(user_id, {"title": "Ticket updated", "message": "..."})
```
