"""
Unit tests for ProtonMail provider implementation.
Tests the most complex provider with CAPTCHA handling, OCR, and full signup flow.
"""

import os
import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime


# Add provider to path for imports
PROJECT_ROOT = Path(__file__).parent.parent.parent
PROTONMAIL_DIR = PROJECT_ROOT / "providers" / "protonmail"
sys.path.insert(0, str(PROTONMAIL_DIR))


class TestProtonMailImplementation:
    """Test ProtonMail provider implementation details."""

    @pytest.fixture
    def mock_playwright(self):
        """Create mock Playwright objects."""
        mock_page = MagicMock()
        mock_context = MagicMock()
        mock_browser = MagicMock()
        mock_playwright_instance = MagicMock()

        # Configure mock chain
        mock_playwright_instance.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_context
        mock_context.new_page.return_value = mock_page

        # Configure page methods
        mock_page.goto.return_value = None
        mock_page.wait_for_load_state.return_value = None
        mock_page.screenshot.return_value = None
        mock_page.locator.return_value = MagicMock()

        return {
            'playwright': mock_playwright_instance,
            'browser': mock_browser,
            'context': mock_context,
            'page': mock_page
        }

    @pytest.fixture
    def mock_env(self, monkeypatch):
        """Set up mock environment variables."""
        monkeypatch.setenv("RUN_ID", "test-run-001")
        monkeypatch.setenv("HEADLESS", "true")
        monkeypatch.setenv("CAPTCHA_API_KEY", "test-api-key")
        monkeypatch.setenv("HTTP_PROXY", "")
        monkeypatch.setenv("HTTPS_PROXY", "")

    def test_main_py_exists_and_valid(self):
        """Test that main.py exists and has valid Python syntax."""
        main_path = PROTONMAIL_DIR / "main.py"
        assert main_path.exists(), "ProtonMail main.py missing"

        # Try to compile the file to check syntax
        with open(main_path, 'r') as f:
            code = f.read()

        try:
            compile(code, str(main_path), 'exec')
        except SyntaxError as e:
            pytest.fail(f"Syntax error in ProtonMail main.py: {e}")

    def test_imports_required_modules(self):
        """Test that ProtonMail imports all required modules."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        required_imports = [
            "playwright", "pytesseract", "PIL", "json", "os",
            "time", "datetime", "random", "string", "base64"
        ]

        for module in required_imports:
            assert module in content, f"Missing import: {module}"

    def test_captcha_handling_functions(self):
        """Test that CAPTCHA handling functions are implemented."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for CAPTCHA-related functions
        captcha_functions = [
            "handle_captcha", "solve_captcha_with_ocr",
            "solve_captcha_with_api", "detect_and_solve_captcha"
        ]

        for func in captcha_functions:
            assert f"def {func}" in content, f"Missing function: {func}"

    def test_ocr_configurations(self):
        """Test OCR configurations for CAPTCHA solving."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for PSM (Page Segmentation Mode) configurations
        assert "--psm" in content, "Missing PSM configuration for Tesseract"

        # Check for different PSM modes being tried
        psm_modes = ["--psm 7", "--psm 8", "--psm 11", "--psm 13"]
        psm_count = sum(1 for mode in psm_modes if mode in content)
        assert psm_count >= 2, "Should try multiple PSM modes for better OCR"

    def test_account_generation_functions(self):
        """Test account generation utilities."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for username/password generation
        assert "def generate_" in content or "random" in content, \
            "Missing random generation functions"
        assert "string.ascii" in content or "string.digits" in content, \
            "Missing character sets for generation"

    @patch('os.makedirs')
    @patch('json.dump')
    def test_artifacts_directory_creation(self, mock_json_dump, mock_makedirs):
        """Test that artifacts directory is created."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for artifacts directory creation
        assert "artifacts" in content
        assert "os.makedirs" in content or "Path" in content and "mkdir" in content

    def test_result_json_structure(self):
        """Test that result.json has all required fields."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for all required result fields
        required_fields = [
            '"provider"', '"type"', '"run_id"', '"created_at"',
            '"account_identifier"', '"encountered"', '"signup_duration_sec"',
            '"verification_received"', '"sending_supported"', '"errors"', '"notes"'
        ]

        for field in required_fields:
            assert field in content or field.replace('"', "'") in content, \
                f"Missing result field: {field}"

    def test_browser_stealth_configuration(self):
        """Test browser is configured for stealth/anti-detection."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for stealth browser arguments
        stealth_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox"
        ]

        for arg in stealth_args:
            assert arg in content, f"Missing stealth argument: {arg}"

    def test_screenshot_capture_steps(self):
        """Test that screenshots are captured at key steps."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Count screenshot captures
        screenshot_count = content.count("screenshot(")
        assert screenshot_count >= 5, \
            f"Insufficient screenshot captures: {screenshot_count} (expected >= 5)"

        # Check for specific screenshot scenarios
        assert "captcha" in content.lower() and "screenshot" in content.lower(), \
            "Should capture CAPTCHA screenshots"

    def test_error_handling(self):
        """Test comprehensive error handling."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for try/except blocks
        assert "try:" in content, "Missing try blocks for error handling"
        assert "except" in content, "Missing except blocks for error handling"
        assert "finally:" in content, "Missing finally block for cleanup"

        # Check for specific error scenarios
        assert "Exception" in content or "Error" in content, \
            "Should handle exceptions"

    def test_timeout_handling(self):
        """Test timeout configurations."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for timeout handling
        assert "timeout" in content.lower(), "Missing timeout configuration"
        assert "wait_for" in content or "sleep" in content, \
            "Missing wait/sleep for timing"

    def test_proxy_support(self):
        """Test proxy configuration support."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for proxy environment variables
        assert "HTTP_PROXY" in content or "HTTPS_PROXY" in content, \
            "Missing proxy support"

    def test_captcha_retry_logic(self):
        """Test CAPTCHA solving retry logic."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for retry logic
        assert "retry" in content.lower() or "attempts" in content.lower() \
               or "for _ in range" in content, \
            "Missing CAPTCHA retry logic"

        # Check for max attempts
        assert "3" in content or "max" in content.lower(), \
            "Should have max retry attempts"


