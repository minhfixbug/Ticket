"""
Authentication routes blueprint.

Endpoints:
- POST /auth/login - Authenticate user
- POST /auth/logout - End session (API)
- GET /auth/logout - End session (redirect to login)
- GET /auth/me - Get current user profile
- PUT /auth/profile - Update user profile
- POST /auth/forgot-password - Request password reset email
- POST /auth/reset-password/{token} - Reset password by token
- GET /api/auth/verify-email?token=... - Verify customer email
"""

import re
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

# Email validation regex: proper format check
# - Must have characters before @
# - Domain must have at least one character before dot
# - TLD must be 2-6 letters (no repeated letters like .comm, .nett)
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,6}$')

# Common valid TLDs (whitelist for strict validation)
VALID_TLDS = {
    # Generic TLDs
    'com', 'org', 'net', 'edu', 'gov', 'mil', 'int',
    # Common new TLDs
    'io', 'co', 'ai', 'app', 'dev', 'tech', 'info', 'biz', 'name', 'pro',
    'online', 'site', 'web', 'cloud', 'email', 'store', 'shop',
    # Country code TLDs
    'vn', 'us', 'uk', 'ca', 'au', 'de', 'fr', 'jp', 'kr', 'cn', 'in', 'br',
    'ru', 'it', 'es', 'nl', 'be', 'ch', 'at', 'se', 'no', 'dk', 'fi', 'pl',
    'cz', 'hu', 'ro', 'bg', 'hr', 'sk', 'si', 'rs', 'ua', 'id', 'my', 'sg',
    'th', 'ph', 'tw', 'hk', 'nz', 'za', 'eg', 'ae', 'sa', 'il', 'tr', 'mx',
    'ar', 'cl', 'co', 'pe', 've',
}

def is_valid_email(email: str) -> bool:
    """
    Validate email format with strict TLD checking.
    
    Returns True if email is valid, False otherwise.
    """
    if not email or not EMAIL_REGEX.match(email):
        return False
    
    # Extract TLD and validate against whitelist
    try:
        tld = email.rsplit('.', 1)[-1].lower()
        if tld not in VALID_TLDS:
            return False
    except (IndexError, AttributeError):
        return False
    
    # Check for suspicious patterns (repeated chars in TLD like .comm, .nett)
    if len(tld) > 2 and tld[-1] == tld[-2]:
        return False
    
    return True
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.models.user import User, UserRole

auth_bp = Blueprint("auth", __name__)
auth_api_bp = Blueprint("auth_api", __name__)
PASSWORD_RESET_SALT = "password-reset-salt"
FORGOT_PASSWORD_GENERIC_MESSAGE = (
    "If an account with that email exists, a password reset link has been sent."
)
MAX_PROFILE_PHONES = 5


@auth_bp.post("/login")
def login():
    """
    Authenticate user with email and password.

    Request JSON:
        {
            "email": "user@example.com",
            "password": "password123",
            "remember": false  // optional
        }

    Returns:
        200: User info on success
        401: Invalid credentials
        403: Account inactive
        422: Validation error
    """
    data = request.get_json()

    if not data:
        return jsonify(error="Request body required"), 422

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    remember = data.get("remember", False)

    # Input validation
    if not email:
        return jsonify(error="Email is required"), 422

    if not password:
        return jsonify(error="Password is required"), 422

    if len(password) < 8:
        return jsonify(error="Password must be at least 8 characters"), 422

    # Email format validation with TLD whitelist
    if not is_valid_email(email):
        return jsonify(error="Invalid email format"), 422

    # Find user by email (case-insensitive)
    user = db.session.execute(
        db.select(User).where(User.email == email)
    ).scalar_one_or_none()

    if not user:
        # Use generic message to prevent user enumeration
        return jsonify(error="Invalid credentials"), 401

    # Verify password
    if not user.verify_password(password):
        return jsonify(error="Invalid credentials"), 401

    # Check if account is active
    if not user.is_active:
        return jsonify(error="Account is suspended or inactive"), 403

    # BUG-034 FIX: Check if company is active (suspended companies cannot login)
    if user.company and not user.company.is_active:
        return jsonify(error="Your company account has been suspended. Please contact support."), 403

    # Create session
    login_user(user, remember=remember)

    return jsonify(user=user.to_dict()), 200


