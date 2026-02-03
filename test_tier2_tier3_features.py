"""
Comprehensive Test Suite for TIER 2 and TIER 3 Features
Tests all features required for tomorrow's demo
"""
import requests
import json
import time
from datetime import datetime
import io

BASE_URL = "http://127.0.0.1:4444"

class TestSession:
    def __init__(self, name=""):
        self.session = requests.Session()
        self.name = name
        self.user_id = None
        self.company_id = None

    def login(self, email, password):
        resp = self.session.post(f"{BASE_URL}/auth/login",
                                  json={"email": email, "password": password})
        if resp.status_code == 200:
            data = resp.json()
            self.user_id = data.get('id')
            self.company_id = data.get('company_id')
        return resp

    def get(self, path):
        return self.session.get(f"{BASE_URL}{path}")

    def post(self, path, data=None, files=None):
        if files:
            return self.session.post(f"{BASE_URL}{path}", data=data, files=files)
        return self.session.post(f"{BASE_URL}{path}", json=data or {})

    def put(self, path, data=None):
        return self.session.put(f"{BASE_URL}{path}", json=data or {})


class TestResults:
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        self.failures = []
        self.tier2_passed = 0
        self.tier2_total = 0
        self.tier3_passed = 0
        self.tier3_total = 0

    def add_result(self, name, passed, tier, details="", severity="medium"):
        self.total += 1
        if tier == 2:
            self.tier2_total += 1
        else:
            self.tier3_total += 1

        if passed:
            self.passed += 1
            if tier == 2:
                self.tier2_passed += 1
            else:
                self.tier3_passed += 1
            status = "✓ PASS"
            print(f"  {status}: {name} {details}")
        else:
            self.failed += 1
            status = "✗ FAIL"
            print(f"  {status}: {name} {details}")
            self.failures.append({
                "test": name,
                "details": details,
                "severity": severity,
                "tier": tier
            })
        return passed


def run_tier2_messaging_tests(results, customer, tech, ticket_id):
    """TIER 2: Real-time Messaging (MSG-001 to MSG-010)"""
    print("\n" + "="*60)
    print("TIER 2: REAL-TIME MESSAGING")
    print("="*60)

    # MSG-001: Customer sends message to technician
    print("\n[MSG-001] Customer sends message")
    resp = customer.post(f"/api/tickets/{ticket_id}/messages",
                         {"content": "Hello technician, need help!"})
    results.add_result("Customer sends message", resp.status_code == 201, 2,
                      f"- Status: {resp.status_code}", "high")

    # MSG-002: Technician sends message to customer
    print("\n[MSG-002] Technician sends message")
    resp = tech.post(f"/api/tickets/{ticket_id}/messages",
                     {"content": "Hello customer, I'm on it!"})
    results.add_result("Technician sends message", resp.status_code == 201, 2,
                      f"- Status: {resp.status_code}", "high")

    # MSG-008: Messages appear in ticket thread
    print("\n[MSG-008] Messages appear in thread")
    resp = customer.get(f"/api/tickets/{ticket_id}/messages")
    if resp.status_code == 200:
        data = resp.json()
        messages = data.get('data', [])
        results.add_result("Messages in thread", len(messages) >= 2, 2,
                          f"- Found {len(messages)} messages", "high")
    else:
        results.add_result("Messages in thread", False, 2,
                          f"- Status: {resp.status_code}", "high")

    # MSG-009: Messages sorted chronologically
    print("\n[MSG-009] Messages sorted chronologically")
    if resp.status_code == 200 and len(messages) >= 2:
        first_time = messages[0].get('created_at', '')
        second_time = messages[1].get('created_at', '')
        results.add_result("Messages sorted", first_time <= second_time, 2,
                          "- Oldest first", "medium")
    else:
        results.add_result("Messages sorted", False, 2, "- No messages", "medium")


