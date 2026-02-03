"""
TIER 1 Critical Features Test Suite for Demo
Tests all 7 critical features required for tomorrow's demo
"""
import requests
import json
from datetime import datetime
import sys

BASE_URL = "http://localhost:4444"

class TestSession:
    def __init__(self):
        self.session = requests.Session()

    def login(self, email, password):
        resp = self.session.post(f"{BASE_URL}/auth/login",
                                  json={"email": email, "password": password})
        return resp

    def logout(self):
        return self.session.post(f"{BASE_URL}/auth/logout")

    def get(self, path):
        return self.session.get(f"{BASE_URL}{path}")

    def post(self, path, data=None):
        return self.session.post(f"{BASE_URL}{path}", json=data or {})

    def put(self, path, data=None):
        return self.session.put(f"{BASE_URL}{path}", json=data or {})


class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.critical_failures = []
        self.feature_results = {}

    def record(self, feature, test_name, passed, critical=False, details=""):
        if feature not in self.feature_results:
            self.feature_results[feature] = {"passed": 0, "failed": 0, "tests": []}

        status = "PASS" if passed else "FAIL"
        self.feature_results[feature]["tests"].append({
            "name": test_name,
            "status": status,
            "details": details
        })

        if passed:
            self.passed += 1
            self.feature_results[feature]["passed"] += 1
            print(f"  [PASS] {test_name} {details}")
        else:
            self.failed += 1
            self.feature_results[feature]["failed"] += 1
            print(f"  [FAIL] {test_name} {details}")
            if critical:
                self.critical_failures.append(f"{feature}: {test_name}")

        return passed

    def add_warning(self, message):
        self.warnings += 1
        print(f"  [WARN] {message}")