@auth_bp.post("/logout")
@login_required
def logout():
    """
    End user session.

    Returns:
        200: Success message
    """
    logout_user()
    return jsonify(message="Logged out successfully"), 200


@auth_bp.get("/me")
@login_required
def me():
    """
    Get current authenticated user profile.

    Returns:
        200: User profile data
    """
    from app.models.notification import Notification

    unread_notifications = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()

    user_data = current_user.to_dict()
    user_data["unread_notifications"] = unread_notifications

    return jsonify(user_data), 200


@auth_bp.get("/logout")
@login_required
def logout_redirect():
    """
    End session and redirect to login page.

    Returns:
        302: Redirect to login
    """
    from flask import redirect, url_for

    logout_user()
    return redirect(url_for("pages.login"))


@auth_bp.put("/profile")
@login_required
def update_profile():
    """
    Update current user profile.

    Request JSON:
        {
            "full_name": "New Name",
            "phone": "0901234567",
            "current_password": "old_pass",  // required for password change
            "new_password": "new_pass"
        }

    Returns:
        200: Updated profile
        400: Validation error
        401: Wrong current password
    """
    import json

    data = request.get_json() or {}

    # Track changes
    changes = {}

    # Update full_name
    if "full_name" in data:
        new_name = data["full_name"].strip()
        if len(new_name) < 2:
            return jsonify(error="Name must be at least 2 characters"), 400
        if new_name != current_user.full_name:
            changes["full_name"] = (current_user.full_name, new_name)
            current_user.full_name = new_name

    # Update phone
    if "phone" in data:
        new_phone = data["phone"].strip()
        if new_phone and len(new_phone) < 10:
            return jsonify(error="Invalid phone number"), 400
        if new_phone != current_user.phone:
            changes["phone"] = (current_user.phone, new_phone)
            current_user.phone = new_phone

    # Update phones list
    if "phones" in data and isinstance(data["phones"], list):
        normalized = []
        for raw_phone in data["phones"]:
            phone = str(raw_phone or "").strip()
            if not phone:
                continue

            cleaned_phone = re.sub(r'[\s\-()]+', '', phone)
            if not re.match(r'^\+?\d{10,}$', cleaned_phone):
                return jsonify(error=f"Invalid phone number: {phone}"), 400

            normalized.append(cleaned_phone)

        if len(normalized) > MAX_PROFILE_PHONES:
            return jsonify(error=f"Maximum {MAX_PROFILE_PHONES} phone numbers allowed"), 400

        if len(normalized) >= 1:
            current_user.phones_json = json.dumps(normalized)
            current_user.phone = normalized[0]

    # Update address
    if "address" in data:
        new_address = data["address"].strip()
        if new_address != current_user.address:
            changes["address"] = (current_user.address, new_address)
            current_user.address = new_address

    # Update bio
    if "bio" in data:
        raw_bio = data.get("bio")
        if raw_bio is None:
            new_bio = None
        else:
            new_bio = str(raw_bio).strip()
            if len(new_bio) > 500:
                return jsonify(error="Bio must be 500 characters or fewer"), 400
            if new_bio == "":
                new_bio = None

        if new_bio != current_user.bio:
            changes["bio"] = (current_user.bio, new_bio)
            current_user.bio = new_bio

    # Change password
    if "new_password" in data:
        current_password = data.get("current_password", "")
        new_password = data["new_password"]

        if not current_password:
            return jsonify(error="Current password is required"), 400

        if not current_user.verify_password(current_password):
            return jsonify(error="Current password is incorrect"), 401

        if len(new_password) < 8:
            return jsonify(error="New password must be at least 8 characters"), 400

        current_user.password_hash = User.hash_password(new_password)
        changes["password"] = ("***", "***")

    db.session.commit()

    return jsonify(
        message="Profile updated successfully",
        user=current_user.to_dict(),
        changes=list(changes.keys())
    ), 200


