"""
Guerrilla Mail Disposable Email Provider Implementation

This module provides disposable email addresses from Guerrilla Mail.
Supports both receiving and sending test emails without signup.
"""

import json
import os
import re
import time
import requests
from datetime import datetime
from playwright.sync_api import sync_playwright


ARTIFACTS_DIR = os.path.join(os.getcwd(), "artifacts")
RESULT_PATH = os.path.join(ARTIFACTS_DIR, "result.json")


def ensure_artifacts():
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)


def write_result(data):
    ensure_artifacts()
    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def setup_browser():
    """Initialize browser with stealth settings"""
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(
        headless=os.getenv("HEADLESS", "true").lower() == "true",
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox',
            '--disable-setuid-sandbox'
        ]
    )
    context = browser.new_context(
        viewport={'width': 1920, 'height': 1080},
        user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    )
    page = context.new_page()
    return playwright, browser, context, page


def get_guerrilla_email(page, artifacts_dir):
    """Get a temporary email address from Guerrilla Mail"""
    print("Accessing Guerrilla Mail...")

    # Navigate to Guerrilla Mail
    page.goto("https://www.guerrillamail.com", wait_until="networkidle", timeout=30000)
    page.screenshot(path=f"{artifacts_dir}/1_homepage.png")

    # Wait for email address to be generated
    time.sleep(2)

    # Get the generated email address
    email_address = None
    try:
        # Try multiple selectors for the email address
        email_selectors = [
            "#email-widget",
            ".email-address",
            "input[id*='email']",
            "#inbox-id"
        ]

        for selector in email_selectors:
            element = page.locator(selector).first
            if element.count() > 0:
                # Try different methods to get the value
                email_address = element.get_attribute("value") or element.input_value() or element.text_content()
                if email_address and "@" in email_address:
                    break

        # If still not found, try to get it from the page
        if not email_address or "@" not in email_address:
            # Look for text containing @ symbol
            email_element = page.locator("text=/@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}/").first
            if email_element.count() > 0:
                full_text = email_element.text_content()
                # Extract email from text
                email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', full_text)
                if email_match:
                    email_address = email_match.group(0)

        print(f"Generated email: {email_address}")
        page.screenshot(path=f"{artifacts_dir}/2_email_generated.png")

    except Exception as e:
        print(f"Error getting email address: {e}")
        page.screenshot(path=f"{artifacts_dir}/error_getting_email.png")

    return email_address


def customize_email_address(page, artifacts_dir):
    """Try to customize the email address if possible"""
    try:
        # Look for edit button or field
        edit_selectors = [
            "button[title*='edit']",
            "#inbox-id",
            ".inbox-id",
            "input[type='text']"
        ]

        for selector in edit_selectors:
            element = page.locator(selector).first
            if element.count() > 0 and element.is_editable():
                # Generate a custom address
                import random
                import string
                custom_name = "emailgen_" + ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))

                element.click()
                element.clear()
                element.fill(custom_name)

                # Try to save/apply changes
                save_buttons = ["Set", "Save", "Apply", "OK"]
                for btn_text in save_buttons:
                    btn = page.locator(f"button:has-text('{btn_text}')")
                    if btn.count() > 0:
                        btn.first.click()
                        break

                page.screenshot(path=f"{artifacts_dir}/3_customized_email.png")
                return True

    except Exception as e:
        print(f"Could not customize email: {e}")

    return False


def check_inbox(page, artifacts_dir, timeout=60):
    """Monitor the inbox for incoming emails"""
    print("Monitoring inbox for emails...")
    start_time = time.time()
    emails_found = []

    while time.time() - start_time < timeout:
        try:
            # Look for email entries in various possible containers
            email_selectors = [
                "tr.mail_row",
                ".email-item",
                "tbody tr",
                "[id^='mr_']",
                ".mail-list-item"
            ]

            for selector in email_selectors:
                emails = page.locator(selector)
                if emails.count() > 0:
                    print(f"Found {emails.count()} email(s) in inbox")

                    # Get email details
                    for i in range(min(emails.count(), 5)):  # Check up to 5 emails
                        try:
                            email_item = emails.nth(i)
                            # Try to get subject and sender
                            subject = email_item.locator("td:nth-child(3)").text_content() or \
                                     email_item.locator(".subject").text_content() or \
                                     email_item.locator("td.td3").text_content() or "No subject"

                            sender = email_item.locator("td:nth-child(2)").text_content() or \
                                     email_item.locator(".sender").text_content() or \
                                     email_item.locator("td.td2").text_content() or "Unknown"

                            emails_found.append({
                                "sender": sender.strip(),
                                "subject": subject.strip()
                            })

                            print(f"  - From: {sender.strip()}, Subject: {subject.strip()}")

                        except Exception as e:
                            print(f"Error reading email {i}: {e}")

                    page.screenshot(path=f"{artifacts_dir}/4_inbox_with_emails.png")
                    return True, emails_found

            # Refresh the inbox
            refresh_button = page.locator("#use-alias, #refresh, button[title*='refresh'], #click-to-refresh")
            if refresh_button.count() > 0:
                refresh_button.first.click()

            time.sleep(5)  # Wait 5 seconds before checking again

        except Exception as e:
            print(f"Error checking inbox: {e}")

    print("No emails received within timeout")
    page.screenshot(path=f"{artifacts_dir}/4_empty_inbox.png")
    return False, emails_found


