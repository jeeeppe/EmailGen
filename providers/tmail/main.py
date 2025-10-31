"""
tmail Disposable Email Provider Implementation

This module provides instant disposable email addresses from tmail.link.
No signup required - addresses are auto-generated and ready to use immediately.
"""

import json
import os
import time
import re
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


def get_tmail_address(page, artifacts_dir):
    """Get or generate a tmail email address"""
    print("Accessing tmail...")

    # Navigate to tmail
    page.goto("https://tmail.link", wait_until="networkidle", timeout=30000)
    page.screenshot(path=f"{artifacts_dir}/1_homepage.png")

    # Wait for the page to load
    time.sleep(2)

    email_address = None
    try:
        # Look for the displayed email address
        email_selectors = [
            "#email_address",
            ".email-address",
            "span[class*='email']",
            "input[type='email']",
            "input[readonly]",
            "div[class*='address']",
            "p[class*='email']",
            "text=/@tmail\.link/"
        ]

        for selector in email_selectors:
            if selector.startswith("text="):
                # Handle text selector differently
                element = page.locator(selector)
            else:
                element = page.locator(selector).first

            if element.count() > 0:
                try:
                    # Try to get the email from different attributes
                    text = element.text_content() or element.input_value() or element.get_attribute("value")
                    if text and "@tmail.link" in text:
                        # Extract email address from text
                        email_match = re.search(r'[a-zA-Z0-9._%+-]+@tmail\.link', text)
                        if email_match:
                            email_address = email_match.group(0)
                            break
                except Exception:
                    # Continue to next selector if this one fails
                    continue

        # If no email found, look for any text containing @tmail.link
        if not email_address:
            page_text = page.content()
            email_match = re.search(r'[a-zA-Z0-9._%+-]+@tmail\.link', page_text)
            if email_match:
                email_address = email_match.group(0)

        if email_address:
            print(f"Found email address: {email_address}")
        else:
            print("Could not find email address on page")

        page.screenshot(path=f"{artifacts_dir}/2_email_displayed.png")

    except Exception as e:
        print(f"Error getting email address: {e}")
        page.screenshot(path=f"{artifacts_dir}/error_getting_email.png")

    return email_address


def change_email_address(page, artifacts_dir):
    """Try to change/generate a new email address"""
    try:
        # Look for change/refresh button
        change_selectors = [
            "button[title*='change']",
            "button[title*='refresh']",
            "button:has-text('Change')",
            "button:has-text('New')",
            "button:has-text('Generate')",
            "a:has-text('Change')",
            "#change-email",
            ".change-button",
            "button[class*='refresh']"
        ]

        for selector in change_selectors:
            element = page.locator(selector).first
            if element.count() > 0:
                element.click()
                time.sleep(2)
                page.screenshot(path=f"{artifacts_dir}/3_email_changed.png")
                print("Changed email address")
                return True

    except Exception as e:
        print(f"Could not change email: {e}")

    return False


def open_inbox(page, artifacts_dir):
    """Try to open the inbox"""
    try:
        # Look for inbox/open button
        inbox_selectors = [
            "button:has-text('Open')",
            "button:has-text('Inbox')",
            "button:has-text('Check')",
            "a:has-text('Open')",
            "a:has-text('Inbox')",
            "#open-inbox",
            ".inbox-button",
            "button[class*='inbox']"
        ]

        for selector in inbox_selectors:
            element = page.locator(selector).first
            if element.count() > 0:
                element.click()
                page.wait_for_load_state("networkidle", timeout=10000)
                page.screenshot(path=f"{artifacts_dir}/4_inbox_opened.png")
                print("Opened inbox")
                return True

    except Exception as e:
        print(f"Could not open inbox: {e}")

    return False


def check_for_emails(page, artifacts_dir, timeout=60):
    """Check the tmail inbox for emails"""
    print("Checking for emails...")
    start_time = time.time()
    emails_found = []

    while time.time() - start_time < timeout:
        try:
            # Look for email entries
            email_selectors = [
                ".email-item",
                "tr[class*='mail']",
                "div[class*='message']",
                "tbody tr",
                ".inbox-item",
                "div[class*='email-row']",
                "ul li[class*='mail']"
            ]

            for selector in email_selectors:
                emails = page.locator(selector)
                if emails.count() > 0:
                    print(f"Found {emails.count()} email(s)")

                    for i in range(min(emails.count(), 5)):
                        try:
                            email_item = emails.nth(i)

                            # Try to extract sender and subject
                            # Common patterns for email lists
                            sender = "Unknown"
                            subject = "No subject"

                            # Try to find sender
                            sender_selectors = [".from", ".sender", "[class*='from']", "td:first-child"]
                            for sel in sender_selectors:
                                sender_elem = email_item.locator(sel).first
                                if sender_elem.count() > 0:
                                    sender_text = sender_elem.text_content()
                                    if sender_text:
                                        sender = sender_text.strip()
                                        break

                            # Try to find subject
                            subject_selectors = [".subject", "[class*='subject']", "td:nth-child(2)"]
                            for sel in subject_selectors:
                                subject_elem = email_item.locator(sel).first
                                if subject_elem.count() > 0:
                                    subject_text = subject_elem.text_content()
                                    if subject_text:
                                        subject = subject_text.strip()
                                        break

                            emails_found.append({
                                "sender": sender,
                                "subject": subject
                            })

                            print(f"  - From: {sender}, Subject: {subject}")

                        except Exception as e:
                            print(f"Error reading email {i}: {e}")

                    page.screenshot(path=f"{artifacts_dir}/5_inbox_with_emails.png")
                    return True, emails_found

            # Check for empty inbox message
            empty_indicators = page.locator("text=/no mail|empty|no message|inbox is empty/i")
            if empty_indicators.count() > 0:
                print("Inbox appears to be empty")

            # Try to refresh
            refresh_button = page.locator("button[title*='refresh'], button:has-text('Refresh')")
            if refresh_button.count() > 0:
                refresh_button.first.click()

            time.sleep(5)

        except Exception as e:
            print(f"Error checking emails: {e}")

    print("No emails found within timeout")
    page.screenshot(path=f"{artifacts_dir}/5_empty_inbox.png")
    return False, emails_found


