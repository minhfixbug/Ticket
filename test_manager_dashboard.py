"""
Test Manager Dashboard - verify stats, team, unassigned tickets, and WebSocket.
Uses Playwright to test the manager dashboard.
"""
from playwright.sync_api import sync_playwright
import time

def test_manager_dashboard():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        console_messages = []
        page.on("console", lambda msg: console_messages.append(f"{msg.type}: {msg.text}"))
        
        try:
            # Navigate to login
            print("1. Navigating to login...")
            page.goto("http://localhost:4444/login", wait_until="networkidle", timeout=15000)
            
            # Login as manager
            print("2. Logging in as manager...")
            page.fill('#email', 'manager@test.com')
            page.fill('#password', 'Test@123')
            page.click('button[type="submit"]')
            page.wait_for_load_state("networkidle", timeout=15000)
            time.sleep(2)
            
            # Check current URL
            print(f"3. Current URL after login: {page.url}")
            page.screenshot(path="manager_after_login.png")
            
            # Navigate to manager dashboard
            print("4. Navigating to manager dashboard...")
            page.goto("http://localhost:4444/manager", wait_until="networkidle", timeout=15000)
            time.sleep(3)
            
            # Take screenshot
            page.screenshot(path="manager_dashboard.png", full_page=True)
            print("5. Screenshot saved to manager_dashboard.png")
            
            # Check for stat cards
            stat_cards = page.query_selector_all(".stat-card")
            print(f"6. Stat cards found: {len(stat_cards)}")
            
            # Get stat card values
            for i, card in enumerate(stat_cards[:4]):
                value_el = card.query_selector(".stat-value")
                if value_el:
                    print(f"   Stat card {i+1} value: {value_el.inner_text()}")
            
            # Check for unassigned tickets grid
            unassigned_grid = page.query_selector("#unassignedTicketsGrid")
            print(f"7. Unassigned tickets grid found: {unassigned_grid is not None}")
            
            # Check for team grid
            team_grid = page.query_selector("#teamGrid")
            print(f"8. Team grid found: {team_grid is not None}")
            
            # Check elements inside grids
            ticket_cards = page.query_selector_all(".ticket-card")
            team_cards = page.query_selector_all(".team-card")
            print(f"9. Ticket cards found: {len(ticket_cards)}")
            print(f"10. Team cards found: {len(team_cards)}")
            
            # Check for WebSocket connection
            ws_connected = any("WebSocket connected" in msg for msg in console_messages)
            print(f"11. WebSocket connected: {ws_connected}")
            
            # Check for any errors
            errors = [msg for msg in console_messages if "error" in msg.lower()]
            print(f"12. Console errors count: {len(errors)}")
            
            print("\n--- Console Messages (first 20) ---")
            for msg in console_messages[:20]:
                print(f"  {msg}")
                
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            page.screenshot(path="manager_error.png")
        finally:
            browser.close()

if __name__ == "__main__":
    test_manager_dashboard()
