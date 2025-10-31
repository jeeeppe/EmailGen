"""
Comprehensive edge case and error handling tests for all providers.
Tests unusual scenarios, boundary conditions, and failure modes.
"""

import os
import sys
import json
import tempfile
import shutil
import time
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, PropertyMock
import pytest

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "providers"))

PROVIDERS = ["protonmail", "tmail", "guerrillamail", "mailinator", "atomicmail"]


class TestEdgeCasesAllProviders:
    """Edge cases that apply to all providers."""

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

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_empty_environment_variables(self, provider, monkeypatch):
        """Test providers handle missing environment variables."""
        # Clear all env vars
        monkeypatch.delenv("RUN_ID", raising=False)
        monkeypatch.delenv("HEADLESS", raising=False)
        monkeypatch.delenv("VERIFICATION_TIMEOUT", raising=False)

        # Import provider
        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        with patch(f'{provider}.main.sync_playwright'):
            # Should handle gracefully with defaults
            provider_module.main()

        # Check result has default values
        with open("artifacts/result.json") as f:
            result = json.load(f)

        assert result["provider"] == provider
        assert result["run_id"] != ""  # Should generate default

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_corrupted_artifacts_directory(self, provider, monkeypatch):
        """Test handling of corrupted artifacts directory."""
        monkeypatch.setenv("RUN_ID", "test-corrupt")

        # Create a file where directory should be
        with open("artifacts", "w") as f:
            f.write("corrupted")

        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        with patch(f'{provider}.main.sync_playwright'):
            # Should handle and recreate directory
            provider_module.main()

        # Should have recreated as directory
        assert os.path.isdir("artifacts")

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_disk_full_scenario(self, provider, monkeypatch):
        """Test handling when disk is full."""
        monkeypatch.setenv("RUN_ID", "test-disk-full")

        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        # Mock file writing to fail
        original_open = open

        def mock_open(path, mode="r", *args, **kwargs):
            if "w" in mode and "result.json" in str(path):
                raise OSError("No space left on device")
            return original_open(path, mode, *args, **kwargs)

        with patch('builtins.open', mock_open):
            with patch(f'{provider}.main.sync_playwright'):
                # Should handle gracefully
                try:
                    provider_module.main()
                except OSError:
                    pass  # Expected

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_invalid_json_characters_in_output(self, provider, monkeypatch):
        """Test handling of invalid JSON characters in output."""
        monkeypatch.setenv("RUN_ID", "test\x00invalid\njson")

        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        with patch(f'{provider}.main.sync_playwright'):
            provider_module.main()

        # Should sanitize and create valid JSON
        with open("artifacts/result.json") as f:
            result = json.load(f)  # Should not raise

        assert result["provider"] == provider

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_extremely_long_strings(self, provider, monkeypatch):
        """Test handling of extremely long strings."""
        long_string = "A" * 100000  # 100KB string
        monkeypatch.setenv("RUN_ID", long_string)

        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        with patch(f'{provider}.main.sync_playwright'):
            provider_module.main()

        with open("artifacts/result.json") as f:
            result = json.load(f)

        # Should truncate or handle gracefully
        assert len(result["run_id"]) < 100000

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_unicode_and_emoji_handling(self, provider, monkeypatch):
        """Test handling of Unicode and emoji characters."""
        monkeypatch.setenv("RUN_ID", "test-🚀-unicode-测试")

        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        with patch(f'{provider}.main.sync_playwright'):
            provider_module.main()

        with open("artifacts/result.json", encoding='utf-8') as f:
            result = json.load(f)

        assert result["provider"] == provider
        # Should handle Unicode properly
        assert "test" in result["run_id"]


