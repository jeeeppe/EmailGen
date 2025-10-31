"""
Mailinator Email Provider Implementation

This module provides access to Mailinator's public inbox system.
No signup required - any email address can be checked without authentication.
"""

import json
import os
import time
import random
import string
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


def generate_mailinator_address():
    """Generate a random Mailinator email address"""
    prefix = "emailgen"
    suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"{prefix}_{suffix}@mailinator.com"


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


def access_mailinator_inbox(page, email_address, artifacts_dir):
    """Access a Mailinator public inbox"""
    print(f"Accessing Mailinator inbox for: {email_address}")

    # Navigate to Mailinator
    page.goto("https://www.mailinator.com", wait_until="networkidle", timeout=30000)
    page.screenshot(path=f"{artifacts_dir}/1_homepage.png")

    try:
        # Look for the inbox search field
        search_selectors = [
            "input[placeholder*='Enter Public Mailinator Inbox']",
            "input[placeholder*='inbox']",
            "#inbox_field",
            "input[name='inbox']",
            "input[type='text']"
        ]

        inbox_input = None
        for selector in search_selectors:
            element = page.locator(selector).first
            if element.count() > 0:
                inbox_input = element
                break

        if inbox_input:
            # Extract just the username part from email
            username = email_address.split('@')[0]

            # Enter the inbox name
            inbox_input.click()
            inbox_input.fill(username)
            page.screenshot(path=f"{artifacts_dir}/2_entered_inbox.png")

            # Look for GO button or press Enter
            go_button = page.locator("button:has-text('GO'), button:has-text('Go'), button[type='submit']").first
            if go_button.count() > 0:
                go_button.click()
            else:
                inbox_input.press("Enter")

            # Wait for navigation
            page.wait_for_load_state("networkidle", timeout=10000)
            page.screenshot(path=f"{artifacts_dir}/3_inbox_loaded.png")

            # Check if we're in the inbox
            if "inbox" in page.url.lower() or username in page.url:
                print(f"Successfully accessed inbox: {email_address}")
                return True
        else:
            print("Could not find inbox search field")

    except Exception as e:
        print(f"Error accessing inbox: {e}")
        page.screenshot(path=f"{artifacts_dir}/error_accessing_inbox.png")

    return False


def check_for_emails(page, artifacts_dir, timeout=60):
    """Check the Mailinator inbox for emails"""
    print("Checking inbox for emails...")
    start_time = time.time()
    emails_found = []

    while time.time() - start_time < timeout:
        try:
            # Look for email rows/items in various possible selectors
            email_selectors = [
                "tr[ng-repeat*='email']",
                ".email-item",
                "tbody tr",
                "tr.cc-mail",
                "[class*='email-row']",
                "div[class*='inbox-dataList'] tr"
            ]

            for selector in email_selectors:
                emails = page.locator(selector)
                if emails.count() > 0:
                    print(f"Found {emails.count()} email(s)")

                    # Extract email details
                    for i in range(min(emails.count(), 5)):  # Check up to 5 emails
                        try:
                            email_item = emails.nth(i)

                            # Try to get sender and subject
                            # Mailinator typically shows: From | Subject | Time
                            cells = email_item.locator("td")
                            if cells.count() >= 2:
                                sender = cells.nth(0).text_content() or "Unknown"
                                subject = cells.nth(1).text_content() or "No subject"
                            else:
                                # Try alternative selectors
                                sender = email_item.locator("[class*='from'], .sender").text_content() or "Unknown"
                                subject = email_item.locator("[class*='subject']").text_content() or "No subject"

                            emails_found.append({
                                "sender": sender.strip(),
                                "subject": subject.strip()
                            })

                            print(f"  - From: {sender.strip()}, Subject: {subject.strip()}")

                        except Exception as e:
                            print(f"Error reading email {i}: {e}")

                    page.screenshot(path=f"{artifacts_dir}/4_inbox_with_emails.png")
                    return True, emails_found

            # Check for "no messages" indicator
            no_messages = page.locator("text=/no messages|empty inbox|no emails/i")
            if no_messages.count() > 0:
                print("Inbox is empty")
                page.screenshot(path=f"{artifacts_dir}/4_empty_inbox.png")

            # Try to refresh the page
            page.reload()
            time.sleep(5)

        except Exception as e:
            print(f"Error checking emails: {e}")

    print("No emails found within timeout")
    page.screenshot(path=f"{artifacts_dir}/4_no_emails_timeout.png")
    return False, emails_found