def click_on_email(page, artifacts_dir):
    """Try to click on an email to view its content"""
    try:
        # Find first email and click it
        email_selectors = [
            ".email-item",
            "tr[class*='mail']",
            "tbody tr",
            ".inbox-item"
        ]

        for selector in email_selectors:
            first_email = page.locator(selector).first
            if first_email.count() > 0:
                first_email.click()
                time.sleep(2)
                page.screenshot(path=f"{artifacts_dir}/6_email_content.png")

                # Check if content is visible
                content_selectors = [".email-content", ".message-body", "#email-body", "[class*='content']"]
                for content_sel in content_selectors:
                    if page.locator(content_sel).count() > 0:
                        print("Email content opened")
                        return True

    except Exception as e:
        print(f"Could not open email content: {e}")

    return False


def test_sending(page, artifacts_dir):
    """Check if sending is supported (most disposable services don't support it)"""
    try:
        # Look for compose/send buttons
        send_selectors = [
            "button:has-text('Compose')",
            "button:has-text('Send')",
            "button:has-text('New')",
            "a:has-text('Compose')",
            "#compose",
            ".compose-button"
        ]

        for selector in send_selectors:
            element = page.locator(selector).first
            if element.count() > 0:
                print("Send/compose button found - sending may be supported")
                page.screenshot(path=f"{artifacts_dir}/7_send_button.png")
                return True

    except Exception as e:
        print(f"Error checking send capability: {e}")

    return False


def main():
    run_id = os.getenv("RUN_ID", "dev")
    start_time = time.time()
    errors = []

    ensure_artifacts()

    # Initialize result structure
    result = {
        "provider": "tmail",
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
        "sending_supported": False,  # Assume false until proven
        "sending_test_success": None,
        "sending_latency_sec": None,
        "errors": [],
        "notes": "Disposable email service - no signup required",
    }

    playwright, browser, context, page = None, None, None, None

    try:
        # Setup browser
        playwright, browser, context, page = setup_browser()

        # Get tmail email address
        email_address = get_tmail_address(page, ARTIFACTS_DIR)

        if email_address:
            result["account_identifier"] = email_address
            print(f"Using tmail address: {email_address}")

            # Save email to artifacts
            with open(f"{ARTIFACTS_DIR}/email_address.txt", "w") as f:
                f.write(f"Email: {email_address}\n")
                f.write("Note: This is a temporary disposable email address\n")
                f.write("Service: tmail.link\n")

            # Try to change the email address
            changed = change_email_address(page, ARTIFACTS_DIR)
            if changed:
                # Get the new address
                new_email = get_tmail_address(page, ARTIFACTS_DIR)
                if new_email and new_email != email_address:
                    email_address = new_email
                    result["account_identifier"] = email_address
                    print(f"Changed to new address: {email_address}")

            # Try to open inbox
            inbox_opened = open_inbox(page, ARTIFACTS_DIR)

            if inbox_opened or "inbox" in page.url.lower():
                # Check for emails
                verification_timeout = int(os.getenv("VERIFICATION_TIMEOUT", "60"))
                verification_start = time.time()
                emails_received, email_list = check_for_emails(page, ARTIFACTS_DIR, timeout=verification_timeout)

                if emails_received:
                    result["verification_received"] = True
                    result["verification_latency_sec"] = round(time.time() - verification_start, 2)
                    result["notes"] = f"tmail inbox accessed. Found {len(email_list)} email(s)"

                    # Save email list
                    with open(f"{ARTIFACTS_DIR}/received_emails.json", "w") as f:
                        json.dump(email_list, f, indent=2)

                    # Try to view email content
                    content_viewed = click_on_email(page, ARTIFACTS_DIR)
                    if content_viewed:
                        result["notes"] += " - Email content viewable"
                else:
                    result["notes"] = f"tmail accessed. Email: {email_address}. No emails in inbox."

                # Check if sending is supported
                can_send = test_sending(page, ARTIFACTS_DIR)
                result["sending_supported"] = can_send

        else:
            errors.append("Failed to obtain email address from tmail")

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
        result["signup_duration_sec"] = 0

        # Write final result
        write_result(result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()