#!/usr/bin/env python3
"""
Debug script to analyze audit log feature in admin dashboard.
Logs into admin, navigates to dashboard, captures console logs and network requests.
"""
from playwright.sync_api import sync_playwright
import json

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Capture console logs
        console_logs = []
        page.on('console', lambda msg: console_logs.append(f"[{msg.type}] {msg.text}"))
        
        # Capture network requests for audit-logs endpoint
        audit_requests = []
        def on_response(response):
            if 'audit-logs' in response.url:
                try:
                    body = response.text()
                    audit_requests.append({
                        'url': response.url,
                        'status': response.status,
                        'body': body[:500] if len(body) > 500 else body
                    })
                except:
                    audit_requests.append({
                        'url': response.url,
                        'status': response.status,
                        'body': 'Could not read body'
                    })
        page.on('response', on_response)
        
        # Navigate to login
        print("1. Navigating to login page...")
        page.goto('http://localhost:5000/auth/login')
        page.wait_for_load_state('networkidle')
        
        # Login as admin
        print("2. Logging in as admin...")
        page.fill('input[name="email"]', 'admin@test.com')
        page.fill('input[name="password"]', 'admin123')
        page.click('button[type="submit"]')
        page.wait_for_load_state('networkidle')
        
        # Check current URL
        print(f"3. Current URL after login: {page.url}")
        
        # Navigate to admin dashboard
        print("4. Navigating to admin dashboard...")
        page.goto('http://localhost:5000/admin')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(3000)  # Wait for JS to execute
        
        # Take screenshot
        print("5. Taking screenshot...")
        page.screenshot(path='d:/ticket/debug_admin_dashboard.png', full_page=True)
        
        # Get page content for audit-timeline
        print("6. Checking audit timeline element...")
        timeline = page.query_selector('.audit-timeline')
        if timeline:
            timeline_html = timeline.inner_html()
            print(f"   Timeline HTML length: {len(timeline_html)}")
            print(f"   Timeline HTML preview: {timeline_html[:300]}...")
        else:
            print("   ERROR: .audit-timeline element not found!")
            
        # Also check #page-dashboard specific
        dashboard_timeline = page.query_selector('#page-dashboard .audit-timeline')
        if dashboard_timeline:
            print("   Found: #page-dashboard .audit-timeline")
        else:
            print("   ERROR: #page-dashboard .audit-timeline not found!")
        
        # Print console logs
        print("\n=== CONSOLE LOGS ===")
        for log in console_logs:
            print(log)
        
        # Print audit requests
        print("\n=== AUDIT-LOGS API REQUESTS ===")
        for req in audit_requests:
            print(f"URL: {req['url']}")
            print(f"Status: {req['status']}")
            print(f"Body: {req['body']}")
            print("---")
        
        # Check if there are any audit-item elements
        audit_items = page.query_selector_all('.audit-item')
        print(f"\n=== AUDIT ITEMS FOUND: {len(audit_items)} ===")
        
        browser.close()
        print("\nAnalysis complete!")

if __name__ == '__main__':
    main()
