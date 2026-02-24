# Fix: Bổ sung API Categories Blueprint

> Bổ sung cho `system-architecture.md` - Section 5, Categories Blueprint (`/api/`)

## Categories Blueprint (`/api/`)

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/categories` | List active categories | Authenticated |
| POST | `/api/categories` | Create new category | SYSTEM_ADMIN |
| PUT | `/api/categories/<id>` | Update category (name, description, priority_default, sort_order, is_active) | SYSTEM_ADMIN |
| DELETE | `/api/categories/<id>` | Delete category (blocked if tickets reference it) | SYSTEM_ADMIN |