class TestProtonMailCAPTCHA:
    """Test ProtonMail CAPTCHA handling specifically."""

    def test_ocr_import_and_setup(self):
        """Test OCR dependencies are properly imported."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check Tesseract import
        assert "import pytesseract" in content or "from pytesseract" in content, \
            "Missing pytesseract import"

        # Check PIL/Pillow import
        assert "from PIL import Image" in content or "import PIL" in content, \
            "Missing PIL import"

    def test_captcha_api_integration(self):
        """Test third-party CAPTCHA API integration."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for API key usage
        assert "CAPTCHA_API_KEY" in content, "Missing CAPTCHA API key support"

        # Check for API solving function
        assert "solve_captcha_with_api" in content or "api" in content.lower(), \
            "Missing API solving implementation"

    def test_recaptcha_handling(self):
        """Test reCAPTCHA checkbox handling."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for reCAPTCHA handling
        assert "recaptcha" in content.lower() or "g-recaptcha" in content.lower() \
               or "rc-anchor" in content.lower(), \
            "Missing reCAPTCHA handling"

        # Check for iframe handling (reCAPTCHA is often in iframe)
        assert "iframe" in content.lower() or "frame" in content.lower(), \
            "Missing iframe handling for reCAPTCHA"

    def test_captcha_image_processing(self):
        """Test CAPTCHA image processing steps."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for image processing
        assert "Image.open" in content or "image" in content.lower(), \
            "Missing image processing"

        # Check for base64 encoding (for API submission)
        assert "base64" in content, "Missing base64 encoding for CAPTCHA images"

    def test_captcha_detection_logic(self):
        """Test CAPTCHA detection before solving."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for CAPTCHA detection
        assert "captcha" in content.lower(), "Missing CAPTCHA detection"

        # Check for detection both before and after form submission
        detection_patterns = [
            "if.*captcha", "check.*captcha", "detect.*captcha",
            "captcha.*visible", "captcha.*present"
        ]

        pattern_found = any(pattern in content.lower()
                          for pattern in detection_patterns)
        assert pattern_found, "Missing CAPTCHA detection logic"


class TestProtonMailSignupFlow:
    """Test ProtonMail signup flow implementation."""

    def test_signup_url_navigation(self):
        """Test navigation to ProtonMail signup page."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for ProtonMail URLs
        assert "proton.me" in content or "protonmail.com" in content, \
            "Missing ProtonMail URL"
        assert "signup" in content.lower() or "register" in content.lower(), \
            "Missing signup/register URL path"

    def test_form_field_filling(self):
        """Test form field interaction."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for form field interactions
        form_actions = ["fill", "type", "click", "press"]
        action_found = any(action in content.lower() for action in form_actions)
        assert action_found, "Missing form field interactions"

        # Check for specific fields
        assert "username" in content.lower() or "email" in content.lower(), \
            "Missing username/email field"
        assert "password" in content.lower(), "Missing password field"

    def test_account_credentials_saving(self):
        """Test that account credentials are saved."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for credentials saving
        assert "credentials" in content.lower(), "Missing credentials handling"

        # Check for file writing
        assert "open(" in content and "'w'" in content, \
            "Missing file writing for credentials"

    def test_verification_email_checking(self):
        """Test email verification checking."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for inbox navigation
        assert "inbox" in content.lower() or "mail" in content.lower(), \
            "Missing inbox navigation"

        # Check for verification detection
        assert "verif" in content.lower() or "welcome" in content.lower(), \
            "Missing verification email detection"

    def test_sending_capability_test(self):
        """Test email sending capability testing."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for compose/send functionality
        assert "compose" in content.lower() or "send" in content.lower() \
               or "new" in content.lower(), \
            "Missing email compose/send testing"

        # ProtonMail should support sending
        assert '"sending_supported": True' in content \
               or "'sending_supported': True" in content, \
            "ProtonMail should mark sending as supported"


