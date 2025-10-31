"""
Functional tests for ProtonMail provider that actually test code execution,
not just string patterns in source files.
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call, PropertyMock
import pytest

# Add provider to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
PROTONMAIL_DIR = PROJECT_ROOT / "providers" / "protonmail"
sys.path.insert(0, str(PROTONMAIL_DIR))


class TestProtonMailFunctional:
    """Functional tests that execute ProtonMail code."""

    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Setup and teardown for each test."""
        # Create temp artifacts directory
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.temp_dir)
        os.makedirs("artifacts", exist_ok=True)

        yield

        # Cleanup
        os.chdir(self.original_cwd)
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @pytest.fixture
    def mock_playwright(self):
        """Create a fully functional mock Playwright setup."""
        with patch('providers.protonmail.main.sync_playwright') as mock_sync:
            # Create mock objects
            mock_page = MagicMock()
            mock_context = MagicMock()
            mock_browser = MagicMock()
            mock_playwright_instance = MagicMock()

            # Configure the chain
            mock_sync.return_value.__enter__.return_value = mock_playwright_instance
            mock_playwright_instance.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Configure page methods
            mock_page.goto.return_value = None
            mock_page.wait_for_load_state.return_value = None
            mock_page.screenshot.return_value = None
            mock_page.content.return_value = "<html><body>Test</body></html>"

            # Locator mock
            mock_locator = MagicMock()
            mock_locator.count.return_value = 0
            mock_locator.is_visible.return_value = False
            mock_locator.click.return_value = None
            mock_locator.fill.return_value = None
            mock_page.locator.return_value = mock_locator

            yield {
                'sync_playwright': mock_sync,
                'playwright': mock_playwright_instance,
                'browser': mock_browser,
                'context': mock_context,
                'page': mock_page,
                'locator': mock_locator
            }

    def test_main_execution_without_captcha(self, mock_playwright, monkeypatch):
        """Test full main() execution without CAPTCHA encounter."""
        # Set environment variables
        monkeypatch.setenv("RUN_ID", "test-run-001")
        monkeypatch.setenv("HEADLESS", "true")

        # Import after mocking
        from providers.protonmail import main as pm

        # Mock the main function components
        with patch.object(pm, 'generate_username', return_value='testuser123'):
            with patch.object(pm, 'generate_password', return_value='Test@Pass123'):
                with patch.object(pm, 'handle_protonmail_captcha', return_value=(False, None)):
                    with patch('time.time', side_effect=[0, 10, 15, 20, 25, 30]):
                        # Execute main
                        pm.main()

        # Verify result.json was created
        result_file = Path("artifacts/result.json")
        assert result_file.exists(), "result.json not created"

        # Load and validate result
        with open(result_file) as f:
            result = json.load(f)

        # Validate result structure
        assert result["provider"] == "protonmail"
        assert result["type"] == "personal"
        assert result["run_id"] == "test-run-001"
        assert result["signup_duration_sec"] == 30
        assert "encountered" in result
        assert result["encountered"]["captcha"] == False

    def test_main_execution_with_captcha(self, mock_playwright, monkeypatch):
        """Test main() execution with CAPTCHA encounter and solving."""
        monkeypatch.setenv("RUN_ID", "test-captcha")
        monkeypatch.setenv("CAPTCHA_API_KEY", "test-key")

        from providers.protonmail import main as pm

        # Mock CAPTCHA encounter and solving
        with patch.object(pm, 'handle_protonmail_captcha', return_value=(True, "solved123")):
            with patch.object(pm, 'generate_username', return_value='user456'):
                with patch.object(pm, 'generate_password', return_value='Pass456!'):
                    with patch('time.time', side_effect=[0, 5, 10, 15, 20, 25]):
                        pm.main()

        # Check result
        with open("artifacts/result.json") as f:
            result = json.load(f)

        assert result["encountered"]["captcha"] == True
        assert result["notes"] == "CAPTCHA solved successfully"

    def test_generate_username_function(self):
        """Test username generation produces valid usernames."""
        from providers.protonmail.main import generate_username

        usernames = [generate_username() for _ in range(100)]

        for username in usernames:
            # Check length
            assert 8 <= len(username) <= 15, f"Invalid username length: {username}"
            # Check characters
            assert username.isalnum(), f"Username contains invalid characters: {username}"
            # Check lowercase
            assert username.islower(), f"Username not lowercase: {username}"

        # Check uniqueness
        assert len(set(usernames)) > 95, "Username generation not random enough"

    def test_generate_password_function(self):
        """Test password generation meets requirements."""
        from providers.protonmail.main import generate_password

        passwords = [generate_password() for _ in range(100)]

        for password in passwords:
            # Check length
            assert len(password) >= 12, f"Password too short: {password}"
            # Check complexity
            has_upper = any(c.isupper() for c in password)
            has_lower = any(c.islower() for c in password)
            has_digit = any(c.isdigit() for c in password)
            has_special = any(c in "!@#$%^&*" for c in password)

            assert has_upper, f"Password missing uppercase: {password}"
            assert has_lower, f"Password missing lowercase: {password}"
            assert has_digit, f"Password missing digit: {password}"
            assert has_special, f"Password missing special char: {password}"

    @pytest.mark.skipif(not os.path.exists("/usr/bin/tesseract") and not os.path.exists("/usr/local/bin/tesseract"),
                        reason="Tesseract not installed")
    def test_ocr_captcha_solving_real(self, tmp_path):
        """Test OCR CAPTCHA solving with real Tesseract."""
        from providers.protonmail.main import solve_captcha_with_ocr

        # Create a simple test image with text
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new('RGB', (200, 50), color='white')
        draw = ImageDraw.Draw(img)
        # Use default font
        draw.text((10, 10), "TEST123", fill='black')

        img_path = tmp_path / "captcha.png"
        img.save(img_path)

        # Test OCR
        result = solve_captcha_with_ocr(str(img_path))

        assert result is not None, "OCR failed to return result"
        assert "TEST" in result.upper() or "123" in result, f"OCR didn't detect text: {result}"

    def test_captcha_api_solving(self, monkeypatch):
        """Test CAPTCHA API solving function."""
        from providers.protonmail.main import solve_captcha_with_api

        monkeypatch.setenv("CAPTCHA_API_KEY", "test-api-key")

        # Mock requests
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.json.return_value = {"success": True, "solution": "ABCD1234"}
            mock_post.return_value = mock_response

            result = solve_captcha_with_api("/path/to/image.png")

            assert result == "ABCD1234"
            mock_post.assert_called_once()

    def test_handle_protonmail_captcha_with_multiple_attempts(self, mock_playwright, monkeypatch):
        """Test CAPTCHA handling with retry logic."""
        from providers.protonmail.main import handle_protonmail_captcha

        page = mock_playwright['page']
        locator = mock_playwright['locator']

        # Simulate CAPTCHA present
        locator.count.return_value = 1
        locator.is_visible.return_value = True

        # Mock OCR failure then success
        with patch('providers.protonmail.main.solve_captcha_with_ocr',
                   side_effect=[None, None, "SOLUTION"]):

            captcha_encountered, solution = handle_protonmail_captcha(page, "artifacts")

            assert captcha_encountered == True
            assert solution == "SOLUTION"
            # Verify screenshots were taken
            assert page.screenshot.call_count >= 1

    def test_error_handling_in_main(self, mock_playwright, monkeypatch):
        """Test error handling and cleanup in main function."""
        monkeypatch.setenv("RUN_ID", "test-error")

        from providers.protonmail import main as pm

        # Force an error
        mock_playwright['page'].goto.side_effect = Exception("Network error")

        # Should not raise, but handle gracefully
        pm.main()

        # Check error was recorded
        with open("artifacts/result.json") as f:
            result = json.load(f)

        assert len(result["errors"]) > 0
        assert "Network error" in str(result["errors"])

        # Verify cleanup was called
        mock_playwright['browser'].close.assert_called_once()

    def test_screenshot_capture_at_steps(self, mock_playwright, monkeypatch):
        """Test screenshots are captured at each step."""
        monkeypatch.setenv("RUN_ID", "test-screenshots")

        from providers.protonmail import main as pm

        # Track screenshot calls
        screenshot_calls = []
        mock_playwright['page'].screenshot.side_effect = lambda path=None, **kwargs: screenshot_calls.append(path)

        pm.main()

        # Verify multiple screenshots taken
        assert len(screenshot_calls) >= 3, "Not enough screenshots captured"

        # Check screenshot naming
        expected_patterns = ["homepage", "signup", "form"]
        for pattern in expected_patterns[:len(screenshot_calls)]:
            found = any(pattern in str(call).lower() for call in screenshot_calls if call)
            assert found, f"No screenshot with pattern '{pattern}'"

    def test_verification_email_checking_logic(self, mock_playwright, monkeypatch):
        """Test email verification checking with timeout."""
        from providers.protonmail.main import check_verification_email

        page = mock_playwright['page']
        locator = mock_playwright['locator']

        # Simulate no email initially, then email arrives
        locator.count.side_effect = [0, 0, 0, 1]

        with patch('time.sleep', return_value=None):  # Speed up test
            with patch('time.time', side_effect=[0, 10, 20, 30, 40]):
                received, latency = check_verification_email(page, timeout=60)

        assert received == True
        assert latency == 40

    def test_sending_capability_check(self, mock_playwright):
        """Test email sending capability verification."""
        from providers.protonmail.main import test_sending_capability

        page = mock_playwright['page']
        locator = mock_playwright['locator']

        # Simulate compose button found
        locator.count.return_value = 1
        locator.is_visible.return_value = True

        can_send, latency = test_sending_capability(page)

        assert can_send == True
        assert latency >= 0
        locator.click.assert_called()  # Verify compose was clicked

    def test_result_json_schema_compliance(self, monkeypatch):
        """Test that generated result.json matches required schema."""
        monkeypatch.setenv("RUN_ID", "schema-test")

        from providers.protonmail import main as pm

        # Mock to skip actual browser automation
        with patch('providers.protonmail.main.sync_playwright'):
            with patch('providers.protonmail.main.handle_protonmail_captcha', return_value=(False, None)):
                pm.main()

        # Validate schema
        with open("artifacts/result.json") as f:
            result = json.load(f)

        # Required fields
        required = [
            "provider", "type", "run_id", "created_at", "account_identifier",
            "encountered", "signup_duration_sec", "verification_received",
            "sending_supported", "errors", "notes"
        ]

        for field in required:
            assert field in result, f"Missing required field: {field}"

        # Check nested fields
        assert "captcha" in result["encountered"]
        assert "sms_required" in result["encountered"]
        assert "payment_required" in result["encountered"]

        # Check types
        assert isinstance(result["signup_duration_sec"], (int, float))
        assert isinstance(result["errors"], list)
        assert isinstance(result["verification_received"], bool)

    def test_proxy_configuration(self, mock_playwright, monkeypatch):
        """Test proxy configuration is applied."""
        monkeypatch.setenv("HTTP_PROXY", "http://proxy:8080")
        monkeypatch.setenv("HTTPS_PROXY", "https://proxy:8443")

        from providers.protonmail import main as pm

        # Capture browser launch args
        launch_args = {}
        def capture_launch(**kwargs):
            launch_args.update(kwargs)
            return mock_playwright['browser']

        mock_playwright['playwright'].chromium.launch = capture_launch

        with patch('providers.protonmail.main.handle_protonmail_captcha', return_value=(False, None)):
            pm.main()

        # Verify proxy was configured
        assert 'proxy' in launch_args or 'args' in launch_args

    def test_captcha_image_extraction_and_processing(self, mock_playwright, tmp_path):
        """Test CAPTCHA image extraction from page."""
        from providers.protonmail.main import extract_captcha_image

        page = mock_playwright['page']
        locator = mock_playwright['locator']

        # Mock CAPTCHA element
        captcha_element = MagicMock()
        captcha_element.screenshot.return_value = b"fake_image_data"
        locator.first = captcha_element

        # Test extraction
        img_path = extract_captcha_image(page, str(tmp_path))

        assert img_path is not None
        assert os.path.exists(img_path)
        captcha_element.screenshot.assert_called_once()

    def test_concurrent_captcha_and_form_handling(self, mock_playwright):
        """Test handling CAPTCHA while filling form."""
        from providers.protonmail.main import fill_signup_form_with_captcha

        page = mock_playwright['page']
        locator = mock_playwright['locator']

        # Test concurrent handling
        result = fill_signup_form_with_captcha(
            page,
            username="testuser",
            password="testpass",
            captcha_solution="ABCD"
        )

        assert result == True
        # Verify form fields were filled
        assert locator.fill.call_count >= 2  # Username and password

    def test_rate_limiting_detection(self, mock_playwright):
        """Test detection of rate limiting."""
        from providers.protonmail.main import detect_rate_limiting

        page = mock_playwright['page']

        # Simulate rate limit message
        page.content.return_value = "<div>Too many requests. Please try again later.</div>"

        is_rate_limited = detect_rate_limiting(page)

        assert is_rate_limited == True

    def test_account_creation_failure_scenarios(self, mock_playwright, monkeypatch):
        """Test various account creation failure scenarios."""
        monkeypatch.setenv("RUN_ID", "failure-test")

        from providers.protonmail import main as pm

        scenarios = [
            ("Username taken", "username already exists"),
            ("Weak password", "password is too weak"),
            ("IP blocked", "your IP has been blocked"),
        ]

        for scenario_name, error_msg in scenarios:
            page = mock_playwright['page']
            page.content.return_value = f"<div class='error'>{error_msg}</div>"

            with patch('providers.protonmail.main.handle_protonmail_captcha', return_value=(False, None)):
                pm.main()

            with open("artifacts/result.json") as f:
                result = json.load(f)

            assert len(result["errors"]) > 0 or error_msg in result.get("notes", "")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])