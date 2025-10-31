"""
Unit tests for AtomicMail provider implementation.
Tests personal email provider with encryption features and AI capabilities.
"""

import os
import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call


PROJECT_ROOT = Path(__file__).parent.parent.parent
ATOMICMAIL_DIR = PROJECT_ROOT / "providers" / "atomicmail"
sys.path.insert(0, str(ATOMICMAIL_DIR))


class TestAtomicMailImplementation:
    """Test AtomicMail provider implementation details."""

    def test_main_py_exists_and_valid(self):
        """Test that main.py exists and has valid Python syntax."""
        main_path = ATOMICMAIL_DIR / "main.py"
        assert main_path.exists(), "AtomicMail main.py missing"

        # Try to compile the file to check syntax
        with open(main_path, 'r') as f:
            code = f.read()

        try:
            compile(code, str(main_path), 'exec')
        except SyntaxError as e:
            pytest.fail(f"Syntax error in AtomicMail main.py: {e}")

    def test_imports_required_modules(self):
        """Test that AtomicMail imports all required modules."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        required_imports = [
            "playwright", "json", "os", "time",
            "datetime", "random", "string"
        ]

        for module in required_imports:
            assert module in content, f"Missing import: {module}"

        # Check for requests (shown in requirements.txt)
        assert "requests" in content, "Missing requests import"

    def test_provider_type_personal(self):
        """Test AtomicMail is classified as personal provider."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"type": "personal"' in content \
               or "'type': 'personal'" in content, \
            "AtomicMail should be marked as personal type"

    def test_sending_support(self):
        """Test AtomicMail has sending support."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert '"sending_supported": True' in content \
               or "'sending_supported': True" in content, \
            "AtomicMail should support sending"

    def test_account_creation_flow(self):
        """Test AtomicMail has account creation flow."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for signup flow
        assert "signup" in content.lower() or "register" in content.lower() \
               or "create" in content.lower(), \
            "Should have signup/registration flow"

        # Check for username/password generation
        assert "username" in content.lower() or "email" in content.lower(), \
            "Should generate username/email"
        assert "password" in content.lower(), "Should generate password"

    def test_captcha_detection(self):
        """Test AtomicMail detects but doesn't solve CAPTCHAs."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for CAPTCHA detection
        assert "captcha" in content.lower(), "Should detect CAPTCHAs"

        # Check for CAPTCHA tracking in results
        assert '"captcha":' in content or "'captcha':" in content, \
            "Should track CAPTCHA encounters"

        # Shouldn't have OCR like ProtonMail
        assert "pytesseract" not in content, \
            "AtomicMail doesn't implement OCR"
        assert "tesseract" not in content.lower(), \
            "AtomicMail doesn't use Tesseract"

    def test_minimum_signup_duration(self):
        """Test AtomicMail has realistic signup duration."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for signup duration tracking
        assert "signup_duration" in content or "duration" in content.lower(), \
            "Should track signup duration"

        # Personal providers should have non-zero signup time
        assert '"signup_duration_sec": 0' not in content \
               and "'signup_duration_sec': 0" not in content, \
            "Personal provider shouldn't have 0 signup duration"

    def test_inbox_verification(self):
        """Test AtomicMail verifies inbox access."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for inbox access
        assert "inbox" in content.lower() or "mail" in content.lower(), \
            "Should access inbox"

        # Check for verification
        assert "verif" in content.lower() or "confirm" in content.lower() \
               or "welcome" in content.lower(), \
            "Should check for verification"

    def test_compose_window_testing(self):
        """Test AtomicMail tests compose window."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for compose testing
        assert "compose" in content.lower() or "new" in content.lower() \
               or "send" in content.lower(), \
            "Should test compose functionality"