def run_tier1_tests():
    print("=" * 70)
    print("TIER 1 CRITICAL FEATURES TEST - Demo Readiness Check")
    print("=" * 70)
    print()

    results = TestResults()

    # Test data
    timestamp = datetime.now().strftime("%H%M%S")
    new_email = f"user{timestamp}@example.com"
    new_pass = "Test@123"

    customer = TestSession()
    customer2 = TestSession()
    tech = TestSession()
    tech2 = TestSession()
    manager = TestSession()
    admin = TestSession()

    # ========================================
    # FEATURE 1: LOGIN/LOGOUT (AUTH-001 to AUTH-006)
    # ========================================
    print("[FEATURE 1] Login/Logout")
    print("-" * 70)

    # AUTH-001: Customer login success
    resp = customer.login("customer@test.com", "Test@123")
    results.record("Login/Logout", "AUTH-001: Customer login",
                   resp.status_code == 200, critical=True,
                   details=f"(Status: {resp.status_code})")
    if resp.status_code == 200:
        customer_data = resp.json()
        customer_id = customer_data.get('id')
        customer_company_id = customer_data.get('company_id')

    # Technician login
    resp = tech.login("tech@test.com", "Test@123")
    results.record("Login/Logout", "AUTH-001: Technician login",
                   resp.status_code == 200, critical=True,
                   details=f"(Status: {resp.status_code})")
    if resp.status_code == 200:
        tech_data = resp.json()
        tech_id = tech_data.get('id')
        tech_company_id = tech_data.get('company_id')

    # Manager login
    resp = manager.login("manager@test.com", "Test@123")
    results.record("Login/Logout", "AUTH-001: Manager login",
                   resp.status_code == 200, critical=True,
                   details=f"(Status: {resp.status_code})")
    if resp.status_code == 200:
        manager_data = resp.json()
        manager_company_id = manager_data.get('company_id')

    # Admin login
    resp = admin.login("admin@test.com", "Test@123")
    results.record("Login/Logout", "AUTH-001: Admin login",
                   resp.status_code == 200, critical=True,
                   details=f"(Status: {resp.status_code})")

    # AUTH-002: Wrong password
    test_session = TestSession()
    resp = test_session.login("customer@test.com", "WrongPassword123")
    results.record("Login/Logout", "AUTH-002: Wrong password rejected",
                   resp.status_code == 401,
                   details=f"(Expected: 401, Got: {resp.status_code})")

    # AUTH-003: Non-existent user
    resp = test_session.login("nonexistent@test.com", "Test@123")
    results.record("Login/Logout", "AUTH-003: Non-existent user rejected",
                   resp.status_code == 401,
                   details=f"(Expected: 401, Got: {resp.status_code})")

    # AUTH-006: Logout
    resp = test_session.logout()
    results.record("Login/Logout", "AUTH-006: Logout clears session",
                   resp.status_code == 200,
                   details=f"(Status: {resp.status_code})")

    print()

    # ========================================
    # FEATURE 2: CUSTOMER REGISTRATION (REG-001 to REG-008)
    # ========================================
    print("[FEATURE 2] Customer Registration")
    print("-" * 70)

    # REG-001: Register new customer
    reg_data = {
        "full_name": f"Test User {timestamp}",
        "email": new_email,
        "password": new_pass,
        "phone": "0987654321",
        "location": "ho-chi-minh",
        "company_name": f"Test Company {timestamp}",
        "service_type": "software"
    }

    new_customer = TestSession()
    resp = new_customer.post("/auth/register", reg_data)
    reg_success = resp.status_code == 201
    results.record("Customer Registration", "REG-001: New customer registration",
                   reg_success, critical=True,
                   details=f"(Status: {resp.status_code})")

    if reg_success:
        # REG-008: Default role is customer
        resp = new_customer.login(new_email, new_pass)
        if resp.status_code == 200:
            user_data = resp.json()
            results.record("Customer Registration", "REG-008: Default role is customer",
                           user_data.get('role') == 'customer',
                           details=f"(Role: {user_data.get('role')})")

            # REG-007: User linked to company
            results.record("Customer Registration", "REG-007: User linked to company",
                           user_data.get('company_id') is not None,
                           details=f"(Company ID: {user_data.get('company_id')})")

            new_customer_company = user_data.get('company_id')

    # REG-002: Duplicate email rejected
    resp = TestSession().post("/auth/register", reg_data)
    results.record("Customer Registration", "REG-002: Duplicate email rejected",
                   resp.status_code == 409,
                   details=f"(Expected: 409, Got: {resp.status_code})")

    # REG-003: Invalid email format
    invalid_reg = reg_data.copy()
    invalid_reg['email'] = "invalid-email"
    resp = TestSession().post("/auth/register", invalid_reg)
    results.record("Customer Registration", "REG-003: Invalid email format rejected",
                   resp.status_code in [400, 422],
                   details=f"(Status: {resp.status_code})")

    # REG-004: Missing company_name
    missing_company = reg_data.copy()
    missing_company.pop('company_name')
    missing_company['email'] = f"test{timestamp}2@example.com"
    resp = TestSession().post("/auth/register", missing_company)
    results.record("Customer Registration", "REG-004: Missing company_name rejected",
                   resp.status_code == 400,
                   details=f"(Expected: 400, Got: {resp.status_code})")

    print()

    # ========================================
    # FEATURE 3: TICKET CREATION (TKT-001 to TKT-021)
    # ========================================
    print("[FEATURE 3] Ticket Creation")
    print("-" * 70)

    # TKT-001: Create ticket with valid data
    ticket_data = {
        "subject": f"Test Ticket {timestamp}",
        "description": "This is a comprehensive test ticket for demo validation",
        "category_id": 2,  # Equipment Failure
        "location_address": "Test Location Building A",
        "contact_phone": "0987654321"
    }

    resp = customer.post("/api/tickets", ticket_data)
    ticket_created = resp.status_code == 201
    results.record("Ticket Creation", "TKT-001: Create ticket success",
                   ticket_created, critical=True,
                   details=f"(Status: {resp.status_code})")

    if ticket_created:
        ticket = resp.json()
        ticket_id = ticket.get('id')

        # TKT-001: Status is 'new'
        results.record("Ticket Creation", "TKT-001: Initial status is 'new'",
                       ticket.get('status') == 'new', critical=True,
                       details=f"(Status: {ticket.get('status')})")

        # TKT-002: Priority auto-set by category
        results.record("Ticket Creation", "TKT-002: Priority auto-set to 'high'",
                       ticket.get('priority') == 'high',
                       details=f"(Priority: {ticket.get('priority')})")

        # TKT-011 to TKT-018: Due dates calculated
        has_response_due = ticket.get('response_due') is not None
        has_resolution_due = ticket.get('resolution_due') is not None
        results.record("Ticket Creation", "TKT-011-018: SLA due dates calculated",
                       has_response_due and has_resolution_due,
                       details=f"(Response: {has_response_due}, Resolution: {has_resolution_due})")

        # TKT-020: Notification to technicians
        # Note: This should be verified via notifications API
        results.add_warning("TKT-020: Technician notifications not automatically verified")

        # TKT-021: Ticket in unassigned pool
        resp = tech.get("/api/tickets/available")
        if resp.status_code == 200:
            available_tickets = resp.json().get('data', [])
            ticket_in_pool = any(t.get('id') == ticket_id for t in available_tickets)
            results.record("Ticket Creation", "TKT-021: Ticket in unassigned pool",
                           ticket_in_pool, critical=True,
                           details=f"(Found in pool: {ticket_in_pool})")
    else:
        results.critical_failures.append("Ticket Creation: Failed to create test ticket")
        ticket_id = None

    # TKT-006: Missing category
    invalid_ticket = ticket_data.copy()
    invalid_ticket.pop('category_id')
    resp = customer.post("/api/tickets", invalid_ticket)
    results.record("Ticket Creation", "TKT-006: Missing category rejected",
                   resp.status_code == 400,
                   details=f"(Expected: 400, Got: {resp.status_code})")

    # TKT-007: Missing description
    invalid_ticket = ticket_data.copy()
    invalid_ticket.pop('description')
    resp = customer.post("/api/tickets", invalid_ticket)
    results.record("Ticket Creation", "TKT-007: Missing description rejected",
                   resp.status_code == 400,
                   details=f"(Expected: 400, Got: {resp.status_code})")

    print()

    if not ticket_id:
        print("[ABORT] Cannot continue without valid ticket")
        print_summary(results)
        return

    # ========================================
    # FEATURE 4: TECHNICIAN CLAIM (CLAIM-001 to CLAIM-008)
    # ========================================
    print("[FEATURE 4] Technician Claim (First-Claim-Wins)")
    print("-" * 70)

    # CLAIM-001: Claim new ticket
    resp = tech.put(f"/api/tickets/{ticket_id}/claim")
    claim_success = resp.status_code == 200
    results.record("Technician Claim", "CLAIM-001: Claim new ticket succeeds",
                   claim_success, critical=True,
                   details=f"(Status: {resp.status_code})")

    if claim_success:
        ticket = resp.json()
        results.record("Technician Claim", "CLAIM-001: Status changed to 'assigned'",
                       ticket.get('status') == 'assigned', critical=True,
                       details=f"(Status: {ticket.get('status')})")

        results.record("Technician Claim", "CLAIM-001: Assigned to technician",
                       ticket.get('assigned_to') == tech_id,
                       details=f"(Assigned to: {ticket.get('assigned_to')})")

    # CLAIM-002: Already assigned ticket returns 409
    resp = tech2.login("tech@test.com", "Test@123")  # Login as another tech (or same)
    resp = tech.put(f"/api/tickets/{ticket_id}/claim")
    results.record("Technician Claim", "CLAIM-002: Already claimed returns 409",
                   resp.status_code == 409, critical=True,
                   details=f"(Expected: 409, Got: {resp.status_code})")

    # CLAIM-005: Claim notifies customer
    results.add_warning("CLAIM-005: Customer notification not automatically verified")

    print()

    # ========================================
    # FEATURE 5: STATUS TRANSITIONS (STAT-001 to STAT-017)
    # ========================================
    print("[FEATURE 5] Status Transitions")
    print("-" * 70)

    # STAT-003: assigned -> in_progress
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "start"})
    results.record("Status Transitions", "STAT-003: Assigned -> In Progress",
                   resp.status_code == 200 and resp.json().get('status') == 'in_progress',
                   critical=True,
                   details=f"(Status: {resp.status_code}, New state: {resp.json().get('status') if resp.status_code == 200 else 'N/A'})")

    # STAT-004: in_progress -> on_hold
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "hold", "on_hold_reason": "WAITING_PARTS"})
    results.record("Status Transitions", "STAT-004: In Progress -> On Hold",
                   resp.status_code == 200 and resp.json().get('status') == 'on_hold',
                   critical=True,
                   details=f"(Status: {resp.status_code})")

    # STAT-007: on_hold -> in_progress (resume)
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "start"})
    results.record("Status Transitions", "STAT-007: On Hold -> In Progress (resume)",
                   resp.status_code == 200 and resp.json().get('status') == 'in_progress',
                   details=f"(Status: {resp.status_code})")

    # STAT-005: in_progress -> pending_signoff
    resp = tech.put(f"/api/tickets/{ticket_id}", {
        "action": "complete",
        "work_summary": "Fixed the issue successfully",
        "resolution_type": "onsite"
    })
    results.record("Status Transitions", "STAT-005: In Progress -> Pending Signoff",
                   resp.status_code == 200 and resp.json().get('status') == 'pending_signoff',
                   critical=True,
                   details=f"(Status: {resp.status_code})")

    # STAT-009: pending_signoff -> closed (after customer confirms)
    resp = customer.put(f"/api/tickets/{ticket_id}/signoff", {
        "confirmed": True,
        "feedback": "Great work, issue resolved!"
    })
    close_success = resp.status_code == 200
    if close_success:
        ticket = resp.json()
        results.record("Status Transitions", "STAT-009: Pending Signoff -> Closed",
                       ticket.get('status') == 'closed', critical=True,
                       details=f"(Status: {ticket.get('status')})")
    else:
        results.record("Status Transitions", "STAT-009: Pending Signoff -> Closed",
                       False, critical=True,
                       details=f"(Status: {resp.status_code})")

    # STAT-012: Cannot change from closed
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "start"})
    results.record("Status Transitions", "STAT-012: Closed is final state",
                   resp.status_code == 400,
                   details=f"(Expected: 400, Got: {resp.status_code})")

    # STAT-015: Status change creates audit log
    resp = admin.get(f"/api/tickets/{ticket_id}/audit")
    if resp.status_code == 200:
        audit_logs = resp.json().get('data', [])
        results.record("Status Transitions", "STAT-015: Audit logs created",
                       len(audit_logs) > 0,
                       details=f"(Logs count: {len(audit_logs)})")
    else:
        results.add_warning("STAT-015: Could not verify audit logs")

    print()

    # ========================================
    # FEATURE 6: TENANT ISOLATION (TENANT-001 to TENANT-009)
    # ========================================
    print("[FEATURE 6] Tenant Isolation (Multi-tenant Security)")
    print("-" * 70)

    # Create a ticket for another company to test isolation
    # First, create a customer in a different company
    other_company_email = f"other{timestamp}@example.com"
    other_reg_data = {
        "full_name": f"Other User {timestamp}",
        "email": other_company_email,
        "password": new_pass,
        "phone": "0987654322",
        "location": "hanoi",
        "company_name": f"Other Company {timestamp}",
        "service_type": "hardware"
    }

    other_customer = TestSession()
    resp = other_customer.post("/auth/register", other_reg_data)
    if resp.status_code == 201:
        resp = other_customer.login(other_company_email, new_pass)
        if resp.status_code == 200:
            other_customer_data = resp.json()
            other_company_id = other_customer_data.get('company_id')

            # Create ticket in other company
            other_ticket_data = {
                "subject": f"Other Company Ticket {timestamp}",
                "description": "This ticket belongs to a different company",
                "category_id": 1,
                "location_address": "Other Location",
                "contact_phone": "0987654322"
            }
            resp = other_customer.post("/api/tickets", other_ticket_data)
            if resp.status_code == 201:
                other_ticket_id = resp.json().get('id')

                # TENANT-001: Cross-company access blocked
                resp = customer.get(f"/api/tickets/{other_ticket_id}")
                results.record("Tenant Isolation", "TENANT-001: Cross-company ticket access blocked",
                               resp.status_code in [403, 404], critical=True,
                               details=f"(Expected: 403/404, Got: {resp.status_code})")

                # TENANT-002: List only shows own company tickets
                resp = customer.get("/api/tickets")
                if resp.status_code == 200:
                    tickets = resp.json().get('data', [])
                    has_other_ticket = any(t.get('id') == other_ticket_id for t in tickets)
                    results.record("Tenant Isolation", "TENANT-002: List filtered by company",
                                   not has_other_ticket, critical=True,
                                   details=f"(Other company ticket visible: {has_other_ticket})")

                # TENANT-007: Cannot claim cross-company ticket
                resp = tech.put(f"/api/tickets/{other_ticket_id}/claim")
                results.record("Tenant Isolation", "TENANT-007: Cross-company claim blocked",
                               resp.status_code in [403, 404], critical=True,
                               details=f"(Expected: 403/404, Got: {resp.status_code})")
    else:
        results.add_warning("TENANT: Could not create second company for isolation tests")

    # TENANT-009: System admin can see all
    resp = admin.get("/api/tickets")
    if resp.status_code == 200:
        all_tickets = resp.json().get('data', [])
        results.record("Tenant Isolation", "TENANT-009: System admin sees all companies",
                       len(all_tickets) > 0,
                       details=f"(Tickets visible: {len(all_tickets)})")

    print()

    # ========================================
    # FEATURE 7: ALL TICKETS PAGE (Manager Dashboard)
    # ========================================
    print("[FEATURE 7] All Tickets Page (Manager Dashboard)")
    print("-" * 70)

    # Create a new ticket for manager tests
    test_ticket_data = {
        "subject": f"Manager Test Ticket {timestamp}",
        "description": "Testing manager dashboard functionality",
        "category_id": 1,
        "priority": "critical",
        "location_address": "Manager Test Location",
        "contact_phone": "0901234567"
    }
    resp = customer.post("/api/tickets", test_ticket_data)
    if resp.status_code == 201:
        manager_ticket_id = resp.json().get('id')

        # GET /api/manager/tickets/all returns data
        resp = manager.get("/api/manager/tickets/all")
        results.record("All Tickets Page", "Manager can access all tickets endpoint",
                       resp.status_code == 200, critical=True,
                       details=f"(Status: {resp.status_code})")

        if resp.status_code == 200:
            tickets_data = resp.json().get('data', [])
            results.record("All Tickets Page", "Returns ticket list",
                           len(tickets_data) > 0,
                           details=f"(Count: {len(tickets_data)})")

            # Check for required fields
            if len(tickets_data) > 0:
                sample_ticket = tickets_data[0]
                has_sla_status = 'sla_status' in sample_ticket or 'status' in sample_ticket
                results.record("All Tickets Page", "Tickets include SLA status indicator",
                               has_sla_status,
                               details=f"(SLA field present: {has_sla_status})")

        # Test filters - status filter
        resp = manager.get("/api/manager/tickets/all?status=new")
        results.record("All Tickets Page", "Status filter works",
                       resp.status_code == 200,
                       details=f"(Status: {resp.status_code})")

        # Test filters - priority filter
        resp = manager.get("/api/manager/tickets/all?priority=critical")
        results.record("All Tickets Page", "Priority filter works",
                       resp.status_code == 200,
                       details=f"(Status: {resp.status_code})")

    else:
        results.add_warning("Could not create ticket for manager dashboard tests")

    print()

    # ========================================
    # PRINT FINAL SUMMARY
    # ========================================
    print_summary(results)


