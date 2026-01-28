"""
Seed test users for all roles.

Run with: python seed_users.py
Password for all accounts: Test@123
"""

import bcrypt
from app import create_app, db
from app.models.user import User, UserRole
from app.models.company import Company


def seed_users():
    """Create test users for each role."""
    app = create_app()

    with app.app_context():
        # Create or get test company
        company = Company.query.filter_by(name="Test Company").first()
        if not company:
            company = Company()
            company.name = "Test Company"
            company.address = "123 Test Street, Ho Chi Minh City"
            company.contact_info = "0901234567"
            company.service_type = "hardware"
            db.session.add(company)
            db.session.commit()
            print(f"✓ Created Test Company (ID: {company.id})")
        else:
            print(f"• Test Company exists (ID: {company.id})")

        # Password hash for Test@123
        pw_hash = bcrypt.hashpw(b"Test@123", bcrypt.gensalt()).decode()

        # Users to create
        users_data = [
            ("customer@test.com", "Test Customer", "0901111111", UserRole.CUSTOMER, company.id),
            ("tech@test.com", "Test Technician", "0902222222", UserRole.TECHNICIAN, company.id),
            ("manager@test.com", "Test Manager", "0903333333", UserRole.SERVICE_MANAGER, company.id),
            ("admin@test.com", "System Admin", "0904444444", UserRole.SYSTEM_ADMIN, None),
        ]

        for email, name, phone, role, cid in users_data:
            existing = User.query.filter_by(email=email).first()
            if not existing:
                user = User()
                user.company_id = cid
                user.email = email
                user.password_hash = pw_hash
                user.full_name = name
                user.phone = phone
                user.role = role
                user.is_active = True
                db.session.add(user)
                print(f"✓ Created {email} ({role.value})")
            else:
                print(f"• Exists: {email}")

        db.session.commit()
        print("\n✅ Seed complete!")
        print("\n┌─────────────────────┬───────────┬─────────────────┐")
        print("│ Email               │ Password  │ Role            │")
        print("├─────────────────────┼───────────┼─────────────────┤")
        print("│ customer@test.com   │ Test@123  │ customer        │")
        print("│ tech@test.com       │ Test@123  │ technician      │")
        print("│ manager@test.com    │ Test@123  │ service_manager │")
        print("│ admin@test.com      │ Test@123  │ system_admin    │")
        print("└─────────────────────┴───────────┴─────────────────┘")


if __name__ == "__main__":
    seed_users()