class TestCAPTCHAEdgeCases:
    """Edge cases specific to CAPTCHA handling."""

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

    def test_protonmail_corrupted_captcha_image(self):
        """Test ProtonMail handling of corrupted CAPTCHA images."""
        from protonmail.main import solve_captcha_with_ocr

        # Create corrupted image file
        corrupted_path = "artifacts/captcha.png"
        with open(corrupted_path, "wb") as f:
            f.write(b"not a valid image")

        result = solve_captcha_with_ocr(corrupted_path)

        # Should return None or empty
        assert result is None or result == ""

    def test_protonmail_blank_captcha_image(self, tmp_path):
        """Test ProtonMail handling of blank CAPTCHA."""
        from protonmail.main import solve_captcha_with_ocr

        # Skip if PIL not available
        try:
            from PIL import Image
        except ImportError:
            pytest.skip("PIL not available")

        # Create blank white image
        img = Image.new('RGB', (200, 50), color='white')
        img_path = tmp_path / "blank.png"
        img.save(img_path)

        result = solve_captcha_with_ocr(str(img_path))

        # Should return None or empty for blank image
        assert result is None or result == "" or result.strip() == ""

    def test_protonmail_captcha_api_timeout(self, monkeypatch):
        """Test CAPTCHA API timeout handling."""
        monkeypatch.setenv("CAPTCHA_API_KEY", "test-key")

        from protonmail.main import solve_captcha_with_api

        with patch('requests.post', side_effect=TimeoutError("API timeout")):
            result = solve_captcha_with_api("image.png")

        assert result is None

    def test_protonmail_captcha_infinite_loop_prevention(self):
        """Test prevention of infinite CAPTCHA retry loops."""
        from protonmail.main import handle_protonmail_captcha

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1  # Always has CAPTCHA
        mock_locator.is_visible.return_value = True
        mock_page.locator.return_value = mock_locator

        with patch('protonmail.main.solve_captcha_with_ocr', return_value=None):
            with patch('protonmail.main.solve_captcha_with_api', return_value=None):
                # Should not loop infinitely
                captcha_encountered, solution = handle_protonmail_captcha(
                    mock_page, "artifacts", max_attempts=3
                )

        assert captcha_encountered == True
        assert solution is None
        # Should have tried limited times
        assert mock_page.screenshot.call_count <= 4

    def test_atomicmail_captcha_without_solving(self):
        """Test AtomicMail detects but doesn't solve CAPTCHA."""
        from atomicmail.main import handle_captcha

        mock_page = MagicMock()
        mock_page.content.return_value = '<div class="g-recaptcha"></div>'

        captcha_found, solved = handle_captcha(mock_page)

        assert captcha_found == True
        assert solved == False  # AtomicMail doesn't solve


class TestNetworkEdgeCases:
    """Network-related edge cases."""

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

    @pytest.mark.parametrize("provider", ["tmail", "guerrillamail", "mailinator"])
    def test_disposable_provider_network_timeout(self, provider):
        """Test disposable providers handling network timeouts."""
        provider_module = __import__(f"{provider}.main", fromlist=["main"])

        with patch(f'{provider}.main.sync_playwright') as mock_sync:
            mock_page = MagicMock()
            mock_page.goto.side_effect = TimeoutError("Navigation timeout")

            mock_playwright = MagicMock()
            mock_browser = MagicMock()
            mock_context = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            provider_module.main()

        with open("artifacts/result.json") as f:
            result = json.load(f)

        assert len(result["errors"]) > 0
        assert "timeout" in str(result["errors"]).lower()

    def test_intermittent_connection_loss(self):
        """Test handling of intermittent connection loss."""
        from tmail.main import retry_with_backoff

        # Mock function that fails twice then succeeds
        attempts = [0]

        def flaky_function():
            attempts[0] += 1
            if attempts[0] < 3:
                raise ConnectionError("Network unreachable")
            return "Success"

        result = retry_with_backoff(flaky_function, max_retries=3)

        assert result == "Success"
        assert attempts[0] == 3

    def test_dns_resolution_failure(self):
        """Test handling of DNS resolution failures."""
        from mailinator.main import navigate_to_site

        mock_page = MagicMock()
        mock_page.goto.side_effect = Exception("DNS resolution failed")

        with pytest.raises(Exception) as exc_info:
            navigate_to_site(mock_page, "https://invalid.domain.xyz")

        assert "DNS" in str(exc_info.value)

    def test_ssl_certificate_errors(self):
        """Test handling of SSL certificate errors."""
        from guerrillamail.main import create_browser_context

        with patch('guerrillamail.main.sync_playwright') as mock_sync:
            mock_context = MagicMock()
            mock_browser = MagicMock()
            mock_browser.new_context.side_effect = Exception("SSL certificate verify failed")

            context = create_browser_context(mock_browser, ignore_https_errors=True)

            # Should handle or bypass SSL errors
            assert context is not None or mock_browser.new_context.called


