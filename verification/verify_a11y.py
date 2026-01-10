from playwright.sync_api import sync_playwright, expect

def verify_accessibility(page):
    # Go to the dashboard
    page.goto("http://localhost:5173/")

    # Click on "New Session" to open the form
    page.get_by_role("button", name="New Session").click()

    # Wait for the New Session panel to be visible
    expect(page.get_by_text("Resume Session ID (Optional)")).to_be_visible()

    print("\n--- Starting Verification ---")

    # Function to verify label-input association
    def verify_label_click_focuses_input(label_text, input_locator):
        print(f"Verifying label: '{label_text}'")
        try:
            # Find label by text and click it
            page.get_by_text(label_text).click()

            # Check if the expected input is focused
            expect(input_locator).to_be_focused()
            print(f"SUCCESS: Clicking '{label_text}' focused the input.")
            return True
        except Exception as e:
            print(f"FAILURE: Clicking '{label_text}' did NOT focus the input. Error: {e}")
            return False

    # List of labels to check
    checks = [
        ("Resume Session ID (Optional)", page.locator("#resume-session-input")),
        ("Supervisor Provider (Optional)", page.locator("#supervisor-provider-select")),
        ("Subagent Provider (Optional)", page.locator("#subagent-provider-select")),
        ("Subagent Model (Optional)", page.locator("#subagent-model-input")),
    ]

    success = True
    for label_text, input_locator in checks:
        if not verify_label_click_focuses_input(label_text, input_locator):
            success = False

    if success:
        print("\nAll accessibility checks passed!")
    else:
        print("\nSome accessibility checks failed.")
        raise Exception("Verification failed")

    # Take a screenshot
    page.screenshot(path="verification/after_fix.png")
    print("Screenshot saved to verification/after_fix.png")

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            verify_accessibility(page)
        except Exception as e:
            print(f"Test failed: {e}")
            page.screenshot(path="verification/error.png")
            exit(1)
        finally:
            browser.close()
