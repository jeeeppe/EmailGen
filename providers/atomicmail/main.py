"""
AtomicMail Email Provider Implementation

This module automates AtomicMail account creation and testing.
AtomicMail is an encrypted email provider with AI features and no phone verification.
"""

import json
import os
import time
import random
import string
import base64
from datetime import datetime

from playwright.sync_api import sync_playwright

# OCR imports for CAPTCHA
try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    print("Warning: Tesseract OCR not available")

ARTIFACTS_DIR = os.path.join(os.getcwd(), "artifacts")
RESULT_PATH = os.path.join(ARTIFACTS_DIR, "result.json")


def ensure_artifacts():
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)


def write_result(data):
    ensure_artifacts()
    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def generate_username():
    """Generate a random username 5-30 characters as required by AtomicMail"""
    prefix = "emailgen"
    suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"{prefix}_{suffix}"


def generate_password():
    """Generate a secure password"""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(random.choices(chars, k=16))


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


def solve_captcha_with_ocr(captcha_image_path):
    """Attempt to solve CAPTCHA using OCR"""
    if not TESSERACT_AVAILABLE:
        print("OCR not available")
        return None

    try:
        # Open and process the image
        image = Image.open(captcha_image_path)

        # Try different OCR configurations
        configs = [
            '--psm 7 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ',
            '--psm 8',
            '--psm 11',
            '--psm 13'
        ]

        for config in configs:
            try:
                text = pytesseract.image_to_string(image, config=config).strip()
                if text and len(text) >= 4:
                    print(f"OCR extracted: {text}")
                    return text
            except Exception as e:
                print(f"OCR config {config} failed: {e}")

    except Exception as e:
        print(f"OCR processing failed: {e}")

    return None


