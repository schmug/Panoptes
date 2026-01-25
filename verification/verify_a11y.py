from playwright.sync_api import sync_playwright, expect

def verify_a11y():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # 1. Navigate to dashboard
        page.goto("http://localhost:5173")

        # 2. Click "New Session"
        new_session_btn = page.get_by_role("button", name="New Session")
        new_session_btn.click()

        # 3. Wait for form to appear
        expect(page.get_by_role("heading", name="Configuration")).to_be_visible()

        # 4. Verify Resume Session ID accessibility
        resume_label = page.get_by_text("Resume Session ID (Optional)")
        resume_input = page.locator("#resume-id")

        # Verify label has htmlFor
        assert resume_label.get_attribute("for") == "resume-id"
        # Verify input has correct id
        expect(resume_input).to_be_visible()

        # 5. Verify Supervisor Provider accessibility
        sup_label = page.get_by_text("Supervisor Provider (Optional)")
        sup_select = page.locator("#supervisor-provider")

        assert sup_label.get_attribute("for") == "supervisor-provider"
        expect(sup_select).to_be_visible()

        # 6. Verify Subagent Provider accessibility
        sub_prov_label = page.get_by_text("Subagent Provider (Optional)")
        sub_prov_select = page.locator("#subagent-provider")

        assert sub_prov_label.get_attribute("for") == "subagent-provider"
        expect(sub_prov_select).to_be_visible()

        # 7. Verify Subagent Model accessibility
        sub_model_label = page.get_by_text("Subagent Model (Optional)")
        sub_model_input = page.locator("#subagent-model")

        assert sub_model_label.get_attribute("for") == "subagent-model"
        expect(sub_model_input).to_be_visible()

        # Take screenshot
        page.screenshot(path="verification/verification.png")
        print("Verification successful! Screenshot saved to verification/verification.png")

        browser.close()

if __name__ == "__main__":
    verify_a11y()
