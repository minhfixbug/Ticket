"""
Test Admin Dashboard - verify audit logs and WebSocket functionality.
Uses Playwright to test the admin dashboard.
"""
from playwright.sync_api import sync_playwright
import time

def test_admin_dashboard():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        console_messages = []
        page.on("console", lambda msg: console_messages.append(f"{msg.type}: {msg.text}"))
        
        try:
            # Navigate to login - correct URL is /login, not /auth/login
            print("1. Navigating to login...")
            page.goto("http://localhost:4444/login", wait_until="networkidle", timeout=15000)
            
            # Take screenshot of login page
            page.screenshot(path="login_page.png")
            print("   Login page screenshot saved")
            
            # Check if login form exists
            email_input = page.query_selector('#email')
            password_input = page.query_selector('#password')
            print(f"   Email input found: {email_input is not None}")
            print(f"   Password input found: {password_input is not None}")
            
            if email_input and password_input:
                # Login as admin
                print("2. Logging in as admin...")
                page.fill('#email', 'admin@test.com')
                page.fill('#password', 'Test@123')
                page.click('button[type="submit"]')
                page.wait_for_load_state("networkidle", timeout=15000)
                time.sleep(2)
                
                # Check current URL
                print(f"3. Current URL after login: {page.url}")
                page.screenshot(path="after_login.png")
                
                # Navigate to admin dashboard
                print("4. Navigating to admin dashboard...")
                page.goto("http://localhost:4444/admin", wait_until="networkidle", timeout=15000)
                time.sleep(3)
                
                # Take screenshot
                page.screenshot(path="admin_dashboard.png", full_page=True)
                print("5. Screenshot saved to admin_dashboard.png")
                
                # Check for audit timeline element
                audit_el = page.query_selector(".audit-timeline")
                print(f"6. Audit timeline element found: {audit_el is not None}")
                
                # Check for stat cards
                stat_cards = page.query_selector_all(".stat-card")
                print(f"7. Stat cards found: {len(stat_cards)}")
                
                # Check for chart canvases
                status_chart = page.query_selector("#statusChart")
                priority_chart = page.query_selector("#priorityChart")
                print(f"8. Status chart found: {status_chart is not None}")
                print(f"9. Priority chart found: {priority_chart is not None}")
                
                # Get stat card values
                for i, card in enumerate(stat_cards[:6]):
                    value_el = card.query_selector(".stat-value")
                    if value_el:
                        print(f"   Stat card {i+1} value: {value_el.inner_text()}")
                
                # Check for WebSocket connection
                ws_connected = any("WebSocket connected" in msg for msg in console_messages)
                print(f"10. WebSocket connected: {ws_connected}")
                
                # Check for any errors
                errors = [msg for msg in console_messages if "error" in msg.lower()]
                print(f"11. Console errors count: {len(errors)}")
                
                print("\n--- Console Messages (first 30) ---")
                for msg in console_messages[:30]:
                    print(f"  {msg}")
            else:
                print("ERROR: Login form not found!")
                print(f"Page content preview: {page.content()[:500]}")
                
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            page.screenshot(path="error_screenshot.png")
        finally:
            browser.close()

if __name__ == "__main__":
    test_admin_dashboard()