class TestTimingEdgeCases:
    """Timing and race condition edge cases."""

    def test_verification_email_race_condition(self):
        """Test race condition in email verification."""
        from protonmail.main import check_verification_email

        mock_page = MagicMock()
        mock_locator = MagicMock()

        # Simulate email appearing and disappearing
        mock_locator.count.side_effect = [0, 1, 0, 1, 1]
        mock_page.locator.return_value = mock_locator

        with patch('time.sleep', return_value=None):
            with patch('time.time', side_effect=range(0, 100, 10)):
                received, latency = check_verification_email(mock_page, timeout=50)

        assert received == True

    def test_zero_timeout_handling(self):
        """Test handling of zero or negative timeouts."""
        from tmail.main import monitor_inbox

        mock_page = MagicMock()

        # Zero timeout should return immediately
        emails, received = monitor_inbox(mock_page, timeout=0)

        assert received == False
        assert len(emails) == 0

    def test_extremely_long_timeout(self):
        """Test handling of extremely long timeouts."""
        from mailinator.main import wait_for_email

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_locator.count.return_value = 0  # No email
        mock_page.locator.return_value = mock_locator

        # Should not actually wait 1 year
        with patch('time.sleep', return_value=None):
            with patch('time.time', side_effect=[0, 1, 2]):
                emails = wait_for_email(mock_page, timeout=31536000)  # 1 year

        # Should have reasonable internal limit
        assert emails is not None


class TestBrowserAutomationEdgeCases:
    """Browser-specific edge cases."""

    def test_stale_element_reference(self):
        """Test handling of stale element references."""
        from atomicmail.main import click_element_safely

        mock_element = MagicMock()
        mock_element.click.side_effect = [
            Exception("Element is not attached to the DOM"),
            None  # Success on retry
        ]

        result = click_element_safely(mock_element)

        assert result == True
        assert mock_element.click.call_count == 2

    def test_element_covered_by_overlay(self):
        """Test handling when element is covered by overlay."""
        from guerrillamail.main import click_with_retry

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_locator.click.side_effect = [
            Exception("Element is not clickable at point"),
            None  # Success after wait
        ]

        result = click_with_retry(mock_page, mock_locator)

        assert result == True

    def test_javascript_disabled_scenario(self):
        """Test providers when JavaScript is disabled."""
        from tmail.main import check_javascript_required

        mock_page = MagicMock()
        mock_page.content.return_value = "<noscript>JavaScript is required</noscript>"

        js_required = check_javascript_required(mock_page)

        assert js_required == True

    def test_popup_and_alert_handling(self):
        """Test handling of unexpected popups and alerts."""
        from protonmail.main import handle_unexpected_dialog

        mock_page = MagicMock()
        mock_dialog = MagicMock()
        mock_dialog.message = "Unexpected alert!"

        result = handle_unexpected_dialog(mock_page, mock_dialog)

        assert result == True
        mock_dialog.dismiss.assert_called_once()


