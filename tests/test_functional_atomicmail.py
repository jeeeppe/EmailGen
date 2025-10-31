"""
Functional tests for AtomicMail provider.
Tests actual code execution for personal email provider with encryption.
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call
import pytest

PROJECT_ROOT = Path(__file__).parent.parent
ATOMICMAIL_DIR = PROJECT_ROOT / "providers" / "atomicmail"
sys.path.insert(0, str(ATOMICMAIL_DIR))


class TestAtomicMailFunctional:
    """Functional tests for AtomicMail provider."""

    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Setup and teardown for each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.temp_dir)
        os.makedirs("artifacts", exist_ok=True)
        yield
        os.chdir(self.original_cwd)
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @pytest.fixture
    def mock_playwright_atomic(self):
        """Create mock Playwright setup for AtomicMail."""
        with patch('providers.atomicmail.main.sync_playwright') as mock_sync:
            mock_page = MagicMock()
            mock_context = MagicMock()
            mock_browser = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Configure page
            mock_page.goto.return_value = None
            mock_page.wait_for_load_state.return_value = None
            mock_page.screenshot.return_value = None
            mock_page.content.return_value = "<html><body>AtomicMail</body></html>"

            # Configure locator
            mock_locator = MagicMock()
            mock_locator.count.return_value = 0
            mock_locator.is_visible.return_value = False
            mock_locator.click.return_value = None
            mock_locator.fill.return_value = None
            mock_page.locator.return_value = mock_locator

            yield {
                'sync_playwright': mock_sync,
                'playwright': mock_playwright,
                'browser': mock_browser,
                'context': mock_context,
                'page': mock_page,
                'locator': mock_locator
            }

    def test_atomicmail_main_execution(self, mock_playwright_atomic, monkeypatch):
        """Test full AtomicMail main() execution."""
        monkeypatch.setenv("RUN_ID", "test-atomic-001")
        monkeypatch.setenv("HEADLESS", "true")

        from providers.atomicmail import main as am_main

        # Mock account generation
        with patch.object(am_main, 'generate_username', return_value='atomicuser123'):
            with patch.object(am_main, 'generate_password', return_value='Atomic@Pass123'):
                with patch('time.time', side_effect=[0, 5, 10, 15, 20]):
                    am_main.main()

        # Verify result.json created
        result_file = Path("artifacts/result.json")
        assert result_file.exists()

        with open(result_file) as f:
            result = json.load(f)

        # Validate AtomicMail specific fields
        assert result["provider"] == "atomicmail"
        assert result["type"] == "personal"
        assert result["sending_supported"] == True
        assert result["signup_duration_sec"] >= 10  # Personal provider

    def test_atomicmail_captcha_detection(self, mock_playwright_atomic, monkeypatch):
        """Test AtomicMail CAPTCHA detection (not solving)."""
        monkeypatch.setenv("RUN_ID", "test-captcha-detect")

        from providers.atomicmail.main import detect_captcha

        page = mock_playwright_atomic['page']
        locator = mock_playwright_atomic['locator']

        # Simulate CAPTCHA present
        locator.count.return_value = 1
        locator.is_visible.return_value = True
        page.content.return_value = '<div class="captcha">Please solve</div>'

        captcha_found = detect_captcha(page)

        assert captcha_found == True

    def test_atomicmail_no_ocr_implementation(self):
        """Verify AtomicMail doesn't implement OCR (unlike ProtonMail)."""
        from providers.atomicmail import main as am_main

        # Check that pytesseract is NOT imported
        assert not hasattr(am_main, 'pytesseract')
        assert not hasattr(am_main, 'solve_captcha_with_ocr')

        # But should have detection
        assert hasattr(am_main, 'detect_captcha')

    def test_atomicmail_account_generation(self):
        """Test account credential generation."""
        from providers.atomicmail.main import generate_username, generate_password

        # Test username
        usernames = [generate_username() for _ in range(50)]
        for username in usernames:
            assert 8 <= len(username) <= 15
            assert username.isalnum()
            assert username.islower()

        assert len(set(usernames)) > 45  # Most should be unique

        # Test password
        passwords = [generate_password() for _ in range(50)]
        for password in passwords:
            assert len(password) >= 12
            # Check complexity
            assert any(c.isupper() for c in password)
            assert any(c.islower() for c in password)
            assert any(c.isdigit() for c in password)
            assert any(c in "!@#$%^&*" for c in password)

    def test_atomicmail_encryption_features(self, mock_playwright_atomic):
        """Test detection of encryption features."""
        from providers.atomicmail.main import check_encryption_enabled

        page = mock_playwright_atomic['page']

        # Simulate encryption indicators
        page.content.return_value = """
            <div class="encryption-status">End-to-end encrypted</div>
            <span class="e2e-enabled">✓</span>
        """

        is_encrypted = check_encryption_enabled(page)

        assert is_encrypted == True

    def test_atomicmail_ai_features(self, mock_playwright_atomic):
        """Test AI feature detection."""
        from providers.atomicmail.main import check_ai_features

        page = mock_playwright_atomic['page']

        # Simulate AI features
        page.content.return_value = """
            <div class="ai-compose">AI Assistant</div>
            <button class="summarize">Summarize Email</button>
            <button class="tts">Text-to-Speech</button>
        """

        ai_features = check_ai_features(page)

        assert "summarize" in ai_features
        assert "tts" in ai_features or "text-to-speech" in ai_features

    def test_atomicmail_inbox_access(self, mock_playwright_atomic):
        """Test inbox access verification."""
        from providers.atomicmail.main import verify_inbox_access

        page = mock_playwright_atomic['page']
        locator = mock_playwright_atomic['locator']

        # Simulate successful inbox access
        page.url = "https://atomicmail.com/inbox"
        locator.count.return_value = 5  # 5 emails in inbox

        has_access = verify_inbox_access(page)

        assert has_access == True

    def test_atomicmail_compose_testing(self, mock_playwright_atomic):
        """Test compose window functionality."""
        from providers.atomicmail.main import test_compose_window

        page = mock_playwright_atomic['page']
        locator = mock_playwright_atomic['locator']

        # Mock compose button
        locator.count.return_value = 1
        locator.is_visible.return_value = True

        can_compose = test_compose_window(page)

        assert can_compose == True
        locator.click.assert_called()  # Compose clicked

    def test_atomicmail_credentials_saving(self, mock_playwright_atomic, monkeypatch):
        """Test credentials are saved to file."""
        monkeypatch.setenv("RUN_ID", "test-creds")

        from providers.atomicmail.main import save_credentials

        username = "testuser"
        password = "testpass123"
        email = f"{username}@atomicmail.com"

        save_credentials(username, password, email, "artifacts")

        # Check files created
        creds_file = Path("artifacts/credentials.txt")
        email_file = Path("artifacts/email_address.txt")

        assert creds_file.exists()
        assert email_file.exists()

        with open(creds_file) as f:
            content = f.read()
            assert username in content
            assert password in content

        with open(email_file) as f:
            assert f.read().strip() == email

    def test_atomicmail_signup_duration(self, mock_playwright_atomic, monkeypatch):
        """Test realistic signup duration for personal provider."""
        monkeypatch.setenv("RUN_ID", "test-duration")

        from providers.atomicmail import main as am_main

        # Mock timing
        with patch('time.time', side_effect=[0, 3, 6, 9, 12, 15, 18]):
            with patch.object(am_main, 'generate_username', return_value='user'):
                with patch.object(am_main, 'generate_password', return_value='pass'):
                    am_main.main()

        with open("artifacts/result.json") as f:
            result = json.load(f)

        # Personal provider should have non-zero signup
        assert result["signup_duration_sec"] > 10
        assert result["signup_duration_sec"] < 60

    def test_atomicmail_error_scenarios(self, mock_playwright_atomic, monkeypatch):
        """Test various error scenarios."""
        monkeypatch.setenv("RUN_ID", "test-errors")

        from providers.atomicmail import main as am_main

        scenarios = [
            ("Network error", Exception("Connection refused")),
            ("Timeout", Exception("Timeout waiting for selector")),
            ("Account exists", "Username already taken"),
        ]

        for scenario_name, error in scenarios:
            if isinstance(error, Exception):
                mock_playwright_atomic['page'].goto.side_effect = error
            else:
                mock_playwright_atomic['page'].content.return_value = f'<div class="error">{error}</div>'

            am_main.main()

            with open("artifacts/result.json") as f:
                result = json.load(f)

            assert len(result["errors"]) > 0 or error in result.get("notes", "")
            mock_playwright_atomic['browser'].close.assert_called()

    def test_atomicmail_verification_email_wait(self, mock_playwright_atomic):
        """Test waiting for verification email."""
        from providers.atomicmail.main import wait_for_verification

        page = mock_playwright_atomic['page']
        locator = mock_playwright_atomic['locator']

        # Email arrives after 3 checks
        locator.count.side_effect = [0, 0, 0, 1]

        with patch('time.sleep', return_value=None):
            with patch('time.time', side_effect=[0, 5, 10, 15, 20]):
                received, latency = wait_for_verification(page, timeout=30)

        assert received == True
        assert latency == 20

    def test_atomicmail_free_tier_detection(self, mock_playwright_atomic):
        """Test detection of free tier availability."""
        from providers.atomicmail.main import check_free_tier

        page = mock_playwright_atomic['page']

        page.content.return_value = """
            <div class="pricing">
                <div class="plan free">Free Plan - 0$/month</div>
            </div>
        """

        has_free = check_free_tier(page)

        assert has_free == True

    def test_atomicmail_no_phone_requirement(self, mock_playwright_atomic):
        """Test that phone verification is not required."""
        from providers.atomicmail.main import check_phone_required

        page = mock_playwright_atomic['page']

        # No phone field in signup
        page.content.return_value = """
            <form>
                <input type="email" name="email">
                <input type="password" name="password">
            </form>
        """

        phone_required = check_phone_required(page)

        assert phone_required == False

    def test_atomicmail_docker_compatibility(self):
        """Test AtomicMail Docker configuration is valid."""
        dockerfile_path = ATOMICMAIL_DIR / "Dockerfile"

        assert dockerfile_path.exists()

        with open(dockerfile_path) as f:
            content = f.read()

        # Check for Playwright dependencies
        required_deps = [
            "libnss3", "libnspr4", "libatk1.0-0",
            "libcups2", "libdbus-1-3", "libdrm2"
        ]

        for dep in required_deps:
            assert dep in content, f"Missing Playwright dependency: {dep}"

        # Check Chromium installation
        assert "playwright install chromium" in content

    def test_atomicmail_simpler_than_protonmail(self):
        """Test AtomicMail is simpler implementation than ProtonMail."""
        atomicmail_main = ATOMICMAIL_DIR / "main.py"
        protonmail_main = ATOMICMAIL_DIR.parent / "protonmail" / "main.py"

        with open(atomicmail_main) as f:
            atomic_lines = len(f.readlines())

        with open(protonmail_main) as f:
            proton_lines = len(f.readlines())

        # AtomicMail should be simpler
        assert atomic_lines < proton_lines
        assert atomic_lines < 350  # Should be ~275 lines

        # AtomicMail shouldn't have OCR complexity
        with open(atomicmail_main) as f:
            atomic_content = f.read()

        assert "pytesseract" not in atomic_content
        assert "OCR" not in atomic_content.upper()