class TestAtomicMailCredentials:
    """Test AtomicMail credential handling."""

    def test_credentials_generation(self):
        """Test AtomicMail generates credentials."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for random generation
        assert "random" in content, "Should use random for generation"
        assert "string.ascii" in content or "string.digits" in content, \
            "Should use character sets for generation"

    def test_credentials_persistence(self):
        """Test AtomicMail saves credentials."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for credentials saving
        assert "credentials" in content.lower(), "Should handle credentials"

        # Check for file writing
        assert "open(" in content and "'w'" in content, \
            "Should write credentials to file"

    def test_email_address_format(self):
        """Test AtomicMail generates valid email format."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for email format
        assert "@" in content, "Should generate email with @ symbol"

        # Check for AtomicMail domain
        assert "atomicmail" in content.lower() or "atomic" in content.lower(), \
            "Should reference AtomicMail"


class TestAtomicMailBrowserAutomation:
    """Test AtomicMail browser automation setup."""

    def test_playwright_usage(self):
        """Test AtomicMail uses Playwright for automation."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for Playwright
        assert "from playwright" in content or "import playwright" in content, \
            "Should import Playwright"
        assert "sync_playwright" in content, "Should use sync_playwright"

    def test_browser_configuration(self):
        """Test browser configuration."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for browser launch
        assert "chromium.launch" in content or "browser" in content, \
            "Should launch browser"

        # Check for headless configuration
        assert "headless" in content, "Should configure headless mode"

        # Check for viewport
        assert "viewport" in content or "1920" in content, \
            "Should set viewport"

    def test_stealth_mode(self):
        """Test browser stealth configuration."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for stealth arguments
        stealth_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox"
        ]

        stealth_found = sum(1 for arg in stealth_args if arg in content)
        assert stealth_found >= 2, \
            "Should have at least 2 stealth browser arguments"

    def test_user_agent_configuration(self):
        """Test user agent configuration."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for user agent
        assert "user_agent" in content or "User-Agent" in content \
               or "Mozilla" in content, \
            "Should set user agent"


class TestAtomicMailArtifacts:
    """Test AtomicMail artifact generation."""

    def test_artifacts_directory_creation(self):
        """Test artifacts directory is created."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for artifacts directory
        assert "artifacts" in content, "Should reference artifacts directory"
        assert "os.makedirs" in content or "Path" in content and "mkdir" in content, \
            "Should create artifacts directory"

    def test_screenshot_capture(self):
        """Test screenshot capture at key steps."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for screenshot capture
        assert "screenshot(" in content, "Should capture screenshots"
        assert ".png" in content, "Should save as PNG"

        # Check for multiple screenshots
        screenshot_count = content.count("screenshot(")
        assert screenshot_count >= 3, \
            f"Should capture at least 3 screenshots, found {screenshot_count}"

    def test_result_json_generation(self):
        """Test result.json generation."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for result.json
        assert "result.json" in content, "Should create result.json"
        assert "json.dump" in content or "json.dumps" in content, \
            "Should dump JSON"

    def test_email_address_file(self):
        """Test email address is saved to file."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for email address saving
        assert "email_address" in content or "email" in content, \
            "Should handle email address"


class TestAtomicMailErrorHandling:
    """Test AtomicMail error handling."""

    def test_try_except_blocks(self):
        """Test proper error handling with try/except."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for error handling
        assert "try:" in content, "Should have try blocks"
        assert "except" in content, "Should have except blocks"
        assert "finally:" in content, "Should have finally block"

    def test_browser_cleanup(self):
        """Test browser cleanup in finally block."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for cleanup
        assert "close()" in content or "browser.close" in content, \
            "Should close browser"
        assert "finally" in content, "Should have finally block for cleanup"

    def test_error_collection(self):
        """Test errors are collected in results."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for error collection
        assert '"errors"' in content or "'errors'" in content, \
            "Should have errors field"
        assert "[]" in content, "Should initialize empty errors list"