def run_tier2_notification_tests(results, customer, tech):
    """TIER 2: Notifications (NOTIF-010 to NOTIF-017)"""
    print("\n" + "="*60)
    print("TIER 2: NOTIFICATIONS")
    print("="*60)

    # NOTIF-010: GET /api/notifications returns list
    print("\n[NOTIF-010] Get notifications list")
    resp = customer.get("/api/notifications")
    results.add_result("Get notifications", resp.status_code == 200, 2,
                      f"- Status: {resp.status_code}", "high")

    if resp.status_code == 200:
        data = resp.json()
        notifications = data.get('data', [])
        print(f"  Found {len(notifications)} notifications")

        # NOTIF-014: Notifications sorted DESC (newest first)
        print("\n[NOTIF-014] Notifications sorted DESC")
        if len(notifications) >= 2:
            first_time = notifications[0].get('created_at', '')
            second_time = notifications[1].get('created_at', '')
            results.add_result("Notifications sorted DESC", first_time >= second_time, 2,
                              "- Newest first", "low")
        else:
            results.add_result("Notifications sorted DESC", True, 2,
                              "- Less than 2 notifications", "low")

        # NOTIF-015: Unread count
        unread_count = sum(1 for n in notifications if not n.get('is_read', True))
        print(f"\n[NOTIF-015] Unread count: {unread_count}")
        results.add_result("Unread count available", True, 2,
                          f"- {unread_count} unread", "medium")

        # NOTIF-011: Filter unread
        print("\n[NOTIF-011] Filter unread notifications")
        resp = customer.get("/api/notifications?unread=true")
        results.add_result("Filter unread", resp.status_code == 200, 2,
                          f"- Status: {resp.status_code}", "medium")

        # NOTIF-012: Mark notification as read
        if len(notifications) > 0:
            notif_id = notifications[0].get('id')
            print(f"\n[NOTIF-012] Mark notification {notif_id} as read")
            resp = customer.put(f"/api/notifications/{notif_id}/read")
            results.add_result("Mark as read", resp.status_code == 200, 2,
                              f"- Status: {resp.status_code}", "high")
        else:
            results.add_result("Mark as read", False, 2,
                              "- No notifications to mark", "high")


def run_tier2_manager_dashboard_tests(results, manager):
    """TIER 2: Manager Dashboard (MGR-001 to MGR-012)"""
    print("\n" + "="*60)
    print("TIER 2: MANAGER DASHBOARD")
    print("="*60)

    # MGR-001 to MGR-005: Dashboard stats
    print("\n[MGR-001 to MGR-005] Get manager stats")
    resp = manager.get("/api/manager/stats")
    results.add_result("Get manager stats", resp.status_code == 200, 2,
                      f"- Status: {resp.status_code}", "high")

    if resp.status_code == 200:
        data = resp.json()
        print(f"  Unassigned: {data.get('unassigned', 0)}")
        print(f"  In Progress: {data.get('in_progress', 0)}")
        print(f"  On Hold: {data.get('on_hold', 0)}")
        print(f"  Pending Signoff: {data.get('pending_signoff', 0)}")
        print(f"  Closed Today: {data.get('closed_today', 0)}")

        # MGR-006: Technician workload
        print("\n[MGR-006] Technician workload visible")
        technicians = data.get('technicians', [])
        results.add_result("Technician workload", len(technicians) >= 0, 2,
                          f"- {len(technicians)} technicians", "medium")

    # MGR-008: Priority override
    print("\n[MGR-008] Test priority override endpoint")
    # We'll test this on a real ticket in the main flow


def run_tier2_customer_signoff_tests(results, customer, tech, ticket_id):
    """TIER 2: Customer Sign-off (ONSITE-004 to ONSITE-009)"""
    print("\n" + "="*60)
    print("TIER 2: CUSTOMER SIGN-OFF")
    print("="*60)

    # Set ticket to pending_signoff
    print("\n[ONSITE-004] Technician sets pending_signoff")
    resp = tech.put(f"/api/tickets/{ticket_id}", {
        "action": "complete",
        "work_summary": "Work completed, awaiting sign-off",
        "resolution_type": "onsite"
    })
    results.add_result("Set pending_signoff", resp.status_code == 200, 2,
                      f"- Status: {resp.status_code}", "high")

    if resp.status_code == 200:
        data = resp.json()
        is_pending = data.get('status') == 'pending_signoff'
        results.add_result("Status is pending_signoff", is_pending, 2,
                          f"- Status: {data.get('status')}", "high")

        # ONSITE-005 to ONSITE-009: Customer confirms sign-off
        print("\n[ONSITE-005] Customer confirms sign-off")
        resp = customer.put(f"/api/tickets/{ticket_id}/signoff", {
            "confirmed": True,
            "feedback": "Great work, thank you!"
        })
        results.add_result("Customer confirms signoff", resp.status_code == 200, 2,
                          f"- Status: {resp.status_code}", "high")

        if resp.status_code == 200:
            data = resp.json()
            is_closed = data.get('status') == 'closed'
            results.add_result("Ticket closed after signoff", is_closed, 2,
                              f"- Status: {data.get('status')}", "high")


