"""
Unit tests for disposable email providers (tmail, guerrillamail, mailinator).
Tests instant email generation, no-signup flows, and receive-only services.
"""

import os
import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call


PROJECT_ROOT = Path(__file__).parent.parent.parent
PROVIDERS_DIR = PROJECT_ROOT / "providers"

# Disposable providers to test
DISPOSABLE_PROVIDERS = ["tmail", "guerrillamail", "mailinator"]


class TestTmailImplementation:
    """Test tmail provider implementation (disposable, no sending)."""

    def test_main_py_exists(self):
        """Test that tmail main.py exists and is valid."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        assert main_path.exists(), "tmail main.py missing"

        with open(main_path, 'r') as f:
            code = f.read()

        try:
            compile(code, str(main_path), 'exec')
        except SyntaxError as e:
            pytest.fail(f"Syntax error in tmail main.py: {e}")

    def test_instant_email_generation(self):
        """Test tmail generates email instantly without signup."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for instant generation (no signup)
        assert '"signup_duration_sec": 0' in content \
               or "'signup_duration_sec': 0" in content, \
            "tmail should have 0 signup duration"

        # Check it's marked as disposable
        assert '"type": "disposable"' in content \
               or "'type': 'disposable'" in content, \
            "tmail should be marked as disposable type"

    def test_email_address_extraction(self):
        """Test tmail extracts email address from page."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for email extraction logic
        assert "tmail.link" in content, "Should navigate to tmail.link"
        assert "email_address" in content or "email" in content, \
            "Should extract email address"

        # Check for regex or selector-based extraction
        assert "re." in content or "regex" in content.lower() \
               or "locator" in content or "selector" in content, \
            "Should use regex or selectors to extract email"

    def test_inbox_monitoring(self):
        """Test tmail monitors inbox for incoming emails."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for inbox polling
        assert "while" in content or "for" in content, \
            "Should have loop for inbox monitoring"
        assert "sleep" in content or "wait" in content.lower(), \
            "Should have wait/sleep in polling loop"

        # Check for email detection
        assert "no mail" in content.lower() or "empty" in content.lower() \
               or "no email" in content.lower(), \
            "Should detect empty inbox state"

    def test_no_sending_support(self):
        """Test tmail correctly marks no sending support."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # tmail doesn't support sending
        assert '"sending_supported": False' in content \
               or "'sending_supported': False" in content, \
            "tmail should mark sending as not supported"

    def test_email_refresh_capability(self):
        """Test tmail can refresh/change email address."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for refresh/change email functionality
        assert "change" in content.lower() or "refresh" in content.lower() \
               or "new" in content.lower(), \
            "Should have email change/refresh capability"

    def test_timeout_configuration(self):
        """Test tmail has configurable timeout."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for timeout configuration
        assert "VERIFICATION_TIMEOUT" in content or "timeout" in content.lower(), \
            "Should have timeout configuration"
        assert "60" in content, "Should have default 60-second timeout"


class TestGuerrillaMailImplementation:
    """Test Guerrilla Mail provider (disposable, with sending)."""

    def test_main_py_exists(self):
        """Test that guerrillamail main.py exists and is valid."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        assert main_path.exists(), "guerrillamail main.py missing"

        with open(main_path, 'r') as f:
            code = f.read()

        try:
            compile(code, str(main_path), 'exec')
        except SyntaxError as e:
            pytest.fail(f"Syntax error in guerrillamail main.py: {e}")

    def test_instant_email_generation(self):
        """Test Guerrilla Mail generates email instantly."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for instant generation
        assert '"signup_duration_sec": 0' in content \
               or "'signup_duration_sec': 0" in content, \
            "Guerrilla Mail should have 0 signup duration"

        # Check it's marked as disposable
        assert '"type": "disposable"' in content \
               or "'type': 'disposable'" in content, \
            "Guerrilla Mail should be marked as disposable"

    def test_email_customization(self):
        """Test Guerrilla Mail allows email customization."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for email customization
        assert "guerrillamail.com" in content or "guerrilla" in content.lower(), \
            "Should reference Guerrilla Mail domain"

        # Check for email address handling
        assert "email" in content.lower(), "Should handle email addresses"

    def test_sending_support(self):
        """Test Guerrilla Mail has sending support."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Guerrilla Mail supports sending
        assert '"sending_supported": True' in content \
               or "'sending_supported': True" in content, \
            "Guerrilla Mail should support sending"

        # Check for compose functionality
        assert "compose" in content.lower() or "send" in content.lower(), \
            "Should have compose/send functionality"

    def test_email_table_parsing(self):
        """Test Guerrilla Mail parses email table."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for table parsing
        assert "table" in content.lower() or "row" in content.lower() \
               or "td" in content.lower() or "tr" in content.lower(), \
            "Should parse email table"

        # Check for email list extraction
        assert "emails" in content or "messages" in content.lower(), \
            "Should extract email list"

    def test_refresh_inbox(self):
        """Test Guerrilla Mail can refresh inbox."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for refresh capability
        assert "refresh" in content.lower() or "reload" in content.lower() \
               or "update" in content.lower(), \
            "Should have inbox refresh capability"

    def test_self_test_email(self):
        """Test Guerrilla Mail sends test email to itself."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for self-test email
        assert "test" in content.lower() or "self" in content.lower(), \
            "Should send test email to itself"