@auth_bp.post("/avatar")
@login_required
def upload_avatar():
    """
    Upload user avatar image.
    
    Request: multipart/form-data with 'avatar' file field
    Supported formats: jpg, jpeg, png, gif, webp
    Max size: 5MB
    
    Returns:
        200: Avatar uploaded successfully
        400: Invalid file or format
    """
    import os
    import uuid
    from werkzeug.utils import secure_filename
    from flask import current_app
    
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
    
    if 'avatar' not in request.files:
        return jsonify({"error": "No avatar file provided"}), 400
    
    file = request.files['avatar']
    
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    # Check file extension
    filename = secure_filename(file.filename)
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({
            "error": f"Invalid file format. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        }), 400
    
    # Check file size
    file.seek(0, 2)  # Seek to end
    size = file.tell()
    file.seek(0)  # Seek back to start
    
    if size > MAX_FILE_SIZE:
        return jsonify({"error": "File too large. Maximum 5MB allowed"}), 400
    
    # Create upload directory if not exists
    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'avatars')
    os.makedirs(upload_dir, exist_ok=True)
    
    # Generate unique filename
    unique_filename = f"{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    filepath = os.path.join(upload_dir, unique_filename)
    
    # Delete old avatar if exists
    if current_user.avatar_url:
        old_filename = current_user.avatar_url.split('/')[-1]
        old_filepath = os.path.join(upload_dir, old_filename)
        if os.path.exists(old_filepath):
            try:
                os.remove(old_filepath)
            except OSError:
                pass  # Ignore if can't delete
    
    # Save new file
    file.save(filepath)
    
    # Update user avatar_url
    avatar_url = f"/static/uploads/avatars/{unique_filename}"
    current_user.avatar_url = avatar_url
    db.session.commit()
    
    return jsonify({
        "message": "Avatar uploaded successfully",
        "avatar_url": avatar_url
    }), 200


@auth_bp.delete("/avatar")
@login_required
def delete_avatar():
    """
    Delete user avatar.
    
    Returns:
        200: Avatar deleted
    """
    import os
    from flask import current_app
    
    if current_user.avatar_url:
        # Delete file
        upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'avatars')
        filename = current_user.avatar_url.split('/')[-1]
        filepath = os.path.join(upload_dir, filename)
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except OSError:
                pass
        
        # Clear avatar_url
        current_user.avatar_url = None
        db.session.commit()
    
    return jsonify({"message": "Avatar deleted"}), 200


@auth_bp.post("/forgot-password")
def forgot_password():
    """
    Request a password reset email.

    Request JSON:
        {"email": "user@example.com"}

    Returns:
        200: Generic success message (always)
    """
    payload = request.get_json(silent=True) or {}
    email = str(payload.get("email", "")).strip().lower()

    if email and is_valid_email(email):
        try:
            user = db.session.execute(
                db.select(User).where(User.email == email)
            ).scalar_one_or_none()

            if user:
                serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
                token = serializer.dumps(user.email, salt=PASSWORD_RESET_SALT)

                from app.services.email_service import send_password_reset_email

                send_password_reset_email(user, token)
        except Exception:
            current_app.logger.exception(
                "Forgot-password flow failed internally",
                extra={"forgot_password_email": email},
            )

    return jsonify({"message": FORGOT_PASSWORD_GENERIC_MESSAGE}), 200