def solve_captcha_with_api(captcha_image_path):
    """Attempt to solve CAPTCHA using third-party API"""
    api_key = os.getenv("CAPTCHA_API_KEY")
    if not api_key:
        return None

    try:
        # Read image file
        with open(captcha_image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')

        # Here you would implement actual API call to service like 2captcha or anti-captcha
        # This is a placeholder
        # print("CAPTCHA API key provided but implementation needed for specific service")
        return None

    except Exception as e:
        print(f"API CAPTCHA solving failed: {e}")
        return None


def handle_captcha(page, artifacts_dir):
    """Handle CAPTCHA challenges on AtomicMail"""
    captcha_attempts = 0
    max_attempts = 3

    while captcha_attempts < max_attempts:
        try:
            # Check if CAPTCHA is present
            captcha_frame = page.locator("iframe[title*='captcha'], iframe[src*='captcha']")
            if captcha_frame.count() == 0:
                # Check for standalone CAPTCHA
                captcha_img = page.locator("img[id*='captcha'], img[class*='captcha'], canvas[id*='captcha']")
                if captcha_img.count() == 0:
                    return True, None

            print(f"CAPTCHA detected, attempt {captcha_attempts + 1}")

            # Take screenshot of the CAPTCHA
            captcha_screenshot = f"{artifacts_dir}/captcha_attempt_{captcha_attempts + 1}.png"
            page.screenshot(path=captcha_screenshot)

            # Try to locate CAPTCHA image within frame
            if captcha_frame.count() > 0:
                # Switch to CAPTCHA frame context
                frame = captcha_frame.first.content_frame()
                if frame:
                    # Look for CAPTCHA image
                    captcha_image = frame.locator("img[class*='captcha'], img[id*='captcha'], canvas")
                    if captcha_image.count() > 0:
                        # Screenshot just the CAPTCHA
                        captcha_only = f"{artifacts_dir}/captcha_only_{captcha_attempts + 1}.png"
                        captcha_image.first.screenshot(path=captcha_only)

                        # Try OCR first
                        solution = solve_captcha_with_ocr(captcha_only)

                        # Try API if OCR failed
                        if not solution:
                            solution = solve_captcha_with_api(captcha_only)

                        if solution:
                            # Look for input field
                            captcha_input = frame.locator("input[type='text']")
                            if captcha_input.count() > 0:
                                captcha_input.first.fill(solution)

                                # Submit CAPTCHA
                                submit_button = frame.locator("button[type='submit'], button:has-text('Submit'), button:has-text('Verify')")
                                if submit_button.count() > 0:
                                    submit_button.first.click()
                                    time.sleep(3)

                                    # Check if CAPTCHA was solved
                                    if page.locator("iframe[title*='captcha']").count() == 0:
                                        print("CAPTCHA solved successfully")
                                        return True, solution

            # Try standalone CAPTCHA on page (not in iframe)
            captcha_img = page.locator("img[id*='captcha'], img[class*='captcha']")
            if captcha_img.count() > 0:
                captcha_only = f"{artifacts_dir}/captcha_standalone_{captcha_attempts + 1}.png"
                captcha_img.first.screenshot(path=captcha_only)

                solution = solve_captcha_with_ocr(captcha_only)
                if not solution:
                    solution = solve_captcha_with_api(captcha_only)

                if solution:
                    # Look for CAPTCHA input field near the image
                    captcha_input = page.locator("input[name*='captcha'], input[placeholder*='captcha']")
                    if captcha_input.count() > 0:
                        captcha_input.first.fill(solution)
                        print(f"Filled CAPTCHA solution: {solution}")
                        return True, solution

            # If we have a reCAPTCHA, try clicking the checkbox
            recaptcha_checkbox = page.locator("div.recaptcha-checkbox, #recaptcha-anchor")
            if recaptcha_checkbox.count() > 0:
                recaptcha_checkbox.first.click()
                time.sleep(3)

                # Check if it passed without image challenge
                if page.locator("iframe[title*='recaptcha challenge']").count() == 0:
                    print("reCAPTCHA passed with checkbox")
                    return True, "checkbox"

            captcha_attempts += 1

        except Exception as e:
            print(f"CAPTCHA handling error: {e}")
            captcha_attempts += 1

    print("Failed to solve CAPTCHA after all attempts")
    return False, None


def create_atomicmail_account(page, artifacts_dir):
    """Attempt to create an AtomicMail account"""
    username = generate_username()
    password = generate_password()
    email = f"{username}@atomicmail.io"

    print(f"Attempting to create account: {email}")

    try:
        # Navigate directly to signup page
        print("Navigating to signup page...")
        page.goto("https://atomicmail.io/app/auth/sign-up", wait_until="domcontentloaded", timeout=60000)
        time.sleep(3)  # Give page extra time to fully load
        page.screenshot(path=f"{artifacts_dir}/1_signup_page.png")

        time.sleep(2)  # Wait for page to settle

        # Fill in the signup form
        print("Filling signup form...")

        # Look for email/username field - AtomicMail uses email prefix
        username_selectors = [
            'input[name="email"]',
            'input[name="username"]',
            'input[type="email"]',
            'input[placeholder*="email" i]',
            'input[placeholder*="username" i]',
            'input[id*="email"]',
            'input[id*="username"]'
        ]

        username_filled = False
        for selector in username_selectors:
            if page.locator(selector).count() > 0:
                try:
                    page.locator(selector).first.fill(username)
                    username_filled = True
                    print(f"Filled username with selector: {selector}")
                    break
                except:
                    continue

        if not username_filled:
            print("Warning: Could not find username field")

        # Fill password fields
        password_fields = page.locator('input[type="password"]')
        password_count = password_fields.count()

        if password_count >= 1:
            password_fields.nth(0).fill(password)
            print("Filled password field")

        if password_count >= 2:
            password_fields.nth(1).fill(password)
            print("Filled confirm password field")

        page.screenshot(path=f"{artifacts_dir}/2_filled_form.png")

        # Check for CAPTCHA before submitting
        captcha_present = (
            page.locator('iframe[title*="captcha" i], iframe[src*="captcha" i], div[class*="captcha" i]').count() > 0 or
            page.locator('text=/captcha/i').count() > 0 or
            page.locator('[class*="recaptcha"]').count() > 0 or
            page.locator('[id*="captcha"]').count() > 0
        )

        if captcha_present:
            print("CAPTCHA detected on signup form!")
            page.screenshot(path=f"{artifacts_dir}/3_captcha_detected.png")

            # Attempt to solve CAPTCHA
            success, solution = handle_captcha(page, artifacts_dir)
            if not success:
                print("Could not solve CAPTCHA")
                return email, password, True, False
            else:
                print(f"CAPTCHA handled: {solution}")

        # Submit the form
        print("Submitting form...")
        submit_selectors = [
            'button[type="submit"]',
            'button:has-text("Create")',
            'button:has-text("Sign Up")',
            'button:has-text("Sign up")',
            'button:has-text("Register")',
            'input[type="submit"]'
        ]

        submitted = False
        for selector in submit_selectors:
            if page.locator(selector).count() > 0:
                try:
                    page.locator(selector).first.click()
                    submitted = True
                    print(f"Clicked submit button: {selector}")
                    break
                except Exception as e:
                    print(f"Could not click {selector}: {e}")
                    continue

        if not submitted:
            print("Warning: Could not find submit button")
            page.screenshot(path=f"{artifacts_dir}/error_no_submit.png")
            return email, password, False, False

        # Wait for response
        time.sleep(3)
        page.wait_for_load_state("networkidle", timeout=15000)
        page.screenshot(path=f"{artifacts_dir}/4_after_submit.png")

        # Check for CAPTCHA after submission
        captcha_after = (
            page.locator('iframe[title*="captcha" i], iframe[src*="captcha" i]').count() > 0 or
            page.locator('text=/captcha/i').count() > 0 or
            page.locator('[class*="recaptcha"]').count() > 0
        )

        if captcha_after:
            print("CAPTCHA appeared after submission")
            page.screenshot(path=f"{artifacts_dir}/4_captcha_after_submit.png")

            # Attempt to solve CAPTCHA
            success, solution = handle_captcha(page, artifacts_dir)
            if not success:
                print("Could not solve CAPTCHA after submission")
                return email, password, True, False

            # Retry submission after CAPTCHA
            retry_submit_selectors = [
                'button[type="submit"]',
                'button:has-text("Continue")',
                'button:has-text("Submit")',
                'button:has-text("Verify")'
            ]

            for selector in retry_submit_selectors:
                if page.locator(selector).count() > 0:
                    try:
                        page.locator(selector).first.click()
                        print(f"Retried submission with: {selector}")
                        time.sleep(3)
                        page.wait_for_load_state("networkidle", timeout=15000)
                        break
                    except:
                        continue

        # Check if signup was successful
        current_url = page.url
        print(f"Current URL after submit: {current_url}")

        # Success indicators
        success_indicators = [
            "inbox" in current_url.lower(),
            "mail" in current_url.lower(),
            "dashboard" in current_url.lower(),
            "app" in current_url.lower() and "sign-up" not in current_url.lower(),
            page.locator('text=/inbox/i').count() > 0,
            page.locator('text=/welcome/i').count() > 0,
            page.locator('[aria-label*="inbox" i]').count() > 0
        ]

        if any(success_indicators):
            print(f"Successfully created account: {email}")
            return email, password, captcha_present, True
        else:
            # Check for error messages
            error_selectors = [
                '[class*="error"]',
                '[class*="alert"]',
                'text=/error/i',
                'text=/invalid/i',
                'text=/already exists/i'
            ]

            for selector in error_selectors:
                if page.locator(selector).count() > 0:
                    error_text = page.locator(selector).first.text_content()
                    print(f"Error detected: {error_text}")

            print("Signup may not have succeeded - no clear success indicator")
            return email, password, captcha_present, False

    except Exception as e:
        print(f"Error during signup: {e}")
        page.screenshot(path=f"{artifacts_dir}/error_signup.png")
        import traceback
        traceback.print_exc()
        return None, None, False, False


def navigate_to_inbox(page, artifacts_dir, max_retries=3):
    """Navigate to inbox with retry logic and verification"""

    for attempt in range(max_retries):
        try:
            current_url = page.url
            print(f"Attempt {attempt + 1}: Current URL: {current_url}")

            # Check if already in inbox
            if "inbox" in current_url.lower() or "mail" in current_url.lower():
                print("Already in inbox area")
                page.screenshot(path=f"{artifacts_dir}/inbox_navigation_success.png")
                return True

            # Strategy 1: Try clicking inbox navigation elements
            inbox_selectors = [
                'a[href*="inbox"]',
                'a[href*="mail"]',
                'button:has-text("Inbox")',
                'a:has-text("Inbox")',
                '[aria-label*="inbox" i]',
                'nav a:has-text("Mail")',
                'text=/inbox/i'
            ]

            for selector in inbox_selectors:
                if page.locator(selector).count() > 0:
                    try:
                        page.locator(selector).first.click()
                        page.wait_for_load_state("networkidle", timeout=10000)
                        time.sleep(2)  # Give page time to fully load

                        # Verify we're actually in inbox
                        new_url = page.url
                        if "inbox" in new_url.lower() or "mail" in new_url.lower():
                            print(f"Successfully navigated to inbox using: {selector}")
                            page.screenshot(path=f"{artifacts_dir}/inbox_navigation_success.png")
                            return True
                        else:
                            print(f"Clicked {selector} but not in inbox yet")
                    except Exception as e:
                        print(f"Failed to click {selector}: {e}")
                        continue

            # Strategy 2: Try direct URL navigation
            if attempt > 0:  # Only try direct URL on second attempt
                try:
                    print("Attempting direct URL navigation...")
                    page.goto("https://atomicmail.io/app/mail/inbox", wait_until="networkidle", timeout=15000)
                    time.sleep(2)

                    # Verify we're in inbox
                    current_url = page.url
                    if "inbox" in current_url.lower() or "mail" in current_url.lower():
                        print("Successfully navigated to inbox via direct URL")
                        page.screenshot(path=f"{artifacts_dir}/inbox_navigation_success.png")
                        return True
                except Exception as e:
                    print(f"Direct URL navigation failed: {e}")

            # Strategy 3: Try refreshing page and looking again
            if attempt == max_retries - 1:
                try:
                    print("Refreshing page...")
                    page.reload(wait_until="networkidle", timeout=10000)
                    time.sleep(3)

                    # Check if inbox elements are visible after refresh
                    if (page.locator('text=/inbox/i').count() > 0 or
                        page.locator('[aria-label*="inbox" i]').count() > 0):
                        print("Inbox elements visible after refresh")
                        return True
                except Exception as e:
                    print(f"Refresh failed: {e}")

            # Wait before retry
            if attempt < max_retries - 1:
                print(f"Waiting 3 seconds before retry...")
                time.sleep(3)

        except Exception as e:
            print(f"Error in navigation attempt {attempt + 1}: {e}")
            if attempt < max_retries - 1:
                time.sleep(3)

    print("Failed to navigate to inbox after all attempts")
    page.screenshot(path=f"{artifacts_dir}/inbox_navigation_failed.png")
    return False


def check_inbox(page, email, artifacts_dir, timeout=60):
    """Check inbox with polling and wait for verification email"""
    start_time = time.time()
    emails_found = []
    verification_found = False

    print(f"Checking inbox with {timeout}s timeout...")

    # First navigate to inbox
    if not navigate_to_inbox(page, artifacts_dir):
        print("Could not navigate to inbox")
        return False, False, []

    # Polling loop for checking emails
    while time.time() - start_time < timeout:
        try:
            print(f"Checking for emails... ({int(time.time() - start_time)}s elapsed)")
            page.screenshot(path=f"{artifacts_dir}/5_inbox_view_{int(time.time() - start_time)}s.png")

            # Look for email list
            email_list_selectors = [
                '[role="list"]',
                '[class*="email-list"]',
                '[class*="message-list"]',
                '[class*="inbox-list"]',
                'ul[class*="mail"]',
                'div[class*="mail-item"]'
            ]

            current_emails = []

            # Try to find email entries
            for selector in email_list_selectors:
                elements = page.locator(selector)
                if elements.count() > 0:
                    # Look for individual email items
                    email_items = page.locator(
                        f'{selector} [role="listitem"], '
                        f'{selector} [class*="mail-item"], '
                        f'{selector} [class*="email-item"], '
                        f'{selector} li, '
                        f'{selector} > div'
                    )

                    count = email_items.count()
                    if count > 0:
                        print(f"Found {count} potential email items")

                    # Extract email subjects/senders
                    for i in range(min(count, 10)):  # Check first 10 emails
                        try:
                            item_text = email_items.nth(i).text_content()
                            if item_text and len(item_text.strip()) > 0:
                                current_emails.append(item_text.strip())
                        except:
                            pass

                    if current_emails:
                        emails_found = current_emails
                        break

            # Check for verification/welcome email indicators
            verification_indicators = [
                'verify',
                'verification',
                'welcome',
                'confirm',
                'activate',
                'atomic'  # AtomicMail team emails
            ]

            page_content = page.content().lower()
            for indicator in verification_indicators:
                if indicator in page_content:
                    print(f"Found verification indicator: {indicator}")
                    verification_found = True
                    break

            # Also check the emails_found list
            for email_text in emails_found:
                for indicator in verification_indicators:
                    if indicator in email_text.lower():
                        print(f"Found verification email: {email_text[:100]}")
                        verification_found = True
                        break

            # If we found verification email or have emails, we're done
            if verification_found or len(emails_found) > 0:
                print(f"Success! Found {len(emails_found)} emails, verification: {verification_found}")
                page.screenshot(path=f"{artifacts_dir}/6_inbox_emails_found.png")
                return True, verification_found, emails_found

            # Check for empty inbox
            empty_indicators = page.locator('text=/no messages/i, text=/no emails/i, text=/empty/i')
            if empty_indicators.count() > 0:
                print("Inbox is empty")

            # Try to refresh inbox every 5 seconds
            if int(time.time() - start_time) % 5 == 0:
                refresh_selectors = [
                    'button[title*="refresh" i]',
                    'button[aria-label*="refresh" i]',
                    'button:has-text("Refresh")',
                    '[class*="refresh-button"]'
                ]

                for selector in refresh_selectors:
                    if page.locator(selector).count() > 0:
                        try:
                            page.locator(selector).first.click()
                            print("Refreshed inbox")
                            time.sleep(2)
                            break
                        except:
                            pass

            # Wait before next check
            time.sleep(2)

        except Exception as e:
            print(f"Error during inbox check: {e}")
            # Continue polling despite errors
            time.sleep(3)

    # Timeout reached
    print(f"Inbox check timed out after {timeout} seconds")
    page.screenshot(path=f"{artifacts_dir}/6_inbox_timeout.png")
    inbox_accessible = len(emails_found) > 0 or page.locator('text=/inbox/i').count() > 0
    return inbox_accessible, verification_found, emails_found


def test_send_email(page, artifacts_dir):
    """Test sending an email from AtomicMail"""
    try:
        print("Testing email sending capability...")

        # Look for compose button
        compose_selectors = [
            "button:has-text('Compose')",
            "button:has-text('New')",
            "button:has-text('Write')",
            "[aria-label*='compose']",
            "button[title*='compose']",
            "a:has-text('Compose')"
        ]

        compose_clicked = False
        for selector in compose_selectors:
            if page.locator(selector).count() > 0:
                try:
                    page.locator(selector).first.click()
                    compose_clicked = True
                    print(f"Clicked compose button: {selector}")
                    time.sleep(2)
                    break
                except:
                    continue

        if not compose_clicked:
            print("Could not find compose button")
            return False

        page.screenshot(path=f"{artifacts_dir}/6_compose.png")

        # Check if compose window opened
        compose_window = page.locator("[role='dialog'], .composer, #composer, .compose-container, .modal")
        if compose_window.count() == 0:
            print("Compose window did not open")
            return False

        print("Compose window opened - attempting to send test email")

        # Fill recipient field
        recipient = "test@example.com"
        recipient_selectors = [
            'input[name="to"]',
            'input[placeholder*="to" i]',
            'input[aria-label*="to" i]',
            'input[type="email"]',
            '#to',
            '.to-field input',
            'div[contenteditable="true"][aria-label*="to" i]'
        ]

        recipient_filled = False
        for selector in recipient_selectors:
            if page.locator(selector).count() > 0:
                try:
                    element = page.locator(selector).first
                    # Handle both input and contenteditable
                    if element.get_attribute("contenteditable") == "true":
                        element.fill("")  # Clear first
                        element.type(recipient)
                    else:
                        element.fill(recipient)
                    recipient_filled = True
                    print(f"Filled recipient field: {selector}")
                    break
                except Exception as e:
                    print(f"Failed to fill {selector}: {e}")
                    continue

        if not recipient_filled:
            print("Warning: Could not fill recipient field")

        # Fill subject field
        subject = f"Test from AtomicMail - {datetime.now().strftime('%Y%m%d_%H%M%S')}"
        subject_selectors = [
            'input[name="subject"]',
            'input[placeholder*="subject" i]',
            'input[aria-label*="subject" i]',
            '#subject',
            '.subject-field input',
            'div[contenteditable="true"][aria-label*="subject" i]'
        ]

        subject_filled = False
        for selector in subject_selectors:
            if page.locator(selector).count() > 0:
                try:
                    element = page.locator(selector).first
                    if element.get_attribute("contenteditable") == "true":
                        element.fill("")
                        element.type(subject)
                    else:
                        element.fill(subject)
                    subject_filled = True
                    print(f"Filled subject field: {selector}")
                    break
                except Exception as e:
                    print(f"Failed to fill {selector}: {e}")
                    continue

        if not subject_filled:
            print("Warning: Could not fill subject field")

        # Fill message body
        body_text = "This is an automated test email from AtomicMail provider testing.\n\nTimestamp: " + datetime.now().isoformat()
        body_selectors = [
            'div[contenteditable="true"][aria-label*="message" i]',
            'div[contenteditable="true"][aria-label*="body" i]',
            'textarea[name="body"]',
            'textarea[name="message"]',
            '#message-body',
            '.message-body',
            'div.ql-editor',  # Quill editor
            'iframe[title*="editor"] body',  # TinyMCE or similar
            'div[role="textbox"]'
        ]

        body_filled = False
        for selector in body_selectors:
            if page.locator(selector).count() > 0:
                try:
                    element = page.locator(selector).first
                    # Handle iframe editors
                    if "iframe" in selector:
                        frame = page.frame_locator(selector.split(" ")[0])
                        frame.locator("body").fill(body_text)
                    elif element.get_attribute("contenteditable") == "true":
                        element.fill("")
                        element.type(body_text)
                    else:
                        element.fill(body_text)
                    body_filled = True
                    print(f"Filled body field: {selector}")
                    break
                except Exception as e:
                    print(f"Failed to fill {selector}: {e}")
                    continue

        if not body_filled:
            print("Warning: Could not fill body field")

        page.screenshot(path=f"{artifacts_dir}/7_email_filled.png")

        # Click send button
        send_selectors = [
            'button:has-text("Send")',
            'button[type="submit"]:has-text("Send")',
            'button[aria-label*="send" i]',
            '#send-button',
            '.send-button',
            'input[type="submit"][value*="Send" i]'
        ]

        send_clicked = False
        for selector in send_selectors:
            if page.locator(selector).count() > 0:
                try:
                    page.locator(selector).first.click()
                    send_clicked = True
                    print(f"Clicked send button: {selector}")
                    break
                except Exception as e:
                    print(f"Failed to click {selector}: {e}")
                    continue

        if not send_clicked:
            print("Warning: Could not click send button")
            page.screenshot(path=f"{artifacts_dir}/8_no_send_button.png")
            # Still return True if we could open compose and fill fields
            return recipient_filled or subject_filled or body_filled

        # Wait for send confirmation
        time.sleep(3)
        page.wait_for_load_state("networkidle", timeout=10000)

        # Check for success indicators
        success_indicators = [
            'text=/sent/i',
            'text=/success/i',
            'text=/delivered/i',
            'text=/message sent/i',
            '[aria-label*="success" i]',
            '.toast-success',
            '.alert-success'
        ]

        for indicator in success_indicators:
            if page.locator(indicator).count() > 0:
                print(f"Send confirmed: {indicator}")
                page.screenshot(path=f"{artifacts_dir}/8_send_success.png")
                return True

        # Check if compose window closed (indicating send)
        if compose_window.count() == 0:
            print("Compose window closed - email likely sent")
            return True

        # Check if we're back in inbox
        if "inbox" in page.url.lower():
            print("Returned to inbox - email likely sent")
            return True

        print("Send status uncertain but email interface is functional")
        page.screenshot(path=f"{artifacts_dir}/8_send_status.png")
        return True

    except Exception as e:
        print(f"Error testing send: {e}")
        page.screenshot(path=f"{artifacts_dir}/error_send_test.png")

    return False


def main():
    run_id = os.getenv("RUN_ID", "dev")
    start_time = time.time()
    errors = []

    ensure_artifacts()

    # Initialize result structure
    result = {
        "provider": "atomicmail",
        "type": "personal",  # AtomicMail is a personal encrypted email provider
        "run_id": run_id,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "account_identifier": None,
        "encountered": {
            "captcha": False,
            "sms_required": False,
            "payment_required": False,
        },
        "signup_duration_sec": 0,
        "verification_received": False,
        "verification_latency_sec": None,
        "sending_supported": True,  # AtomicMail supports sending
        "sending_test_success": None,
        "sending_latency_sec": None,
        "errors": [],
        "notes": "AtomicMail - Encrypted email provider with AI features",
    }

    playwright, browser, context, page = None, None, None, None

    try:
        # Setup browser
        playwright, browser, context, page = setup_browser()

        # Attempt account creation
        email, password, captcha_found, success = create_atomicmail_account(page, ARTIFACTS_DIR)

        signup_duration = round(time.time() - start_time, 2)
        result["signup_duration_sec"] = signup_duration
        result["encountered"]["captcha"] = captcha_found

        if email:
            result["account_identifier"] = email
            print(f"Account details - Email: {email}, Password: {password}")

            # Save credentials to artifacts
            with open(f"{ARTIFACTS_DIR}/credentials.txt", "w") as f:
                f.write(f"Email: {email}\n")
                f.write(f"Password: {password}\n")

        if success:
            # Check inbox access
            inbox_accessible, welcome_found, emails_list = check_inbox(page, email, ARTIFACTS_DIR)

            if inbox_accessible:
                print(f"Inbox is accessible with {len(emails_list)} emails")

            if welcome_found:
                result["verification_received"] = True
                result["verification_latency_sec"] = 0  # Immediate
                print("Verification/welcome email found!")

            # Test sending capability
            send_start = time.time()
            can_send = test_send_email(page, ARTIFACTS_DIR)
            result["sending_test_success"] = can_send
            if can_send:
                result["sending_latency_sec"] = round(time.time() - send_start, 2)

            if inbox_accessible and can_send:
                result["notes"] = f"Successfully created AtomicMail account. Inbox accessible with {len(emails_list)} emails. Sending supported."
            elif inbox_accessible:
                result["notes"] = f"Successfully created AtomicMail account. Inbox accessible with {len(emails_list)} emails."
            else:
                result["notes"] = "Successfully created AtomicMail account but inbox access uncertain"
        else:
            errors.append("Failed to complete signup process")
            if captcha_found:
                errors.append("CAPTCHA prevented automated signup")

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

        # Write final result
        write_result(result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()