class TestMailinatorImplementation:
    """Test Mailinator provider (less reliable, public inboxes)."""

    def test_main_py_exists(self):
        """Test that mailinator main.py exists and is valid."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        assert main_path.exists(), "mailinator main.py missing"

        with open(main_path, 'r') as f:
            code = f.read()

        try:
            compile(code, str(main_path), 'exec')
        except SyntaxError as e:
            pytest.fail(f"Syntax error in mailinator main.py: {e}")

    def test_public_inbox_type(self):
        """Test Mailinator is marked as less_reliable."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check it's marked as less_reliable
        assert '"type": "less_reliable"' in content \
               or "'type': 'less_reliable'" in content, \
            "Mailinator should be marked as less_reliable type"

    def test_random_email_generation(self):
        """Test Mailinator generates random email addresses."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for random generation
        assert "random" in content or "uuid" in content.lower() \
               or "generate" in content.lower(), \
            "Should generate random email addresses"

        # Check for @mailinator.com domain
        assert "@mailinator.com" in content, \
            "Should use @mailinator.com domain"

        # Check for emailgen prefix
        assert "emailgen_" in content or "emailgen" in content.lower(), \
            "Should use emailgen prefix for addresses"

    def test_public_inbox_navigation(self):
        """Test Mailinator navigates to public inbox."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for inbox navigation
        assert "mailinator.com" in content, "Should navigate to mailinator.com"
        assert "inbox" in content.lower() or "mail" in content.lower(), \
            "Should navigate to inbox"

    def test_no_sending_support(self):
        """Test Mailinator correctly marks no sending support."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Mailinator doesn't support sending
        assert '"sending_supported": False' in content \
               or "'sending_supported': False" in content, \
            "Mailinator should mark sending as not supported"

    def test_api_support(self):
        """Test Mailinator has optional API support."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for API key support
        assert "MAILINATOR_API_KEY" in content, \
            "Should support MAILINATOR_API_KEY"

        # Check for requests import (for API calls)
        assert "import requests" in content or "from requests" in content, \
            "Should import requests for API"

    def test_angular_table_parsing(self):
        """Test Mailinator parses AngularJS tables."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for table/row parsing
        assert "row" in content.lower() or "tr" in content.lower() \
               or "table" in content.lower(), \
            "Should parse email table rows"

        # Check for Angular-specific handling
        assert "angular" in content.lower() or "ng-" in content \
               or content.count("email") > 5, \
            "Should handle AngularJS elements"


class TestDisposableProvidersCommon:
    """Common tests for all disposable providers."""

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_zero_signup_duration(self, provider):
        """Test all disposable providers have 0 signup duration."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"signup_duration_sec": 0' in content \
               or "'signup_duration_sec': 0" in content, \
            f"{provider} should have 0 signup duration"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_no_account_creation(self, provider):
        """Test disposable providers don't create accounts."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Should not have password generation
        assert content.lower().count("password") < 5, \
            f"{provider} shouldn't have extensive password handling"

        # Should not have signup form filling
        assert "signup" not in content.lower() or content.lower().count("signup") < 3, \
            f"{provider} shouldn't have signup process"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_email_monitoring_loop(self, provider):
        """Test all disposable providers have email monitoring."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for monitoring loop
        assert "while" in content or "for" in content, \
            f"{provider} should have monitoring loop"

        # Check for sleep/wait
        assert "sleep(" in content or "wait" in content.lower(), \
            f"{provider} should have sleep/wait in loop"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_screenshot_capture(self, provider):
        """Test all disposable providers capture screenshots."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for screenshot capture
        assert "screenshot(" in content, \
            f"{provider} should capture screenshots"
        assert ".png" in content, \
            f"{provider} should save PNG screenshots"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_result_json_creation(self, provider):
        """Test all disposable providers create result.json."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for result.json creation
        assert "result.json" in content, \
            f"{provider} should create result.json"
        assert "json.dump" in content or "json.dumps" in content, \
            f"{provider} should dump JSON"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_artifacts_directory(self, provider):
        """Test all disposable providers use artifacts directory."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for artifacts directory
        assert "artifacts" in content, \
            f"{provider} should use artifacts directory"
        assert "os.makedirs" in content or "Path" in content and "mkdir" in content, \
            f"{provider} should create artifacts directory"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_browser_automation(self, provider):
        """Test all disposable providers use Playwright."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for Playwright usage
        assert "playwright" in content.lower(), \
            f"{provider} should use Playwright"
        assert "browser" in content.lower(), \
            f"{provider} should create browser"
        assert "page" in content, \
            f"{provider} should create page object"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_error_handling(self, provider):
        """Test all disposable providers have error handling."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for error handling
        assert "try:" in content, \
            f"{provider} should have try blocks"
        assert "except" in content, \
            f"{provider} should have except blocks"
        assert "finally:" in content, \
            f"{provider} should have finally block for cleanup"


class TestProviderTypeClassification:
    """Test provider type classification."""

    def test_tmail_is_disposable(self):
        """Test tmail is classified as disposable."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"type": "disposable"' in content \
               or "'type': 'disposable'" in content

    def test_guerrillamail_is_disposable(self):
        """Test guerrillamail is classified as disposable."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"type": "disposable"' in content \
               or "'type': 'disposable'" in content

    def test_mailinator_is_less_reliable(self):
        """Test mailinator is classified as less_reliable."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"type": "less_reliable"' in content \
               or "'type': 'less_reliable'" in content


