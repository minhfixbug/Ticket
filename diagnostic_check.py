"""
Diagnostic script for Ticket Management System demo readiness
Checks all TIER 1 critical features and database health
"""
import sys
from app import create_app, db
from app.models.user import User, UserRole
from app.models.company import Company
from app.models.category import Category
from app.models.ticket import Ticket, TicketStatus

def check_database_seed_data():
    """Verify database has proper seed data"""
    issues = []

    # Check users by role
    total_users = User.query.count()
    customers = User.query.filter_by(role=UserRole.CUSTOMER).count()
    technicians = User.query.filter_by(role=UserRole.TECHNICIAN).count()
    managers = User.query.filter_by(role=UserRole.SERVICE_MANAGER).count()
    admins = User.query.filter_by(role=UserRole.SYSTEM_ADMIN).count()

    print(f"\n=== USER SEED DATA ===")
    print(f"Total Users: {total_users}")
    print(f"  - Customers: {customers}")
    print(f"  - Technicians: {technicians}")
    print(f"  - Service Managers: {managers}")
    print(f"  - System Admins: {admins}")

    if customers == 0:
        issues.append({"severity": "CRITICAL", "issue": "No customer users in database", "feature": "Login/Registration"})
    if technicians == 0:
        issues.append({"severity": "CRITICAL", "issue": "No technician users in database", "feature": "Technician Claim"})
    if managers == 0:
        issues.append({"severity": "WARNING", "issue": "No service_manager users in database", "feature": "Manager Dashboard"})
    if admins == 0:
        issues.append({"severity": "WARNING", "issue": "No system_admin users in database", "feature": "Admin Dashboard"})

    # Check companies
    active_companies = Company.query.filter_by(is_active=True).count()
    total_companies = Company.query.count()
    print(f"\n=== COMPANY DATA ===")
    print(f"Active Companies: {active_companies}")
    print(f"Total Companies: {total_companies}")

    if active_companies == 0:
        issues.append({"severity": "CRITICAL", "issue": "No active companies in database", "feature": "Tenant Isolation"})

    # Check categories
    active_categories = Category.query.filter_by(is_active=True).count()
    total_categories = Category.query.count()
    print(f"\n=== CATEGORY DATA ===")
    print(f"Active Categories: {active_categories}")
    print(f"Total Categories: {total_categories}")

    if active_categories == 0:
        issues.append({"severity": "CRITICAL", "issue": "No active categories in database", "feature": "Ticket Creation"})
    else:
        categories = Category.query.filter_by(is_active=True).all()
        for cat in categories:
            print(f"  - {cat.name} (priority: {cat.default_priority})")

    # Check tickets
    total_tickets = Ticket.query.count()
    new_tickets = Ticket.query.filter_by(status=TicketStatus.NEW).count()
    assigned_tickets = Ticket.query.filter_by(status=TicketStatus.ASSIGNED).count()

    print(f"\n=== TICKET DATA ===")
    print(f"Total Tickets: {total_tickets}")
    print(f"  - NEW: {new_tickets}")
    print(f"  - ASSIGNED: {assigned_tickets}")

    return issues

def check_tenant_isolation():
    """Verify tenant isolation is working"""
    issues = []

    print(f"\n=== TENANT ISOLATION CHECK ===")
    companies = Company.query.filter_by(is_active=True).all()

    if len(companies) < 2:
        issues.append({"severity": "WARNING", "issue": f"Only {len(companies)} company exists - cannot fully test tenant isolation", "feature": "Tenant Isolation"})
        print(f"Only {len(companies)} active company - need at least 2 for isolation testing")
    else:
        for company in companies[:3]:  # Check first 3 companies
            user_count = User.query.filter_by(company_id=company.id).count()
            ticket_count = Ticket.query.filter_by(company_id=company.id).count()
            print(f"Company: {company.name} (ID: {company.id})")
            print(f"  - Users: {user_count}")
            print(f"  - Tickets: {ticket_count}")

    return issues

