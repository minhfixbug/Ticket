# Email Features: Forgot Password + Boss Email Notification

Implement two email-dependent features using **Gmail SMTP** (free) via `Flask-Mail`. Both features share a common `email_service.py`.

## User Review Required

> [!IMPORTANT]
> **Gmail App Password required.** You need to:
> 1. Enable 2-Step Verification on your Gmail account
> 2. Generate an App Password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
> 3. Provide the App Password and your Gmail address for `.env` configuration

> [!IMPORTANT]
> **Boss email address needed.** Please provide the email address that should receive new registration notifications (your boss's email).

## Proposed Changes

### Email Infrastructure (shared by both features)

#### [MODIFY] [requirements.txt](file:///d:/ticket/requirements.txt)
Add `Flask-Mail` dependency.

```diff
+Flask-Mail==0.10.0
```

---

#### [MODIFY] [config.py](file:///d:/ticket/config.py)
Add SMTP and email configuration variables:

```python
# Email (Gmail SMTP)
MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")     # Gmail App Password
MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "")

# Boss notification
BOSS_EMAIL = os.getenv("BOSS_EMAIL", "")

# App URL (for email links)
APP_URL = os.getenv("APP_URL", "http://localhost:4444")
```

---

#### [MODIFY] [.env](file:///d:/ticket/.env)
Add email environment variables (user must fill in actual values):

```diff
+# Email (Gmail SMTP)
+MAIL_SERVER=smtp.gmail.com
+MAIL_PORT=587
+MAIL_USE_TLS=true
+MAIL_USERNAME=your-gmail@gmail.com
+MAIL_PASSWORD=your-gmail-app-password
+MAIL_DEFAULT_SENDER=your-gmail@gmail.com
+
+# Boss email for new registration notifications
+BOSS_EMAIL=boss@example.com
+
+# Application URL (used in email links)
+APP_URL=http://localhost:4444
```

---

#### [MODIFY] [__init__.py](file:///d:/ticket/app/__init__.py)
Initialize `Flask-Mail` extension:

```diff
 from flask_sqlalchemy import SQLAlchemy
+from flask_mail import Mail

 db = SQLAlchemy()
 migrate = Migrate()
 login_manager = LoginManager()
 socketio = SocketIO()
+mail = Mail()

 # Inside create_app():
+    mail.init_app(app)
```

---

#### [NEW] [email_service.py](file:///d:/ticket/app/services/email_service.py)
Shared email service with these functions:

| Function | Purpose |
|----------|---------|
| `send_email(subject, recipients, html_body)` | Generic email sender using Flask-Mail, runs async via `threading` to avoid blocking |
| `send_password_reset_email(user, token)` | Sends forgot-password email with reset link |
| `send_boss_new_registration_email(user, company)` | Sends notification to boss about new user registration |

Key implementation details:
- Uses `threading.Thread` to send emails in background (non-blocking)
- Includes proper error handling and logging
- HTML email body built using inline styles (no external template files — keeps it simple)
- Reset link format: `{APP_URL}/reset-password/{token}`

---

### Feature 1: Forgot Password

#### [MODIFY] [auth.py](file:///d:/ticket/app/routes/auth.py)
Add 2 new API endpoints:

**`POST /auth/forgot-password`**
```python
@auth_bp.post("/forgot-password")
def forgot_password():
    """
    Request password reset email.
    
    Request JSON: {"email": "user@example.com"}
    
    Returns:
        200: Always returns success message (prevents user enumeration)
    """
    # 1. Get email from request
    # 2. Look up user by email
    # 3. If found: generate token using itsdangerous.URLSafeTimedSerializer
    #    with app.config['SECRET_KEY'], salt='password-reset-salt'
    # 4. Send reset email via email_service.send_password_reset_email()
    # 5. Always return 200 with generic message (even if email not found)
```

**`POST /auth/reset-password/<token>`**
```python
@auth_bp.post("/reset-password/<token>")
def reset_password(token):
    """
    Reset password using valid token.
    
    Request JSON: {"password": "new_password_here"}
    
    Returns:
        200: Password updated
        400: Invalid/expired token or validation error
    """
    # 1. Verify token using URLSafeTimedSerializer.loads() with max_age=1800 (30 min)
    # 2. Extract email from token
    # 3. Find user, validate new password (min 8 chars)
    # 4. Update password_hash 
    # 5. Create audit log entry
    # 6. Return success
```

---

#### [MODIFY] [pages.py](file:///d:/ticket/app/routes/pages.py)
Add 2 page routes:

```python
@pages_bp.get("/forgot-password")
def forgot_password_page():
    """Render forgot password form."""
    if current_user.is_authenticated:
        return redirect(get_dashboard_url())
    return render_template("auth/forgot_password.html")


@pages_bp.get("/reset-password/<token>")
def reset_password_page(token):
    """Render reset password form."""
    if current_user.is_authenticated:
        return redirect(get_dashboard_url())
    return render_template("auth/reset_password.html", token=token)
```

---

#### [NEW] [forgot_password.html](file:///d:/ticket/app/templates/auth/forgot_password.html)
Split-screen layout (matching `login.html` design):
- Left: Hero section with overlay (same background)
- Right: Form with email input field + "Send Reset Link" button
- Success state shows confirmation message
- Link back to login page

---

#### [NEW] [reset_password.html](file:///d:/ticket/app/templates/auth/reset_password.html)
Split-screen layout (matching `login.html` design):
- Left: Hero section with overlay
- Right: Form with new password + confirm password fields
- Password toggle (eye icon) for both fields
- Client-side validation (min 8 chars, passwords match)
- Success state with link to login page

---

#### [MODIFY] [login.html](file:///d:/ticket/app/templates/auth/login.html)
Change line 337 from `href="#"` to functional link:

```diff
-<a href="#" class="form-link" id="forgotPassword">
+<a href="/forgot-password" class="form-link" id="forgotPassword">
```

---

### Feature 2: Boss Email on New Registration

#### [MODIFY] [auth.py](file:///d:/ticket/app/routes/auth.py)
In the `register()` function, after `db.session.commit()` (line 552), add:

```python
        db.session.commit()

        # Send notification email to boss (async, non-blocking)
        try:
            from app.services.email_service import send_boss_new_registration_email
            send_boss_new_registration_email(user, company)
        except Exception:
            pass  # Don't fail registration if email fails
```

This is intentionally wrapped in try/except — if email fails, the registration should still succeed. The email is sent asynchronously via background thread.

---

## Verification Plan

### Automated Tests

#### 1. Email Service Unit Test

Test the email service functions are callable and properly configure Flask-Mail. Run from the project root:

```bash
python -c "
from app import create_app
app = create_app()
with app.app_context():
    from app.services.email_service import send_email
    print('Email service imported successfully')
    from flask import current_app
    print(f'MAIL_SERVER: {current_app.config.get(\"MAIL_SERVER\")}')
    print(f'MAIL_PORT: {current_app.config.get(\"MAIL_PORT\")}')
    print(f'BOSS_EMAIL: {current_app.config.get(\"BOSS_EMAIL\")}')
    print('All config loaded OK')
"
```

#### 2. Token Generation/Validation Test

Verify the token mechanism works correctly:

```bash
python -c "
from app import create_app
app = create_app()
with app.app_context():
    from itsdangerous import URLSafeTimedSerializer
    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    token = s.dumps('test@example.com', salt='password-reset-salt')
    email = s.loads(token, salt='password-reset-salt', max_age=1800)
    assert email == 'test@example.com'
    print(f'Token: {token}')
    print(f'Decoded email: {email}')
    print('Token generation/validation OK')
"
```

#### 3. API Endpoint Tests

Test the forgot password and reset password API endpoints against the running server:

```bash
python -c "
import requests
BASE = 'http://localhost:4444'

# Test forgot-password endpoint
r = requests.post(f'{BASE}/auth/forgot-password', json={'email': 'nonexistent@example.com'})
assert r.status_code == 200, f'Expected 200, got {r.status_code}'
print(f'Forgot password (non-existent email): {r.status_code} - {r.json()}')

# Test reset-password with invalid token
r = requests.post(f'{BASE}/auth/reset-password/invalid-token', json={'password': 'newpass123'})
assert r.status_code == 400, f'Expected 400, got {r.status_code}'
print(f'Reset with invalid token: {r.status_code} - {r.json()}')

print('API endpoint tests passed')
"
```

### Browser Tests

#### 4. Forgot Password Page Verification
1. Open browser to `http://localhost:4444/login`
2. Click the "Forgot password?" link
3. Verify it navigates to `/forgot-password`
4. Verify the page renders correctly with email input and submit button
5. Enter an email and submit
6. Verify success message appears

#### 5. Registration Email Test
1. Open browser to `http://localhost:4444/register`
2. Fill in registration form with test data
3. Submit registration
4. Verify registration succeeds (201 response)
5. Check boss email inbox for notification email

> [!NOTE]
> The actual email delivery test requires valid Gmail SMTP credentials in `.env`. During development, we can verify by checking server logs for email send attempts without real credentials.