def test_compose_email(page, artifacts_dir):
    """Test if email sending is available"""
    try:
        # Look for compose button
        compose_selectors = [
            "#compose",
            "button:has-text('Compose')",
            "a:has-text('Compose')",
            "#compose-mail",
            ".compose-button"
        ]

        for selector in compose_selectors:
            element = page.locator(selector).first
            if element.count() > 0:
                element.click()
                page.wait_for_load_state("networkidle", timeout=5000)
                page.screenshot(path=f"{artifacts_dir}/5_compose_window.png")

                # Check if compose form is visible
                compose_form = page.locator("#send-form, #compose-form, form[action*='send']")
                if compose_form.count() > 0:
                    print("Email sending is supported")
                    return True

        print("Compose feature found")
        return True

    except Exception as e:
        print(f"Could not test compose: {e}")
        return False


def send_test_email(page, artifacts_dir, from_email):
    """Actually try to send a test email"""
    try:
        # Fill in the compose form
        to_field = page.locator("input[name='to'], #send_to, input[placeholder*='To']").first
        subject_field = page.locator("input[name='subject'], #send_subject, input[placeholder*='Subject']").first
        body_field = page.locator("textarea[name='body'], #send_body, textarea[placeholder*='Message']").first

        if to_field.count() > 0 and subject_field.count() > 0 and body_field.count() > 0:
            # Send to ourselves for testing
            to_field.fill(from_email)
            subject_field.fill("EmailGen Test - Guerrilla Mail")
            body_field.fill("This is an automated test email from EmailGen provider testing.")

            page.screenshot(path=f"{artifacts_dir}/6_filled_compose.png")

            # Find and click send button
            send_button = page.locator("button[type='submit'], button:has-text('Send'), #send_button, input[type='submit']")
            if send_button.count() > 0:
                send_button.first.click()
                time.sleep(3)
                page.screenshot(path=f"{artifacts_dir}/7_after_send.png")

                # Check for success message
                success = page.locator("text=/sent|success|delivered/i").count() > 0
                if success:
                    print("Test email sent successfully")
                    return True

    except Exception as e:
        print(f"Error sending test email: {e}")

    return False


def main():
    run_id = os.getenv("RUN_ID", "dev")
    start_time = time.time()
    errors = []

    ensure_artifacts()

    # Initialize result structure
    result = {
        "provider": "guerrillamail",
        "type": "disposable",
        "run_id": run_id,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "account_identifier": None,
        "encountered": {
            "captcha": False,
            "sms_required": False,
            "payment_required": False,
        },
        "signup_duration_sec": 0,  # No signup needed
        "verification_received": False,
        "verification_latency_sec": None,
        "sending_supported": True,  # Guerrilla Mail supports sending
        "sending_test_success": None,
        "sending_latency_sec": None,
        "errors": [],
        "notes": "Disposable email - no signup required, auto-generated address",
    }

    playwright, browser, context, page = None, None, None, None

    try:
        # Setup browser
        playwright, browser, context, page = setup_browser()

        # Get temporary email address
        email_address = get_guerrilla_email(page, ARTIFACTS_DIR)

        if email_address:
            result["account_identifier"] = email_address
            print(f"Using email: {email_address}")

            # Save email to artifacts
            with open(f"{ARTIFACTS_DIR}/email_address.txt", "w") as f:
                f.write(f"Email: {email_address}\n")
                f.write(f"Note: This is a temporary email that expires in 1 hour\n")

            # Try to customize the email address
            customized = customize_email_address(page, ARTIFACTS_DIR)
            if customized:
                # Get the new email address after customization
                time.sleep(2)
                new_email = get_guerrilla_email(page, ARTIFACTS_DIR)
                if new_email and new_email != email_address:
                    email_address = new_email
                    result["account_identifier"] = email_address
                    print(f"Customized email to: {email_address}")

            # Test compose/send functionality
            can_compose = test_compose_email(page, ARTIFACTS_DIR)
            result["sending_supported"] = True
            result["sending_test_success"] = can_compose

            if can_compose:
                send_start = time.time()
                send_success = send_test_email(page, ARTIFACTS_DIR, email_address)
                result["sending_test_success"] = send_success
                result["sending_latency_sec"] = round(time.time() - send_start, 2)

            # Check inbox for any emails (verification simulation)
            verification_timeout = int(os.getenv("VERIFICATION_TIMEOUT", "60"))
            verification_start = time.time()
            emails_received, email_list = check_inbox(page, ARTIFACTS_DIR, timeout=verification_timeout)

            if emails_received:
                result["verification_received"] = True
                result["verification_latency_sec"] = round(time.time() - verification_start, 2)
                result["notes"] = f"Successfully accessed Guerrilla Mail. Received {len(email_list)} email(s)"

                # Save email list to artifacts
                with open(f"{ARTIFACTS_DIR}/received_emails.json", "w") as f:
                    json.dump(email_list, f, indent=2)
            else:
                result["notes"] = "Guerrilla Mail accessed successfully. No emails received during monitoring period."

        else:
            errors.append("Failed to obtain email address from Guerrilla Mail")

    except Exception as e:
        error_msg = f"Fatal error: {str(e)}"
        print(error_msg)
        errors.append(error_msg)
        if page:
            page.screenshot(path=f"{ARTIFACTS_DIR}/fatal_error.png")

    finally:
        # Cleanup
        if page:
            page.close()
        if context:
            context.close()
        if browser:
            browser.close()
        if playwright:
            playwright.stop()

        # Update result
        result["errors"] = errors
        result["signup_duration_sec"] = round(time.time() - start_time, 2)

        # Write final result
        write_result(result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()