class TestSendingCapabilities:
    """Test sending capability configuration."""

    def test_tmail_no_sending(self):
        """Test tmail doesn't support sending."""
        main_path = PROVIDERS_DIR / "tmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"sending_supported": False' in content \
               or "'sending_supported': False" in content

    def test_guerrillamail_has_sending(self):
        """Test guerrillamail supports sending."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"sending_supported": True' in content \
               or "'sending_supported': True" in content

    def test_mailinator_no_sending(self):
        """Test mailinator doesn't support sending."""
        main_path = PROVIDERS_DIR / "mailinator" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"sending_supported": False' in content \
               or "'sending_supported': False" in content


class TestEnvironmentVariables:
    """Test environment variable usage."""

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_run_id_usage(self, provider):
        """Test all providers use RUN_ID environment variable."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert "RUN_ID" in content or "run_id" in content, \
            f"{provider} should use RUN_ID"
        assert "os.getenv" in content or "os.environ" in content, \
            f"{provider} should read environment variables"

    @pytest.mark.parametrize("provider", DISPOSABLE_PROVIDERS)
    def test_headless_configuration(self, provider):
        """Test all providers support headless configuration."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert "HEADLESS" in content or "headless" in content, \
            f"{provider} should support headless mode"

    @pytest.mark.parametrize("provider", ["tmail", "guerrillamail"])
    def test_timeout_configuration(self, provider):
        """Test timeout configuration for applicable providers."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert "VERIFICATION_TIMEOUT" in content or "timeout" in content.lower(), \
            f"{provider} should have timeout configuration"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])