@auth_bp.post("/reset-password/<token>")
def reset_password(token: str):
    """
    Reset password using a signed token.

    Request JSON:
        {"password": "new_password_here"}

    Returns:
        200: Password updated
        400: Invalid/expired token or payload
    """
    payload = request.get_json(silent=True) or {}
    new_password = str(payload.get("password", ""))
    password_policy_error = (
        "Password must be at least 8 characters and include uppercase, lowercase, a number, and a special character"
    )

    has_min_length = len(new_password) >= 8
    has_mixed_case = bool(re.search(r"[A-Z]", new_password)) and bool(
        re.search(r"[a-z]", new_password)
    )
    has_digit_and_special = bool(re.search(r"[0-9]", new_password)) and bool(
        re.search(r"[^A-Za-z0-9]", new_password)
    )
    if not (has_min_length and has_mixed_case and has_digit_and_special):
        return jsonify({"error": password_policy_error}), 400

    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    try:
        email = serializer.loads(token, salt=PASSWORD_RESET_SALT, max_age=1800)
    except SignatureExpired:
        return jsonify({"error": "Reset link has expired"}), 400
    except BadSignature:
        return jsonify({"error": "Invalid reset link"}), 400

    user = db.session.execute(
        db.select(User).where(User.email == str(email).strip().lower())
    ).scalar_one_or_none()
    if not user:
        return jsonify({"error": "Invalid reset link"}), 400
    if user.verify_password(new_password):
        return jsonify({"error": "New password cannot be the same as your current password"}), 400

    try:
        import json

        from app.models.audit_log import AuditLog, AuditVisibility

        user.password_hash = User.hash_password(new_password)
        db.session.add(
            AuditLog(
                actor_id=user.id,
                visibility=AuditVisibility.ADMIN,
                action="user.password_reset",
                target_type="user",
                target_id=user.id,
                note=f"Password reset via email for {user.email}",
                new_values=json.dumps({"email": user.email}),
            )
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Failed to persist password reset",
            extra={"password_reset_email": user.email},
        )
        return jsonify({"error": "Failed to reset password"}), 500

    return jsonify({"message": "Password reset successful"}), 200


def _verify_email_token_flow():
    """
    Verify user email by token and clear token after success.

    Query params:
        token: Verification token
    """
    token = str(request.args.get("token", "")).strip()
    if not token:
        return jsonify({"error": "Verification token is required"}), 400

    user = db.session.execute(
        db.select(User).where(User.verification_token == token)
    ).scalar_one_or_none()
    if not user:
        return jsonify({"error": "Invalid or expired verification token"}), 400

    user.email_verified = True
    user.verification_token = None
    db.session.commit()
    return jsonify({"message": "Email verified successfully", "email_verified": True}), 200


@auth_api_bp.get("/verify-email")
def verify_email_api():
    """Public email verification endpoint used by email links."""
    return _verify_email_token_flow()