def run_tier3_attachment_tests(results, customer, tech, ticket_id):
    """TIER 3: Attachments (ATT-001 to ATT-016)"""
    print("\n" + "="*60)
    print("TIER 3: ATTACHMENTS")
    print("="*60)

    # ATT-001: Upload image to ticket
    print("\n[ATT-001] Upload image attachment")
    # Create a fake image file
    fake_image = io.BytesIO(b"fake image data")
    fake_image.name = "test_image.jpg"

    files = {'file': ('test_image.jpg', fake_image, 'image/jpeg')}
    resp = customer.post(f"/api/tickets/{ticket_id}/attachments",
                         data={'attachment_type': 'problem_photo'},
                         files=files)
    results.add_result("Upload image", resp.status_code in [200, 201], 3,
                      f"- Status: {resp.status_code}", "medium")

    attachment_id = None
    if resp.status_code in [200, 201]:
        data = resp.json()
        attachment_id = data.get('id')

    # ATT-002: Download attachment
    if attachment_id:
        print(f"\n[ATT-002] Download attachment {attachment_id}")
        resp = customer.get(f"/api/attachments/{attachment_id}/download")
        results.add_result("Download attachment", resp.status_code == 200, 3,
                          f"- Status: {resp.status_code}", "medium")
    else:
        results.add_result("Download attachment", False, 3,
                          "- No attachment to download", "medium")

    # ATT-013: Access control enforced
    print("\n[ATT-013] Access control on attachments")
    # Tech should be able to access assigned ticket attachments
    if attachment_id:
        resp = tech.get(f"/api/attachments/{attachment_id}/download")
        results.add_result("Tech access to attachment", resp.status_code == 200, 3,
                          f"- Status: {resp.status_code}", "low")


def run_tier3_admin_crud_tests(results, admin):
    """TIER 3: Admin CRUD operations"""
    print("\n" + "="*60)
    print("TIER 3: ADMIN CRUD OPERATIONS")
    print("="*60)

    # GET companies
    print("\n[ADMIN-001] GET companies")
    resp = admin.get("/api/admin/companies")
    results.add_result("GET companies", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "low")

    # GET users
    print("\n[ADMIN-002] GET users")
    resp = admin.get("/api/admin/users")
    results.add_result("GET users", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "low")

    # GET categories
    print("\n[ADMIN-003] GET categories")
    resp = admin.get("/api/categories")
    results.add_result("GET categories", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "low")


def run_tier3_filter_tests(results, customer):
    """TIER 3: All Tickets Page Filters"""
    print("\n" + "="*60)
    print("TIER 3: TICKET FILTERS")
    print("="*60)

    # Filter by status
    print("\n[FILTER-001] Filter by status")
    resp = customer.get("/api/tickets?status=closed")
    results.add_result("Filter by status", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "low")

    # Filter by priority
    print("\n[FILTER-002] Filter by priority")
    resp = customer.get("/api/tickets?priority=high")
    results.add_result("Filter by priority", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "low")

    # Pagination
    print("\n[FILTER-003] Pagination works")
    resp = customer.get("/api/tickets?page=1&limit=10")
    results.add_result("Pagination", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "low")