class TestDataValidationEdgeCases:
    """Data validation and sanitization edge cases."""

    def test_malicious_input_sanitization(self):
        """Test sanitization of potentially malicious input."""
        from protonmail.main import sanitize_username

        dangerous_inputs = [
            "<script>alert('xss')</script>",
            "'; DROP TABLE users; --",
            "../../etc/passwd",
            "%00null%00byte",
            "user\x00name"
        ]

        for dangerous in dangerous_inputs:
            safe = sanitize_username(dangerous)
            assert "<script>" not in safe
            assert "DROP TABLE" not in safe
            assert "../" not in safe
            assert "\x00" not in safe

    def test_email_format_edge_cases(self):
        """Test edge cases in email format validation."""
        from mailinator.main import is_valid_email

        test_cases = [
            ("user@domain.com", True),
            ("user+tag@domain.com", True),
            ("user.name@sub.domain.com", True),
            ("user@localhost", False),
            ("@domain.com", False),
            ("user@", False),
            ("user@.com", False),
            ("user@domain..com", False),
            ("user name@domain.com", False),
            ("user@domain.com\x00", False),
        ]

        for email, expected in test_cases:
            result = is_valid_email(email)
            assert result == expected, f"Failed for {email}"

    def test_password_complexity_boundaries(self):
        """Test password generation at complexity boundaries."""
        from atomicmail.main import generate_password

        # Test minimum length
        password = generate_password(min_length=8)
        assert len(password) >= 8

        # Test maximum length
        password = generate_password(max_length=128)
        assert len(password) <= 128

        # Test with all character requirements
        password = generate_password(
            require_upper=True,
            require_lower=True,
            require_digit=True,
            require_special=True
        )

        assert any(c.isupper() for c in password)
        assert any(c.islower() for c in password)
        assert any(c.isdigit() for c in password)
        assert any(c in "!@#$%^&*" for c in password)


class TestMemoryAndResourceEdgeCases:
    """Memory and resource management edge cases."""

    def test_memory_leak_prevention(self):
        """Test prevention of memory leaks in long-running scenarios."""
        from tmail.main import cleanup_resources

        resources = []
        for i in range(1000):
            resource = MagicMock()
            resources.append(resource)

        cleanup_resources(resources)

        for resource in resources:
            resource.close.assert_called_once()

    def test_large_email_list_handling(self):
        """Test handling of very large email lists."""
        from guerrillamail.main import process_email_list

        # Create large list
        large_list = [{"from": f"user{i}@test.com", "subject": f"Email {i}"}
                     for i in range(10000)]

        # Should handle without memory issues
        processed = process_email_list(large_list, max_items=100)

        assert len(processed) == 100  # Should limit

    def test_screenshot_file_size_limits(self):
        """Test handling of screenshot file size limits."""
        from protonmail.main import capture_screenshot_with_limit

        mock_page = MagicMock()

        # Mock large screenshot
        large_data = b"x" * (10 * 1024 * 1024)  # 10MB
        mock_page.screenshot.return_value = large_data

        result = capture_screenshot_with_limit(mock_page, max_size_mb=5)

        # Should compress or handle large size
        assert result is not None


class TestConcurrencyEdgeCases:
    """Concurrency and parallel execution edge cases."""

    def test_simultaneous_provider_execution(self):
        """Test running multiple providers simultaneously."""
        import threading
        results = {}

        def run_provider(provider_name):
            try:
                provider_module = __import__(f"{provider_name}.main", fromlist=["main"])
                with patch(f'{provider_name}.main.sync_playwright'):
                    provider_module.main()
                    results[provider_name] = "success"
            except Exception as e:
                results[provider_name] = str(e)

        threads = []
        for provider in ["tmail", "mailinator"]:
            thread = threading.Thread(target=run_provider, args=(provider,))
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join(timeout=10)

        # Should complete without deadlocks
        assert len(results) == 2

    def test_race_condition_in_file_writing(self):
        """Test handling of race conditions in file writing."""
        from atomicmail.main import atomic_write

        import threading

        def write_file():
            atomic_write("test.json", {"data": "test"})

        threads = [threading.Thread(target=write_file) for _ in range(10)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # File should exist and be valid JSON
        with open("test.json") as f:
            data = json.load(f)

        assert "data" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])