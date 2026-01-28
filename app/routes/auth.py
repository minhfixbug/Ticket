"""
Authentication routes blueprint.

Endpoints:
- POST /auth/login - Authenticate user
- POST /auth/logout - End session (API)
- GET /auth/logout - End session (redirect to login)
- GET /auth/me - Get current user profile
- PUT /auth/profile - Update user profile
"""

import re

from flask import Blueprint, jsonify, request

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
        normalized = [
            p.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
            for p in data["phones"] if p.strip()
        ]
        if len(normalized) >= 1:
            current_user.phones_json = json.dumps(normalized)
            if normalized:
                current_user.phone = normalized[0]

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

@auth_bp.post("/register")
def register():
    """
    Register a new customer with company creation.

    Request JSON:
        {
            "full_name": "John Doe",
            "email": "john@example.com",
            "phones": ["+84901234567", "+84912345678", "+84923456789"],
            "location": "ho-chi-minh",
            "company_name": "ABC Manufacturing",
            "service_type": "hardware",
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
    phones = data.get("phones", [])
    location = data.get("location", "").strip()
    company_name = data.get("company_name", "").strip()
    service_type = data.get("service_type", "").strip()
    password = data.get("password", "")

    # Validation
    errors = []

    if not full_name or len(full_name) < 2:
        errors.append("Full name must be at least 2 characters")

    if not email:
        errors.append("Email is required")
    elif not is_valid_email(email):
        errors.append("Invalid email format")

    if not phones or len(phones) < 3:
        errors.append("At least 3 phone numbers are required")
    else:
        # Normalize and validate phone format (CRITICAL BUG FIX)
        normalized_phones = []
        for i, phone in enumerate(phones):
            cleaned = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "").replace("+", "")
            if not cleaned or len(cleaned) < 10:
                errors.append(f"Phone {i+1} is invalid")
                break
            normalized_phones.append(cleaned)
        
        # Check for duplicate phones within the request
        if len(normalized_phones) == len(phones):
            if len(normalized_phones) != len(set(normalized_phones)):
                errors.append("Duplicate phone numbers are not allowed")

    if not location:
        errors.append("Location is required")

    if not company_name:
        errors.append("Company name is required")

    if not service_type or service_type not in ("software", "hardware"):
        errors.append("Service type must be 'software' or 'hardware'")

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

    # Check if any phone number is already registered (cross-account check)
    # Check against both primary phone AND all phones stored in phones_json
    for phone in phones:
        # Normalize phone for comparison
        cleaned_phone = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "").replace("+", "")
        # Match last 9 digits to handle country code variations
        suffix = cleaned_phone[-9:] if len(cleaned_phone) >= 9 else cleaned_phone
        
        # Check against primary phone field
        existing_phone_user = db.session.execute(
            db.select(User).where(User.phone.like(f"%{suffix}"))
        ).first()
        
        if existing_phone_user:
            return jsonify(error="One or more phone numbers are already registered"), 409
        
        # Check against phones_json field (contains all phones)
        existing_in_json = db.session.execute(
            db.select(User).where(User.phones_json.like(f"%{suffix}%"))
        ).first()
        
        if existing_in_json:
            return jsonify(error="One or more phone numbers are already registered"), 409

    # Create company and user in transaction
    try:
        import json
        
        # Create company
        company = Company(
            name=company_name,
            address=location,  # Store location as address for now
            contact_info=phones[0] if phones else None,  # Primary phone as contact
            service_type=service_type,
        )
        db.session.add(company)
        db.session.flush()  # Get company ID without committing

        # Normalize all phones for storage
        normalized_phones = [
            p.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
            for p in phones
        ]

        # Create user with all phones stored
        user = User(
            company_id=company.id,
            email=email,
            password_hash=User.hash_password(password),
            full_name=full_name,
            phone=phones[0] if phones else None,  # Primary phone
            phones_json=json.dumps(normalized_phones),  # All phones as JSON
            role=UserRole.CUSTOMER,
            is_active=True,
        )
        db.session.add(user)
        db.session.commit()

        return jsonify(
            message="Registration successful",
            user=user.to_dict(),
            company=company.to_dict()
        ), 201

    except Exception as e:
        db.session.rollback()
        # Log the error but don't expose details
        return jsonify(error="Registration failed. Please try again."), 500