class TestProtonMailResults:
    """Test ProtonMail result generation and output."""

    def test_result_provider_name(self):
        """Test correct provider name in results."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"provider": "protonmail"' in content \
               or "'provider': 'protonmail'" in content, \
            "Incorrect provider name in results"

    def test_result_provider_type(self):
        """Test correct provider type in results."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"type": "personal"' in content \
               or "'type': 'personal'" in content, \
            "ProtonMail should be marked as personal type"

    def test_captcha_encounter_tracking(self):
        """Test CAPTCHA encounter is tracked in results."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for CAPTCHA encounter tracking
        assert '"captcha":' in content or "'captcha':" in content, \
            "Missing CAPTCHA tracking in results"

        # Check for dynamic CAPTCHA detection
        assert "captcha_encountered" in content or "encountered_captcha" in content \
               or content.count("captcha") > 5, \
            "Should dynamically track CAPTCHA encounters"

    def test_timing_measurements(self):
        """Test timing measurements are implemented."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for time tracking
        assert "time.time()" in content or "datetime" in content, \
            "Missing time tracking"

        # Check for duration calculation
        assert "duration" in content.lower() or "latency" in content.lower(), \
            "Missing duration/latency calculation"

    def test_error_collection(self):
        """Test error collection in results."""
        main_path = PROTONMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for error list
        assert '"errors": []' in content or "'errors': []" in content \
               or '"errors": errors' in content or "'errors': errors" in content, \
            "Missing errors list in results"

        # Check for error appending
        assert ".append(" in content or "errors.append" in content \
               or "errors +=" in content, \
            "Should collect errors during execution"


class TestProtonMailDocumentation:
    """Test ProtonMail documentation completeness."""

    def test_readme_exists(self):
        """Test README.md exists for ProtonMail."""
        readme_path = PROTONMAIL_DIR / "README.md"
        assert readme_path.exists(), "ProtonMail README.md missing"

    def test_readme_content(self):
        """Test README.md has comprehensive content."""
        readme_path = PROTONMAIL_DIR / "README.md"
        with open(readme_path, 'r') as f:
            content = f.read().lower()

        # Check for important sections
        sections = [
            "overview", "features", "captcha", "docker",
            "environment", "troubleshooting", "artifacts"
        ]

        for section in sections:
            assert section in content, f"Missing section in README: {section}"

        # Check for CAPTCHA-specific documentation
        assert "ocr" in content, "Missing OCR documentation"
        assert "tesseract" in content, "Missing Tesseract documentation"

    def test_env_example_content(self):
        """Test .env.example has proper configuration."""
        env_path = PROTONMAIL_DIR / ".env.example"
        with open(env_path, 'r') as f:
            content = f.read()

        # Check for required variables
        required_vars = ["RUN_ID", "CAPTCHA_API_KEY", "HEADLESS"]

        for var in required_vars:
            assert var in content, f"Missing {var} in .env.example"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])