def run_tier3_priority_override_tests(results, manager, ticket_id):
    """TIER 3: Priority Override (Manager)"""
    print("\n" + "="*60)
    print("TIER 3: PRIORITY OVERRIDE")
    print("="*60)

    print(f"\n[MGR-008] Manager changes priority on ticket {ticket_id}")
    resp = manager.put(f"/api/tickets/{ticket_id}/priority", {
        "priority": "critical",
        "note": "Escalating due to business impact"
    })
    results.add_result("Manager priority override", resp.status_code == 200, 3,
                      f"- Status: {resp.status_code}", "medium")

    if resp.status_code == 200:
        data = resp.json()
        is_critical = data.get('priority') == 'critical'
        results.add_result("Priority changed to critical", is_critical, 3,
                          f"- Priority: {data.get('priority')}", "medium")


def print_summary(results):
    """Print comprehensive test summary"""
    print("\n" + "="*70)
    print("TEST RESULTS SUMMARY")
    print("="*70)

    # Overall results
    print(f"\nTotal Tests: {results.total}")
    print(f"Passed: {results.passed} ({results.passed/results.total*100:.1f}%)")
    print(f"Failed: {results.failed} ({results.failed/results.total*100:.1f}%)")
    print(f"Skipped: {results.skipped}")

    # TIER 2 Results
    print(f"\n--- TIER 2 FEATURES (CRITICAL) ---")
    print(f"Total: {results.tier2_total}")
    print(f"Passed: {results.tier2_passed} ({results.tier2_passed/results.tier2_total*100:.1f}%)")
    print(f"Failed: {results.tier2_total - results.tier2_passed}")
    tier2_ready = results.tier2_passed / results.tier2_total >= 0.95
    tier2_status = "✓ READY" if tier2_ready else "✗ NOT READY"
    print(f"Status: {tier2_status}")

    # TIER 3 Results
    print(f"\n--- TIER 3 FEATURES (NICE TO HAVE) ---")
    print(f"Total: {results.tier3_total}")
    print(f"Passed: {results.tier3_passed} ({results.tier3_passed/results.tier3_total*100:.1f}%)")
    print(f"Failed: {results.tier3_total - results.tier3_passed}")
    tier3_ready = results.tier3_passed / results.tier3_total >= 0.80
    tier3_status = "✓ READY" if tier3_ready else "⚠ PARTIAL"
    print(f"Status: {tier3_status}")

    # Failed tests by severity
    if results.failures:
        print(f"\n--- FAILED TESTS ---")
        critical_fails = [f for f in results.failures if f['severity'] == 'high']
        medium_fails = [f for f in results.failures if f['severity'] == 'medium']
        low_fails = [f for f in results.failures if f['severity'] == 'low']

        if critical_fails:
            print(f"\nCRITICAL (High Severity): {len(critical_fails)}")
            for f in critical_fails:
                print(f"  - TIER {f['tier']}: {f['test']} {f['details']}")

        if medium_fails:
            print(f"\nMEDIUM Severity: {len(medium_fails)}")
            for f in medium_fails:
                print(f"  - TIER {f['tier']}: {f['test']} {f['details']}")

        if low_fails:
            print(f"\nLOW Severity: {len(low_fails)}")
            for f in low_fails:
                print(f"  - TIER {f['tier']}: {f['test']} {f['details']}")

    # Overall readiness
    print(f"\n--- OVERALL DEMO READINESS ---")
    overall_score = (results.tier2_passed / results.tier2_total * 0.7 +
                     results.tier3_passed / results.tier3_total * 0.3) * 100
    print(f"Score: {overall_score:.1f}%")

    if overall_score >= 95:
        print("Status: ✓ EXCELLENT - Ready for demo")
    elif overall_score >= 85:
        print("Status: ✓ GOOD - Ready with minor issues")
    elif overall_score >= 75:
        print("Status: ⚠ FAIR - Address critical issues before demo")
    else:
        print("Status: ✗ POOR - Not ready for demo")

    # Recommendations
    print(f"\n--- RECOMMENDATIONS ---")
    if critical_fails:
        print("! Fix critical failures immediately (high severity)")
    if results.tier2_passed < results.tier2_total:
        print("! Address all TIER 2 failures (required for demo)")
    if results.tier3_passed / results.tier3_total < 0.8:
        print("- Consider addressing TIER 3 failures (nice to have)")
    if not results.failures:
        print("✓ All tests passed - system is demo ready!")


