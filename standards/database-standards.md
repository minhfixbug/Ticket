# Database Management & Operations Standards (MySQL)

## 1. Naming Conventions (CRITICAL)

**Strict Enforcement:** To ensure consistency between Windows (Dev) and Linux (Prod), the following rules are mandatory:

* 
**Case Sensitivity:** All database, table, and view names MUST be **lowercase** only.


* 
**Language:** English.


* 
**Format:** `snake_case` (separated by underscores).


* 
**Table Names:** Plural (e.g., `users`, `products`, `order_items`).


* 
**Column Names:** Singular (e.g., `first_name`, `price`).


* **Keys:**
* 
**Primary Key:** Must be named `id` (Type: `BIGINT`, `AUTO_INCREMENT`).


* 
**Foreign Key:** Must follow format `[singular_table_name]_id` (e.g., `user_id`).





## 2. Design & Schema Best Practices

* 
**Constraints:** `NOT NULL` and `FOREIGN KEY` constraints are mandatory for data integrity.


* 
**Character Set:** Must use `utf8mb4`.


* 
**Data Types:** Use the smallest appropriate type (e.g., `TINYINT` for status/boolean, `VARCHAR(n)` instead of `TEXT` if possible).


* **Schema Changes:**
* 
**No Manual Changes:** Never modify schemas manually on Staging/Prod.


* 
**Migrations:** All changes must be scripted and stored in Git.





## 3. Querying & Security (SQL Generation Rules)

When generating SQL queries or ORM code:

* **No `SELECT *`:** Explicitly list all required columns. `SELECT *` is forbidden.


* **SQL Injection Prevention:** MUST use **Parameterized Queries** (Prepared Statements). String concatenation for queries is strictly prohibited.


* 
**Performance:** Avoid N+1 query patterns.


* 
**Ports:** Note that the configured MySQL port is **3636** (do not expose to public internet).



## 4. Environment Configuration (DevOps Context)

### Linux (Production)

* 
**File Permissions:** Data directory (`/var/lib/mysql`) must be owned by `mysql:mysql` with mode `750`.


* 
**Service:** Run via `systemctl`, NEVER run as `root`.



### Windows (Local Dev)

* 
**Anti-Virus Exclusions (Critical):** The MySQL Data Directory and extensions (`.ibd`, `.log`, `.myd`, `.myi`, `mysqld.exe`) MUST be added to Windows Defender exclusions to prevent locks/crashes.


* 
**Naming:** Developers must still strictly follow the **lowercase** rule despite Windows being case-insensitive.
