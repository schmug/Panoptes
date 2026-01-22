from playwright.sync_api import sync_playwright, expect

def verify_accessibility(page):
    # 1. Go to the dashboard
    page.goto("http://localhost:5173")

    # 2. Click "New Session"
    # Assuming there's a button with text "New Session" or similar
    new_session_btn = page.get_by_role("button", name="New Session")
    new_session_btn.click()

    # 3. Wait for the New Session form
    expect(page.get_by_text("Configuration")).to_be_visible()

    # 4. Try to find inputs by label
    # This will fail if the label is not correctly associated with the input
    try:
        page.get_by_label("Resume Session ID (Optional)").fill("test_session")
        print("Found 'Resume Session ID (Optional)' input by label.")
    except Exception as e:
        print("FAILED to find 'Resume Session ID (Optional)' input by label.")

    try:
        page.get_by_label("Supervisor Provider (Optional)").select_option("openai")
        print("Found 'Supervisor Provider (Optional)' select by label.")
    except Exception as e:
        print("FAILED to find 'Supervisor Provider (Optional)' select by label.")

    try:
        page.get_by_label("Subagent Provider (Optional)").select_option("openai")
        print("Found 'Subagent Provider (Optional)' select by label.")
    except Exception as e:
        print("FAILED to find 'Subagent Provider (Optional)' select by label.")

    try:
        page.get_by_label("Subagent Model (Optional)").fill("gpt-4")
        print("Found 'Subagent Model (Optional)' input by label.")
    except Exception as e:
        print("FAILED to find 'Subagent Model (Optional)' input by label.")

    # Take a screenshot
    page.screenshot(path="/home/jules/verification/accessibility_check_before.png")

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            verify_accessibility(page)
        except Exception as e:
            print(f"Test failed: {e}")
        finally:
            browser.close()