@auth_bp.post("/register")
def register():
    """
    Register a new customer with company creation.

    Request JSON:
        {
            "full_name": "John Doe",
            "email": "john@example.com",
            "phone": "+84901234567",
            "location": "ho-chi-minh",
            "company_name": "ABC Manufacturing",
            "password": "SecurePass123"
        }

    Returns:
        201: User created successfully
        409: Email already registered
        422: Validation error
    """
    from app.models.company import Company

    data = request.get_json()

    if not data:
        return jsonify(error="Request body required"), 422

    # Extract and validate required fields
    full_name = data.get("full_name", "").strip()
    email = data.get("email", "").strip().lower()
    phone = data.get("phone", "").strip()  # Single required phone
    location = data.get("location", "").strip()
    company_name = data.get("company_name", "").strip()
    password = data.get("password", "")

    # Validation
    errors = []

    if not full_name or len(full_name) < 2:
        errors.append("Full name must be at least 2 characters")

    if not email:
        errors.append("Email is required")
    elif not is_valid_email(email):
        errors.append("Invalid email format")

    # Validate single required phone
    if not phone:
        errors.append("Phone number is required")
    else:
        cleaned_phone = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "").replace("+", "")
        if len(cleaned_phone) < 10:
            errors.append("Phone number must be at least 10 digits")

    if not location:
        errors.append("Location is required")

    if not company_name:
        errors.append("Company name is required")

    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters")

    if errors:
        return jsonify(error=errors[0], errors=errors), 422

    # Check if email already exists
    existing_user = db.session.execute(
        db.select(User).where(User.email == email)
    ).scalar_one_or_none()

    if existing_user:
        return jsonify(error="Email already registered"), 409

    # Check if phone number is already registered
    cleaned_phone = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "").replace("+", "")
    suffix = cleaned_phone[-9:] if len(cleaned_phone) >= 9 else cleaned_phone
    
    existing_phone_user = db.session.execute(
        db.select(User).where(User.phone.like(f"%{suffix}"))
    ).first()
    
    if existing_phone_user:
        return jsonify(error="Phone number is already registered"), 409

    # Create company and user in transaction
    try:
        import json

        # Normalize phone for storage
        normalized_phone = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

        # Check for existing company by name (case-insensitive, only active)
        existing_company = db.session.execute(
            db.select(Company).where(
                Company.name.ilike(company_name),
                Company.is_active == True
            )
        ).scalar_one_or_none()

        if existing_company:
            # Link user to existing company
            company = existing_company
        else:
            # Create new company
            company = Company(
                name=company_name,
                address=location,
                contact_info=normalized_phone,
            )
            db.session.add(company)
            db.session.flush()

        verification_token = uuid4().hex

        # Create user with single phone (additional phones added in profile)
        user = User(
            company_id=company.id,
            email=email,
            password_hash=User.hash_password(password),
            full_name=full_name,
            phone=normalized_phone,
            phones_json=json.dumps([normalized_phone]),  # Store as array for future additions
            role=UserRole.CUSTOMER,
            is_active=True,
            email_verified=False,
            verification_token=verification_token,
        )
        db.session.add(user)
        db.session.flush()  # Get user.id before commit

        # Create audit log for registration
        from app.models.audit_log import AuditLog, AuditVisibility
        audit = AuditLog(
            actor_id=user.id,
            visibility=AuditVisibility.ADMIN,
            action="user.registered",
            target_type="user",
            target_id=user.id,
            new_values=json.dumps({
                "email": email,
                "full_name": full_name,
                "company": company_name,
                "role": "customer"
            }),
            note=f"New customer registration: {full_name} ({email})"
        )
        db.session.add(audit)

        # Also log company creation if new
        if not existing_company:
            company_audit = AuditLog(
                actor_id=user.id,
                visibility=AuditVisibility.ADMIN,
                action="company.created",
                target_type="company",
                target_id=company.id,
                new_values=json.dumps({
                    "name": company_name
                }),
                note=f"Company created via registration: {company_name}"
            )
            db.session.add(company_audit)

        db.session.commit()

        # Registration must not fail if notification email fails.
        try:
            from app.services.email_service import send_new_registration_email

            send_new_registration_email(user, company)
        except Exception:
            current_app.logger.exception(
                "Failed to queue registration notification email",
                extra={"registered_user_id": user.id, "registered_email": user.email},
            )

        # Soft email verification: do not fail registration if send fails.
        try:
            from app.services.email_service import send_email_verification_email

            send_email_verification_email(user, verification_token)
        except Exception:
            current_app.logger.exception(
                "Failed to queue verification email",
                extra={"registered_user_id": user.id, "registered_email": user.email},
            )

        return jsonify(
            message="Registration successful",
            user=user.to_dict(),
            company=company.to_dict()
        ), 201

    except Exception as e:
        db.session.rollback()
        # Log the error but don't expose details
        return jsonify(error="Registration failed. Please try again."), 500