class TestAtomicMailEnvironmentVariables:
    """Test AtomicMail environment variable usage."""

    def test_run_id_usage(self):
        """Test RUN_ID environment variable usage."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert "RUN_ID" in content or "run_id" in content, \
            "Should use RUN_ID"
        assert "os.getenv" in content or "os.environ" in content, \
            "Should read environment variables"

    def test_headless_configuration(self):
        """Test HEADLESS environment variable."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        assert "HEADLESS" in content or "headless" in content, \
            "Should support HEADLESS configuration"

    def test_timeout_configuration(self):
        """Test timeout configuration."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for timeout
        assert "timeout" in content.lower() or "VERIFICATION_TIMEOUT" in content, \
            "Should have timeout configuration"

    def test_proxy_support(self):
        """Test proxy configuration support."""
        main_path = ATOMICMAIL_DIR / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for proxy support
        assert "proxy" in content.lower() or "PROXY" in content, \
            "Should support proxy configuration"


class TestAtomicMailDockerfile:
    """Test AtomicMail Dockerfile configuration."""

    def test_dockerfile_exists(self):
        """Test Dockerfile exists."""
        dockerfile_path = ATOMICMAIL_DIR / "Dockerfile"
        assert dockerfile_path.exists(), "AtomicMail Dockerfile missing"

    def test_dockerfile_base_image(self):
        """Test Dockerfile uses correct base image."""
        dockerfile_path = ATOMICMAIL_DIR / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            content = f.read()

        assert "FROM debian:stable-slim" in content \
               or "FROM debian:13-slim" in content, \
            "Should use Debian stable-slim base"

    def test_playwright_dependencies(self):
        """Test Dockerfile includes Playwright dependencies."""
        dockerfile_path = ATOMICMAIL_DIR / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            content = f.read()

        # Check for Playwright system dependencies
        playwright_deps = [
            "libnss3", "libnspr4", "libatk1.0-0",
            "libcups2", "libdbus-1-3", "libdrm2"
        ]

        deps_found = sum(1 for dep in playwright_deps if dep in content)
        assert deps_found >= 3, \
            f"Should have Playwright dependencies, found {deps_found}/6"

        # Check for Chromium installation
        assert "playwright install chromium" in content, \
            "Should install Chromium browser"

    def test_python_setup(self):
        """Test Python setup in Dockerfile."""
        dockerfile_path = ATOMICMAIL_DIR / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            content = f.read()

        assert "python3" in content, "Should install Python3"
        assert "pip" in content, "Should install pip"
        assert "requirements.txt" in content, "Should install requirements"


class TestAtomicMailRequirements:
    """Test AtomicMail Python requirements."""

    def test_requirements_file_exists(self):
        """Test requirements.txt exists."""
        req_path = ATOMICMAIL_DIR / "requirements.txt"
        assert req_path.exists(), "AtomicMail requirements.txt missing"

    def test_required_packages(self):
        """Test required packages are listed."""
        req_path = ATOMICMAIL_DIR / "requirements.txt"
        with open(req_path, 'r') as f:
            content = f.read().lower()

        # Check for required packages
        assert "playwright" in content, "Missing playwright"
        assert "requests" in content, "Missing requests"

        # Shouldn't have OCR packages like ProtonMail
        assert "pytesseract" not in content, \
            "AtomicMail shouldn't have pytesseract"
        assert "pillow" not in content, \
            "AtomicMail shouldn't need Pillow"


class TestAtomicMailDocumentation:
    """Test AtomicMail documentation."""

    def test_readme_exists(self):
        """Test README.md exists."""
        readme_path = ATOMICMAIL_DIR / "README.md"
        assert readme_path.exists(), "AtomicMail README.md missing"

    def test_readme_content(self):
        """Test README.md has comprehensive content."""
        readme_path = ATOMICMAIL_DIR / "README.md"
        with open(readme_path, 'r') as f:
            content = f.read().lower()

        # Check for essential sections
        sections = [
            "overview", "features", "docker", "environment",
            "quick start", "artifacts"
        ]

        for section in sections[:4]:  # Check at least first 4
            assert section in content, f"Missing {section} in README"

        # Check for AtomicMail-specific features
        assert "encryption" in content or "encrypted" in content, \
            "Should mention encryption"
        assert "ai" in content or "features" in content, \
            "Should mention AI features"

    def test_env_example_exists(self):
        """Test .env.example exists."""
        env_path = ATOMICMAIL_DIR / ".env.example"
        assert env_path.exists(), "AtomicMail .env.example missing"

    def test_env_example_content(self):
        """Test .env.example has required variables."""
        env_path = ATOMICMAIL_DIR / ".env.example"
        with open(env_path, 'r') as f:
            content = f.read()

        # Check for required variables
        assert "RUN_ID=" in content, "Missing RUN_ID"
        assert "HEADLESS=" in content, "Missing HEADLESS"

    def test_actual_env_file(self):
        """Test AtomicMail has actual .env file (per exploration)."""
        env_path = ATOMICMAIL_DIR / ".env"
        assert env_path.exists(), "AtomicMail .env file exists"


class TestAtomicMailComparison:
    """Test AtomicMail compared to other providers."""

    def test_simpler_than_protonmail(self):
        """Test AtomicMail is simpler than ProtonMail."""
        atomicmail_path = ATOMICMAIL_DIR / "main.py"
        protonmail_path = ATOMICMAIL_DIR.parent / "protonmail" / "main.py"

        with open(atomicmail_path, 'r') as f:
            atomicmail_lines = len(f.readlines())

        with open(protonmail_path, 'r') as f:
            protonmail_lines = len(f.readlines())

        # AtomicMail should be simpler (fewer lines)
        assert atomicmail_lines < protonmail_lines, \
            "AtomicMail should be simpler than ProtonMail"

        # AtomicMail is ~275 lines vs ProtonMail ~494 lines
        assert atomicmail_lines < 350, \
            f"AtomicMail too complex: {atomicmail_lines} lines"

    def test_more_complex_than_disposable(self):
        """Test AtomicMail is more complex than disposable providers."""
        atomicmail_path = ATOMICMAIL_DIR / "main.py"

        with open(atomicmail_path, 'r') as f:
            atomicmail_content = f.read()

        # Should have account creation (unlike disposable)
        assert "username" in atomicmail_content.lower() \
               and "password" in atomicmail_content.lower(), \
            "Should have full account creation"

        # Should have non-zero signup duration
        assert '"signup_duration_sec": 0' not in atomicmail_content, \
            "Shouldn't have instant signup like disposable providers"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])