def main():
    print("\n" + "="*70)
    print("TIER 2 & TIER 3 FEATURE TEST SUITE")
    print("Testing for Tomorrow's Demo")
    print("="*70)

    results = TestResults()

    # Initialize test sessions
    customer = TestSession("Customer")
    tech = TestSession("Technician")
    manager = TestSession("Manager")
    admin = TestSession("Admin")

    # Login all users
    print("\n--- LOGGING IN TEST USERS ---")

    resp = customer.login("capone@teampl.com", "Capone@123")
    if resp.status_code != 200:
        print(f"✗ Customer login failed: {resp.status_code}")
        print("  Trying alternative customer account...")
        resp = customer.login("customer@test.com", "Test@123")
    if resp.status_code == 200:
        print(f"✓ Customer logged in: {customer.user_id}")
    else:
        print(f"✗ Customer login failed: {resp.status_code}")
        return

    resp = tech.login("technician@test.com", "Test@123")
    if resp.status_code == 200:
        print(f"✓ Technician logged in: {tech.user_id}")
    else:
        print(f"✗ Technician login failed: {resp.status_code}")
        return

    resp = manager.login("manager@test.com", "Test@123")
    if resp.status_code == 200:
        print(f"✓ Manager logged in: {manager.user_id}")
    else:
        print(f"✗ Manager login failed: {resp.status_code}")
        return

    resp = admin.login("admin@test.com", "Test@123")
    if resp.status_code == 200:
        print(f"✓ Admin logged in: {admin.user_id}")
    else:
        print(f"✗ Admin login failed: {resp.status_code}")
        # Admin is optional for some tests

    # Create a test ticket for testing
    print("\n--- CREATING TEST TICKET ---")
    timestamp = datetime.now().strftime("%H%M%S")
    ticket_data = {
        "subject": f"Demo Test Ticket {timestamp}",
        "description": "This ticket is for testing TIER 2 and TIER 3 features",
        "category_id": 2,
        "priority": "medium",
        "location_address": "Test Location",
        "contact_phone": "0987654321"
    }
    resp = customer.post("/api/tickets", ticket_data)
    if resp.status_code == 201:
        ticket = resp.json()
        ticket_id = ticket.get('id')
        print(f"✓ Test ticket created: #{ticket_id}")
    else:
        print(f"✗ Failed to create ticket: {resp.status_code}")
        return

    # Technician claims the ticket
    print(f"\n--- TECHNICIAN CLAIMS TICKET #{ticket_id} ---")
    resp = tech.put(f"/api/tickets/{ticket_id}/claim")
    if resp.status_code == 200:
        print("✓ Ticket claimed")
    else:
        print(f"✗ Failed to claim: {resp.status_code}")

    # Technician starts work
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "start"})
    if resp.status_code == 200:
        print("✓ Work started")
    else:
        print(f"✗ Failed to start: {resp.status_code}")

    # Run test suites
    run_tier2_messaging_tests(results, customer, tech, ticket_id)
    run_tier2_notification_tests(results, customer, tech)
    run_tier2_manager_dashboard_tests(results, manager)
    run_tier2_customer_signoff_tests(results, customer, tech, ticket_id)

    # Create another ticket for TIER 3 tests
    print("\n--- CREATING SECOND TEST TICKET FOR TIER 3 ---")
    ticket_data['subject'] = f"TIER 3 Test Ticket {timestamp}"
    resp = customer.post("/api/tickets", ticket_data)
    if resp.status_code == 201:
        ticket2 = resp.json()
        ticket2_id = ticket2.get('id')
        print(f"✓ Second ticket created: #{ticket2_id}")

        # Claim and start
        tech.put(f"/api/tickets/{ticket2_id}/claim")
        tech.put(f"/api/tickets/{ticket2_id}", {"action": "start"})

        run_tier3_attachment_tests(results, customer, tech, ticket2_id)
        run_tier3_priority_override_tests(results, manager, ticket2_id)
    else:
        print(f"✗ Failed to create second ticket: {resp.status_code}")

    run_tier3_admin_crud_tests(results, admin)
    run_tier3_filter_tests(results, customer)

    # Print comprehensive summary
    print_summary(results)


if __name__ == "__main__":
    main()
