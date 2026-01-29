import time
from playwright.sync_api import Page, expect, sync_playwright

def test_log_panel_incremental_loading(page: Page):
    # Mock API responses

    # 1. Mock sessions list
    page.route("**/sessions", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='[{"id": "test-session", "status": "active"}]'
    ))

    # 2. Mock session status (called by SessionDetail)
    page.route("**/sessions/test-session", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"id": "test-session", "status": "active", "running": true}'
    ))

    # 3. Mock other calls to avoid errors
    page.route("**/sessions/test-session/instances", lambda route: route.fulfill(status=200, body='{}'))
    page.route("**/sessions/test-session/todos", lambda route: route.fulfill(status=200, body='[]'))
    page.route("**/sessions/test-session/triage", lambda route: route.fulfill(status=200, body='{}'))
    page.route("**/sessions/test-session/findings/ctf", lambda route: route.fulfill(status=200, body='{"submissions":{}}'))
    page.route("**/sessions/test-session/findings/vulnerabilities", lambda route: route.fulfill(status=200, body='{"vulnerabilities":[]}'))
    page.route("**/sessions/test-session/costs", lambda route: route.fulfill(status=200, body='{}'))
    page.route("**/sessions/test-session/history?tail=*", lambda route: route.fulfill(status=200, body='{"history": ""}'))
    page.route("**/sessions/test-session/notes", lambda route: route.fulfill(status=200, body='{"notes": []}'))
    # Mock health check
    page.route("**/settings/health", lambda route: route.fulfill(status=200, body='{"healthy": true}'))

    # 4. Mock logs
    # Initial load (offset=null)
    page.route("**/sessions/test-session/logs?tail=500", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"logs": "Line 1: Initial load\\nLine 2: Ready\\n", "offset": 25}'
    ))

    # Incremental load (offset=25)
    page.route("**/sessions/test-session/logs?offset=25", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"logs": "Line 3: Incremental load\\n", "offset": 50}'
    ))

    # Navigate to dashboard
    page.goto("http://localhost:5173")

    # Wait for session to appear in sidebar and click it
    # Sidebar items are buttons with text
    page.get_by_role("button", name="test-session", exact=True).click()

    # Wait for logs to appear
    # LogPanel has header "Log Viewer"
    expect(page.get_by_text("Log Viewer")).to_be_visible()

    # Check for initial logs
    expect(page.get_by_text("Line 1: Initial load")).to_be_visible()

    # Wait for polling (LogPanel polls every 5s)
    # We can speed up time or just wait.
    # Since we can't easily speed up time in browser without modifying code, we wait.
    print("Waiting for incremental update (approx 6s)...")
    time.sleep(6)

    # Check for incremental logs
    expect(page.get_by_text("Line 3: Incremental load")).to_be_visible()

    # Take screenshot
    page.screenshot(path="/home/jules/verification/log_panel_verified.png")
    print("Verification screenshot saved.")

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            test_log_panel_incremental_loading(page)
        finally:
            browser.close()
