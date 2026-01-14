
from playwright.sync_api import Page, expect, sync_playwright

def verify_api_keys_modal_accessibility(page: Page):
    # 1. Arrange: Go to the dashboard.
    page.goto("http://localhost:5173")

    # Wait for the dashboard to load (the sidebar should be visible)
    page.wait_for_selector("aside.sidebar")

    # 2. Act: Click the "API Keys" sidebar item.
    api_keys_btn = page.get_by_text("API Keys")
    api_keys_btn.click()

    # Wait for the modal to appear
    modal = page.locator(".modal-content")
    expect(modal).to_be_visible()

    # 3. Assert & Inspect: Check for accessibility issues.

    # Check for role="dialog"
    expect(modal).to_have_attribute("role", "dialog")
    print("Checked role='dialog': PASS")

    # Check for aria-modal="true"
    expect(modal).to_have_attribute("aria-modal", "true")
    print("Checked aria-modal='true': PASS")

    # Check for aria-labelledby
    expect(modal).to_have_attribute("aria-labelledby", "api-modal-title")
    print("Checked aria-labelledby: PASS")

    # Check title id
    title = page.locator("#api-modal-title")
    expect(title).to_be_visible()
    print("Checked title has id='api-modal-title': PASS")

    # Check input associations for OpenRouter
    openrouter_input = page.locator("#openrouter-key")
    expect(openrouter_input).to_be_visible()

    # Verify label association
    # We find the label that points to this input
    label = page.locator("label[for='openrouter-key']")
    expect(label).to_be_visible()
    expect(label).to_have_text("OpenRouter API Key (Recommended)")
    print("Checked OpenRouter label association: PASS")

    # Check for aria-describedby on OpenRouter input
    expect(openrouter_input).to_have_attribute("aria-describedby", "openrouter-hint")
    print("Checked aria-describedby: PASS")

    # Check focus
    # We expect the openrouter input to be focused
    expect(openrouter_input).to_be_focused()
    print("Checked initial focus: PASS")

    # Take a screenshot to show the current state (visual check)
    page.screenshot(path="verification/api_keys_modal_verified.png")
    print("Screenshot taken: verification/api_keys_modal_verified.png")

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            verify_api_keys_modal_accessibility(page)
        except Exception as e:
            print(f"Error: {e}")
            page.screenshot(path="verification/error.png")
            exit(1)
        finally:
            browser.close()