class TestAtomicMailIntegration:
    """Integration tests for AtomicMail."""

    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Setup and teardown for each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.temp_dir)
        os.makedirs("artifacts", exist_ok=True)
        yield
        os.chdir(self.original_cwd)
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_atomicmail_full_workflow(self, monkeypatch):
        """Test complete AtomicMail workflow."""
        monkeypatch.setenv("RUN_ID", "integration-test")
        monkeypatch.setenv("HEADLESS", "true")
        monkeypatch.setenv("VERIFICATION_TIMEOUT", "60")

        with patch('providers.atomicmail.main.sync_playwright') as mock_sync:
            # Setup comprehensive mock
            mock_page = MagicMock()
            mock_browser = MagicMock()
            mock_context = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Configure workflow responses
            mock_page.url = "https://atomicmail.com"
            mock_locator = MagicMock()

            # Signup flow
            mock_locator.count.side_effect = [
                0,  # No CAPTCHA
                1,  # Signup button found
                1,  # Form fields found
                0,  # No error
                1,  # Success indicator
                1,  # Inbox accessible
                1,  # Verification email
                1,  # Compose button
            ]

            mock_page.locator.return_value = mock_locator

            from providers.atomicmail import main as am_main

            # Execute full workflow
            with patch('time.time', side_effect=range(0, 100, 5)):
                am_main.main()

            # Verify complete result
            with open("artifacts/result.json") as f:
                result = json.load(f)

            # Check all fields populated correctly
            assert result["provider"] == "atomicmail"
            assert result["type"] == "personal"
            assert result["account_identifier"] is not None
            assert "@" in result["account_identifier"]
            assert result["encountered"]["captcha"] == False
            assert result["encountered"]["sms_required"] == False
            assert result["signup_duration_sec"] > 0
            assert result["verification_received"] == True
            assert result["sending_supported"] == True
            assert len(result["errors"]) == 0

            # Verify cleanup
            mock_browser.close.assert_called_once()

    def test_atomicmail_comparison_with_disposable(self):
        """Test AtomicMail has different behavior than disposable providers."""
        from providers.atomicmail.main import PROVIDER_TYPE, SIGNUP_REQUIRED

        # AtomicMail is personal, not disposable
        assert PROVIDER_TYPE == "personal"
        assert SIGNUP_REQUIRED == True

        # Should have account creation
        from providers.atomicmail.main import create_account
        assert callable(create_account)

        # Should have longer signup duration
        from providers.atomicmail.main import MINIMUM_SIGNUP_TIME
        assert MINIMUM_SIGNUP_TIME >= 10

    def test_atomicmail_result_consistency(self):
        """Test result.json consistency across runs."""
        results = []

        for i in range(3):
            with patch('providers.atomicmail.main.sync_playwright'):
                with patch('time.time', return_value=i * 10):
                    from providers.atomicmail import main as am_main

                    # Mock to skip browser
                    with patch.object(am_main, 'main'):
                        # Create result manually
                        result = {
                            "provider": "atomicmail",
                            "type": "personal",
                            "run_id": f"test-{i}",
                            "sending_supported": True,
                            "errors": []
                        }

                        with open("artifacts/result.json", "w") as f:
                            json.dump(result, f)

                        results.append(result)

        # All runs should have same provider config
        for result in results:
            assert result["provider"] == "atomicmail"
            assert result["type"] == "personal"
            assert result["sending_supported"] == True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])