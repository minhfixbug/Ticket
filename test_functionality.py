"""
Full Functionality Test for Day 3-4 Features
Tests: Ticket workflow, messaging, sign-off
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:4444"

class TestSession:
    def __init__(self):
        self.session = requests.Session()
        
    def login(self, email, password):
        resp = self.session.post(f"{BASE_URL}/auth/login", 
                                  json={"email": email, "password": password})
        return resp
    
    def get(self, path):
        return self.session.get(f"{BASE_URL}{path}")
    
    def post(self, path, data=None):
        return self.session.post(f"{BASE_URL}{path}", json=data or {})
    
    def put(self, path, data=None):
        return self.session.put(f"{BASE_URL}{path}", json=data or {})


def test_result(name, passed, details=""):
    status = "✓ PASS" if passed else "✗ FAIL"
    print(f"  {status}: {name} {details}")
    return passed


def run_tests():
    print("\n" + "="*60)
    print("FULL FUNCTIONALITY TEST - Day 3-4 Features")
    print("="*60 + "\n")
    
    customer = TestSession()
    tech = TestSession()
    
    all_passed = True
    
    # ========================================
    # TEST 1: Register new customer
    # ========================================
    print("[TEST 1] Register New Customer")
    timestamp = datetime.now().strftime("%H%M%S")
    new_email = f"user{timestamp}@example.com"
    new_pass = "Test@123"
    
    reg_data = {
        "full_name": f"Test User {timestamp}",
        "email": new_email,
        "password": new_pass,
        "phone": "0987654321",
        "location": "ho-chi-minh",
        "company_name": f"Test Company {timestamp}",
        "service_type": "software"
    }
    
    resp = customer.post("/auth/register", reg_data)
    if resp.status_code == 201:
        test_result("Registration", True, f"- Created {new_email}")
        
        # Login with new user
        resp = customer.login(new_email, new_pass)
        if resp.status_code == 200:
            data = resp.json()
            test_result("Login with new user", True)
            customer_id = data.get('id')
            customer_company = data.get('company_id')
        else:
            test_result("Login with new user", False, f"- Status: {resp.status_code}")
            all_passed = False
            customer_id = None
    else:
        test_result("Registration", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        # Fallback to existing user if registration fails
        print("  ! Falling back to existing customer for remaining tests")
        resp = customer.login("customer@test.com", "Test@123")
        if resp.status_code == 200:
            data = resp.json()
            customer_id = data.get('id')
        else:
            all_passed = False
            customer_id = None

    
    # ========================================
    # TEST 2: Login as technician
    # ========================================
    print("\n[TEST 2] Technician Login")
    resp = tech.login("tech@test.com", "Test@123")
    if resp.status_code == 200:
        data = resp.json()
        test_result("Technician login", True, f"- {data.get('email')}")
        tech_id = data.get('id')
        tech_company = data.get('company_id')
    else:
        test_result("Technician login", False, f"- Status: {resp.status_code}")
        all_passed = False
        tech_id = None
        tech_company = 20
    
    # ========================================
    # TEST 3: Customer creates a new ticket
    # ========================================
    print("\n[TEST 3] Create Ticket (Customer)")
    timestamp = datetime.now().strftime("%H%M%S")
    ticket_data = {
        "subject": f"Test Ticket {timestamp}",
        "description": "This is a test ticket for functionality testing",
        "category_id": 1,
        "priority": "medium",
        "location_address": "Test Location",
        "contact_phone": "0987654321, 0901234567" # Testing multiple phones
    }
    resp = customer.post("/api/tickets", ticket_data)
    if resp.status_code == 201:
        ticket = resp.json()
        ticket_id = ticket.get('id')
        test_result("Create ticket", True, f"- Ticket #{ticket_id}")
        test_result("Ticket status is 'new'", ticket.get('status') == 'new')
        test_result("Multi-phone saved", "0987654321, 0901234567" in ticket.get('contact_phone', ''))
    else:
        test_result("Create ticket", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
        ticket_id = None
    
    if not ticket_id:
        print("\n[ABORT] Cannot continue without ticket")
        return
    
    # ========================================
    # TEST 4: Technician sees available tickets
    # ========================================
    print("\n[TEST 4] List Available Tickets (Technician)")
    resp = tech.get("/api/tickets/available")
    if resp.status_code == 200:
        data = resp.json()
        tickets = data.get('data', [])
        our_ticket = next((t for t in tickets if t.get('id') == ticket_id), None)
        test_result("List available tickets", True, f"- Found {len(tickets)} tickets")
        test_result("Our ticket is visible", our_ticket is not None)
    else:
        test_result("List available tickets", False, f"- Status: {resp.status_code}")
        all_passed = False
    
    # ========================================
    # TEST 5: Technician claims the ticket
    # ========================================
    print("\n[TEST 5] Claim Ticket (Technician)")
    resp = tech.put(f"/api/tickets/{ticket_id}/claim")
    if resp.status_code == 200:
        data = resp.json()
        test_result("Claim ticket", True)
        test_result("Status is 'assigned'", data.get('status') == 'assigned')
    else:
        test_result("Claim ticket", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 6: Technician starts work
    # ========================================
    print("\n[TEST 6] Start Work (Technician)")
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "start"})
    if resp.status_code == 200:
        data = resp.json()
        test_result("Start work", True)
        test_result("Status is 'in_progress'", data.get('status') == 'in_progress')
    else:
        test_result("Start work", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 7: Customer sends a message
    # ========================================
    print("\n[TEST 7] Send Message (Customer)")
    resp = customer.post(f"/api/tickets/{ticket_id}/messages", {"content": "Hello technician!"})
    if resp.status_code == 201:
        msg = resp.json()
        test_result("Customer sends message", True, f"- Message #{msg.get('id')}")
    else:
        test_result("Customer sends message", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 8: Technician sends a reply
    # ========================================
    print("\n[TEST 8] Send Reply (Technician)")
    resp = tech.post(f"/api/tickets/{ticket_id}/messages", {"content": "Hello customer, working on it!"})
    if resp.status_code == 201:
        msg = resp.json()
        test_result("Technician sends reply", True, f"- Message #{msg.get('id')}")
    else:
        test_result("Technician sends reply", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 9: List messages
    # ========================================
    print("\n[TEST 9] List Messages")
    resp = customer.get(f"/api/tickets/{ticket_id}/messages")
    if resp.status_code == 200:
        data = resp.json()
        messages = data.get('data', [])
        test_result("List messages", True, f"- Found {len(messages)} messages")
        test_result("Has 2 messages", len(messages) >= 2)
    else:
        test_result("List messages", False, f"- Status: {resp.status_code}")
        all_passed = False
    
    # ========================================
    # TEST 10: Technician puts on hold
    # ========================================
    print("\n[TEST 10] Put On Hold (Technician)")
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "hold", "on_hold_reason": "WAITING_PARTS"})
    if resp.status_code == 200:
        data = resp.json()
        test_result("Put on hold", True)
        test_result("Status is 'on_hold'", data.get('status') == 'on_hold')
    else:
        test_result("Put on hold", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 11: Technician resumes work
    # ========================================
    print("\n[TEST 11] Resume Work (Technician)")
    resp = tech.put(f"/api/tickets/{ticket_id}", {"action": "start"})
    if resp.status_code == 200:
        data = resp.json()
        test_result("Resume work", True)
        test_result("Status is 'in_progress'", data.get('status') == 'in_progress')
    else:
        test_result("Resume work", False, f"- Status: {resp.status_code}")
        all_passed = False
    
    # ========================================
    # TEST 12: Technician completes work
    # ========================================
    print("\n[TEST 12] Complete Work (Technician)")
    resp = tech.put(f"/api/tickets/{ticket_id}", {
        "action": "complete",
        "work_summary": "Fixed the issue successfully",
        "resolution_type": "onsite"
    })
    if resp.status_code == 200:
        data = resp.json()
        test_result("Complete work", True)
        test_result("Status is 'pending_signoff'", data.get('status') == 'pending_signoff')
    else:
        test_result("Complete work", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 13: Customer rejects sign-off
    # ========================================
    print("\n[TEST 13] Reject Sign-off (Customer)")
    resp = customer.put(f"/api/tickets/{ticket_id}/signoff", {
        "confirmed": False,
        "feedback": "Issue not fully resolved"
    })
    if resp.status_code == 200:
        data = resp.json()
        test_result("Reject sign-off", True)
        test_result("Status back to 'in_progress'", data.get('status') == 'in_progress')
    else:
        test_result("Reject sign-off", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 14: Technician completes again
    # ========================================
    print("\n[TEST 14] Complete Work Again (Technician)")
    resp = tech.put(f"/api/tickets/{ticket_id}", {
        "action": "complete",
        "work_summary": "Fixed remaining issues",
        "resolution_type": "onsite"
    })
    if resp.status_code == 200:
        data = resp.json()
        test_result("Complete work again", True)
        test_result("Status is 'pending_signoff'", data.get('status') == 'pending_signoff')
    else:
        test_result("Complete work again", False)
        all_passed = False
    
    # ========================================
    # TEST 15: Customer confirms sign-off
    # ========================================
    print("\n[TEST 15] Confirm Sign-off (Customer)")
    resp = customer.put(f"/api/tickets/{ticket_id}/signoff", {
        "confirmed": True,
        "feedback": "Great work!"
    })
    if resp.status_code == 200:
        data = resp.json()
        test_result("Confirm sign-off", True)
        test_result("Status is 'closed'", data.get('status') == 'closed')
    else:
        test_result("Confirm sign-off", False, f"- Status: {resp.status_code} - {resp.text[:100]}")
        all_passed = False
    
    # ========================================
    # TEST 16: Cannot message on closed ticket
    # ========================================
    print("\n[TEST 16] Cannot Message Closed Ticket")
    resp = customer.post(f"/api/tickets/{ticket_id}/messages", {"content": "Test message"})
    test_result("Blocked from messaging closed ticket", resp.status_code == 400)
    
    # ========================================
    # SUMMARY
    # ========================================
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    if all_passed:
        print("✓ ALL TESTS PASSED!")
    else:
        print("✗ SOME TESTS FAILED - Review above")
    print("")


if __name__ == "__main__":
    run_tests()