def check_user_credentials():
    """Verify sample user credentials for demo"""
    issues = []

    print(f"\n=== DEMO USER CREDENTIALS ===")

    # Check for demo users
    demo_users = [
        ("customer@demo.com", UserRole.CUSTOMER),
        ("technician@demo.com", UserRole.TECHNICIAN),
        ("manager@demo.com", UserRole.SERVICE_MANAGER),
        ("admin@demo.com", UserRole.SYSTEM_ADMIN),
    ]

    for email, expected_role in demo_users:
        user = User.query.filter_by(email=email).first()
        if user:
            print(f"✓ {email} ({expected_role.value}) - EXISTS")
            if user.role != expected_role:
                issues.append({"severity": "CRITICAL", "issue": f"User {email} has wrong role: {user.role.value} (expected {expected_role.value})", "feature": "Login/Logout"})
        else:
            print(f"✗ {email} ({expected_role.value}) - MISSING")
            issues.append({"severity": "WARNING", "issue": f"Demo user {email} not found", "feature": "Login/Logout"})

    # Show first 5 users for reference
    print(f"\nFirst 5 users in database:")
    users = User.query.limit(5).all()
    for user in users:
        print(f"  - {user.email} ({user.role.value}) - Company: {user.company.name if user.company else 'N/A'}")

    return issues

def check_routes():
    """Check critical routes are registered"""
    issues = []

    print(f"\n=== ROUTE CHECK ===")

    critical_routes = [
        "/health",
        "/db-health",
        "/login",
        "/register",
        "/auth/login",
        "/auth/logout",
        "/auth/register",
        "/dashboard",
        "/technician",
        "/manager",
        "/admin",
        "/api/tickets",
        "/api/tickets/available",
        "/api/categories",
    ]

    app = create_app()
    registered_routes = [rule.rule for rule in app.url_map.iter_rules()]

    for route in critical_routes:
        if route in registered_routes:
            print(f"✓ {route}")
        else:
            # Check if it's a pattern route
            found = any(route in r for r in registered_routes)
            if found:
                print(f"✓ {route} (pattern)")
            else:
                print(f"✗ {route} - MISSING")
                issues.append({"severity": "CRITICAL", "issue": f"Route {route} not registered", "feature": "Application Routes"})

    return issues

def check_manager_tickets_page():
    """Check if /manager/tickets route exists"""
    issues = []

    print(f"\n=== MANAGER TICKETS PAGE CHECK ===")

    app = create_app()
    manager_routes = [rule.rule for rule in app.url_map.iter_rules() if 'manager' in rule.rule]

    print("Manager routes found:")
    for route in manager_routes:
        print(f"  - {route}")

    if "/manager/tickets" not in manager_routes:
        issues.append({"severity": "CRITICAL", "issue": "/manager/tickets route not found - TIER 1 feature missing", "feature": "All Tickets Page"})
        print("✗ /manager/tickets - MISSING (TIER 1 CRITICAL)")
    else:
        print("✓ /manager/tickets - EXISTS")

    return issues

def main():
    """Run all diagnostic checks"""
    print("=" * 60)
    print("TICKET MANAGEMENT SYSTEM - DEMO READINESS DIAGNOSTIC")
    print("=" * 60)

    app = create_app()

    all_issues = []

    with app.app_context():
        # Check database seed data
        all_issues.extend(check_database_seed_data())

        # Check tenant isolation
        all_issues.extend(check_tenant_isolation())

        # Check user credentials
        all_issues.extend(check_user_credentials())

    # Check routes (outside app context)
    all_issues.extend(check_routes())
    all_issues.extend(check_manager_tickets_page())

    # Summary
    print("\n" + "=" * 60)
    print("DIAGNOSTIC SUMMARY")
    print("=" * 60)

    if not all_issues:
        print("\n✓ ALL CHECKS PASSED - System ready for demo")
        return 0

    critical = [i for i in all_issues if i['severity'] == 'CRITICAL']
    warnings = [i for i in all_issues if i['severity'] == 'WARNING']

    print(f"\nTotal Issues Found: {len(all_issues)}")
    print(f"  - Critical: {len(critical)}")
    print(f"  - Warnings: {len(warnings)}")

    if critical:
        print("\n=== CRITICAL ISSUES (Must fix before demo) ===")
        for idx, issue in enumerate(critical, 1):
            print(f"{idx}. [{issue['feature']}] {issue['issue']}")

    if warnings:
        print("\n=== WARNINGS (Recommended to fix) ===")
        for idx, issue in enumerate(warnings, 1):
            print(f"{idx}. [{issue['feature']}] {issue['issue']}")

    return 1 if critical else 0

if __name__ == "__main__":
    sys.exit(main())