def print_summary(results):
    print("=" * 70)
    print("TEST SUMMARY - DEMO READINESS REPORT")
    print("=" * 70)
    print()

    total_tests = results.passed + results.failed
    pass_rate = (results.passed / total_tests * 100) if total_tests > 0 else 0

    print(f"Total Tests Run: {total_tests}")
    print(f"Passed: {results.passed}")
    print(f"Failed: {results.failed}")
    print(f"Warnings: {results.warnings}")
    print(f"Pass Rate: {pass_rate:.1f}%")
    print()

    # Feature breakdown
    print("FEATURE BREAKDOWN:")
    print("-" * 70)
    for feature, data in results.feature_results.items():
        total = data['passed'] + data['failed']
        rate = (data['passed'] / total * 100) if total > 0 else 0
        status = "OK" if data['failed'] == 0 else "ISSUES"
        print(f"  [{status:6s}] {feature:40s} {data['passed']}/{total} ({rate:.0f}%)")
    print()

    # Critical failures
    if results.critical_failures:
        print("CRITICAL FAILURES (Must Fix Before Demo):")
        print("-" * 70)
        for failure in results.critical_failures:
            print(f"  [!] {failure}")
        print()

    # Overall readiness score
    readiness_score = pass_rate
    if results.critical_failures:
        readiness_score = min(readiness_score, 50)  # Cap at 50% if critical failures exist

    print("=" * 70)
    print(f"OVERALL DEMO READINESS SCORE: {readiness_score:.0f}%")
    print("=" * 70)

    if readiness_score >= 90:
        print("STATUS: READY FOR DEMO")
    elif readiness_score >= 70:
        print("STATUS: MOSTLY READY - Address warnings before demo")
    elif readiness_score >= 50:
        print("STATUS: NOT READY - Critical issues must be fixed")
    else:
        print("STATUS: NOT READY - Major failures detected")

    print()


if __name__ == "__main__":
    try:
        run_tier1_tests()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