def click_on_email(page, artifacts_dir):
    """Try to click on the first email to view it"""
    try:
        # Find and click the first email
        email_selectors = [
            "tr[ng-repeat*='email']",
            "tbody tr",
            "tr.cc-mail",
            "[class*='email-row']"
        ]

        for selector in email_selectors:
            first_email = page.locator(selector).first
            if first_email.count() > 0:
                first_email.click()
                page.wait_for_load_state("networkidle", timeout=5000)
                page.screenshot(path=f"{artifacts_dir}/5_email_content.png")

                # Check if email content is visible
                content_visible = page.locator("#msg_body, .email-body, [class*='message-content']").count() > 0
                if content_visible:
                    print("Successfully opened email content")
                    return True

    except Exception as e:
        print(f"Could not open email: {e}")

    return False


def test_api_access(email_address):
    """Test if API access works (requires API key)"""
    api_key = os.getenv("MAILINATOR_API_KEY")
    if api_key:
        try:
            import requests
            username = email_address.split('@')[0]
            # Mailinator API endpoint for public inboxes
            url = f"https://api.mailinator.com/v2/domains/mailinator.com/inboxes/{username}"
            headers = {"X-API-Key": api_key}

            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                print("API access successful")
                return True, response.json()
        except Exception as e:
            print(f"API access failed: {e}")

    return False, None


def main():
    run_id = os.getenv("RUN_ID", "dev")
    start_time = time.time()
    errors = []

    ensure_artifacts()

    # Generate a unique Mailinator email address
    email_address = generate_mailinator_address()

    # Initialize result structure
    result = {
        "provider": "mailinator",
        "type": "less_reliable",  # Public inboxes, anyone can access
        "run_id": run_id,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "account_identifier": email_address,
        "encountered": {
            "captcha": False,
            "sms_required": False,
            "payment_required": False,  # Free public access
        },
        "signup_duration_sec": 0,  # No signup required
        "verification_received": False,
        "verification_latency_sec": None,
        "sending_supported": False,  # Mailinator is receive-only
        "sending_test_success": False,
        "sending_latency_sec": None,
        "errors": [],
        "notes": "Public inbox - no signup required, receive-only service",
    }

    print(f"Using Mailinator address: {email_address}")

    # Save email address to artifacts
    with open(f"{ARTIFACTS_DIR}/email_address.txt", "w") as f:
        f.write(f"Email: {email_address}\n")
        f.write("Note: This is a public inbox accessible by anyone with the address\n")
        f.write("Access at: https://www.mailinator.com/v4/public/inboxes.jsp\n")

    # Test API access if key is provided
    api_success, api_data = test_api_access(email_address)
    if api_success:
        result["notes"] += " - API access available"
        with open(f"{ARTIFACTS_DIR}/api_response.json", "w") as f:
            json.dump(api_data, f, indent=2)

    playwright, browser, context, page = None, None, None, None

    try:
        # Setup browser
        playwright, browser, context, page = setup_browser()

        # Access the Mailinator inbox
        inbox_accessed = access_mailinator_inbox(page, email_address, ARTIFACTS_DIR)

        if inbox_accessed:
            # Check for emails
            verification_timeout = int(os.getenv("VERIFICATION_TIMEOUT", "60"))
            verification_start = time.time()
            emails_received, email_list = check_for_emails(page, ARTIFACTS_DIR, timeout=verification_timeout)

            if emails_received:
                result["verification_received"] = True
                result["verification_latency_sec"] = round(time.time() - verification_start, 2)
                result["notes"] = f"Public inbox accessed. Found {len(email_list)} email(s)"

                # Save email list
                with open(f"{ARTIFACTS_DIR}/received_emails.json", "w") as f:
                    json.dump(email_list, f, indent=2)

                # Try to view an email
                email_opened = click_on_email(page, ARTIFACTS_DIR)
                if email_opened:
                    result["notes"] += " - Email content viewable"
            else:
                result["notes"] = f"Public inbox accessed at {email_address}. No emails received."

        else:
            errors.append("Failed to access Mailinator inbox")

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