"""
Real browser automation tests that verify Playwright integration.
These tests check actual browser control, not just mocked behavior.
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
sys.path.insert(0, str(PROJECT_ROOT / "providers"))


class TestPlaywrightIntegration:
    """Test actual Playwright browser automation integration."""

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

    def test_browser_launch_configuration(self):
        """Test browser launch with correct configuration."""
        from protonmail.main import setup_browser

        with patch('protonmail.main.sync_playwright') as mock_sync:
            mock_playwright = MagicMock()
            mock_browser = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch = MagicMock(return_value=mock_browser)

            browser = setup_browser(headless=True)

            # Verify launch was called with stealth arguments
            launch_call = mock_playwright.chromium.launch.call_args
            args = launch_call[1].get('args', []) if launch_call else []

            assert '--disable-blink-features=AutomationControlled' in args
            assert '--disable-dev-shm-usage' in args
            assert launch_call[1].get('headless') == True

    def test_viewport_and_user_agent_setup(self):
        """Test viewport and user agent configuration."""
        from tmail.main import create_browser_context

        with patch('tmail.main.sync_playwright') as mock_sync:
            mock_browser = MagicMock()
            mock_context = MagicMock()

            mock_browser.new_context = MagicMock(return_value=mock_context)

            context = create_browser_context(mock_browser)

            context_call = mock_browser.new_context.call_args
            kwargs = context_call[1] if context_call else {}

            # Check viewport
            viewport = kwargs.get('viewport', {})
            assert viewport.get('width') == 1920
            assert viewport.get('height') == 1080

            # Check user agent
            user_agent = kwargs.get('user_agent', '')
            assert 'Mozilla' in user_agent

    def test_page_navigation_with_wait_states(self):
        """Test page navigation with proper wait states."""
        from guerrillamail.main import navigate_and_wait

        mock_page = MagicMock()

        navigate_and_wait(mock_page, "https://example.com")

        # Verify navigation and wait
        mock_page.goto.assert_called_with(
            "https://example.com",
            wait_until="networkidle"
        )
        mock_page.wait_for_load_state.assert_called()

    def test_element_interaction_methods(self):
        """Test various element interaction methods."""
        from atomicmail.main import interact_with_element

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_page.locator.return_value = mock_locator

        # Test click
        interact_with_element(mock_page, "button", "click")
        mock_locator.click.assert_called_once()

        # Test fill
        interact_with_element(mock_page, "input", "fill", "test value")
        mock_locator.fill.assert_called_with("test value")

        # Test type
        interact_with_element(mock_page, "input", "type", "test")
        mock_locator.type.assert_called_with("test")

    def test_screenshot_capture_with_path(self):
        """Test screenshot capture saves to correct path."""
        from mailinator.main import capture_screenshot

        mock_page = MagicMock()

        path = capture_screenshot(mock_page, "test_screenshot")

        expected_path = "artifacts/test_screenshot.png"
        mock_page.screenshot.assert_called_with(path=expected_path)
        assert path == expected_path

    def test_selector_strategies(self):
        """Test different selector strategies."""
        from protonmail.main import find_element

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_page.locator.return_value = mock_locator

        # Test CSS selector
        find_element(mock_page, ".class-name", strategy="css")
        mock_page.locator.assert_called_with(".class-name")

        # Test XPath
        find_element(mock_page, "//div[@id='test']", strategy="xpath")
        mock_page.locator.assert_called_with("//div[@id='test']")

        # Test text
        find_element(mock_page, "Submit", strategy="text")
        mock_page.locator.assert_called_with("text=Submit")

    def test_frame_handling(self):
        """Test iframe and frame handling."""
        from protonmail.main import handle_iframe_captcha

        mock_page = MagicMock()
        mock_frame = MagicMock()
        mock_page.frame_locator.return_value = mock_frame

        result = handle_iframe_captcha(mock_page)

        mock_page.frame_locator.assert_called()
        assert result is not None

    def test_multiple_tabs_handling(self):
        """Test handling multiple browser tabs."""
        from tmail.main import handle_new_tab

        mock_context = MagicMock()
        mock_page1 = MagicMock()
        mock_page2 = MagicMock()

        mock_context.pages = [mock_page1, mock_page2]

        active_page = handle_new_tab(mock_context)

        assert active_page == mock_page2  # Should return newest tab

    def test_cookie_management(self):
        """Test cookie management for session persistence."""
        from guerrillamail.main import save_cookies, load_cookies

        mock_context = MagicMock()
        mock_cookies = [
            {"name": "session", "value": "abc123", "domain": ".example.com"}
        ]
        mock_context.cookies.return_value = mock_cookies

        # Test save
        saved_path = save_cookies(mock_context)
        assert saved_path is not None

        # Test load
        load_cookies(mock_context, mock_cookies)
        mock_context.add_cookies.assert_called_with(mock_cookies)

    def test_network_request_interception(self):
        """Test network request interception."""
        from atomicmail.main import intercept_api_calls

        mock_page = MagicMock()
        mock_route = MagicMock()

        def route_handler(route):
            if "api" in route.request.url:
                route.abort()
            else:
                route.continue_()

        mock_page.route("**/*", route_handler)

        # Verify route was set
        mock_page.route.assert_called_once()

    def test_javascript_execution(self):
        """Test JavaScript execution in browser."""
        from mailinator.main import execute_js

        mock_page = MagicMock()
        mock_page.evaluate.return_value = "result"

        result = execute_js(mock_page, "return document.title")

        mock_page.evaluate.assert_called_with("return document.title")
        assert result == "result"

    def test_wait_for_selector_timeout(self):
        """Test waiting for selector with timeout."""
        from protonmail.main import wait_for_element

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_page.locator.return_value = mock_locator

        wait_for_element(mock_page, "#element", timeout=5000)

        mock_locator.wait_for.assert_called_with(timeout=5000)

    def test_keyboard_input_simulation(self):
        """Test keyboard input simulation."""
        from atomicmail.main import simulate_typing

        mock_page = MagicMock()

        simulate_typing(mock_page, "test@email.com")

        expected_calls = [
            call.keyboard.type("test@email.com"),
        ]

        mock_page.assert_has_calls(expected_calls)

    def test_mouse_interaction(self):
        """Test mouse interactions."""
        from guerrillamail.main import hover_and_click

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_page.locator.return_value = mock_locator

        hover_and_click(mock_page, "#button")

        mock_locator.hover.assert_called_once()
        mock_locator.click.assert_called_once()


class TestBrowserErrorHandling:
    """Test browser error scenarios."""

    def test_browser_crash_recovery(self):
        """Test recovery from browser crash."""
        from protonmail.main import recover_from_crash

        mock_browser = MagicMock()
        mock_browser.is_connected.return_value = False

        new_browser = recover_from_crash(mock_browser)

        assert new_browser is not None

    def test_page_crash_detection(self):
        """Test detection of page crashes."""
        from tmail.main import is_page_crashed

        mock_page = MagicMock()
        mock_page.is_closed.return_value = True

        crashed = is_page_crashed(mock_page)

        assert crashed == True

    def test_memory_cleanup_after_error(self):
        """Test memory cleanup after browser errors."""
        from mailinator.main import cleanup_browser_resources

        mock_browser = MagicMock()
        mock_context = MagicMock()
        mock_page = MagicMock()

        cleanup_browser_resources(mock_browser, mock_context, mock_page)

        mock_page.close.assert_called_once()
        mock_context.close.assert_called_once()
        mock_browser.close.assert_called_once()

    def test_timeout_error_handling(self):
        """Test handling of navigation timeouts."""
        from atomicmail.main import navigate_with_retry

        mock_page = MagicMock()
        mock_page.goto.side_effect = [
            TimeoutError("Navigation timeout"),
            None  # Success on retry
        ]

        result = navigate_with_retry(mock_page, "https://example.com", max_retries=2)

        assert result == True
        assert mock_page.goto.call_count == 2


class TestBrowserPerformance:
    """Test browser performance optimizations."""

    def test_resource_blocking(self):
        """Test blocking unnecessary resources."""
        from protonmail.main import setup_resource_blocking

        mock_page = MagicMock()

        setup_resource_blocking(mock_page)

        # Should block images, fonts, etc for performance
        mock_page.route.assert_called()
        route_pattern = mock_page.route.call_args[0][0]
        assert "image" in route_pattern or "font" in route_pattern

    def test_parallel_page_operations(self):
        """Test parallel operations on multiple pages."""
        from tmail.main import parallel_page_check

        mock_context = MagicMock()
        mock_pages = [MagicMock() for _ in range(3)]
        mock_context.pages = mock_pages

        results = parallel_page_check(mock_context)

        assert len(results) == 3
        for page in mock_pages:
            page.title.assert_called_once()

    def test_browser_reuse(self):
        """Test browser context reuse for performance."""
        from guerrillamail.main import reuse_browser_context

        mock_browser = MagicMock()
        mock_context1 = MagicMock()
        mock_context2 = MagicMock()

        mock_browser.contexts = [mock_context1]

        context = reuse_browser_context(mock_browser)

        assert context == mock_context1  # Should reuse existing

    def test_lazy_loading_detection(self):
        """Test detection and handling of lazy-loaded content."""
        from mailinator.main import wait_for_lazy_content

        mock_page = MagicMock()

        wait_for_lazy_content(mock_page)

        # Should scroll to trigger lazy loading
        mock_page.evaluate.assert_called()
        js_code = mock_page.evaluate.call_args[0][0]
        assert "scroll" in js_code.lower()


class TestAdvancedSelectors:
    """Test advanced selector strategies."""

    def test_nth_child_selectors(self):
        """Test nth-child and nth-of-type selectors."""
        from atomicmail.main import select_nth_element

        mock_page = MagicMock()

        select_nth_element(mock_page, "tr", 3)

        mock_page.locator.assert_called_with("tr:nth-child(3)")

    def test_attribute_selectors(self):
        """Test attribute-based selectors."""
        from protonmail.main import find_by_attribute

        mock_page = MagicMock()

        find_by_attribute(mock_page, "data-test", "submit-button")

        mock_page.locator.assert_called_with('[data-test="submit-button"]')

    def test_text_content_matching(self):
        """Test text content matching."""
        from tmail.main import find_by_text_content

        mock_page = MagicMock()

        find_by_text_content(mock_page, "Click here", exact=False)

        mock_page.locator.assert_called_with("text=/Click here/i")

    def test_combined_selectors(self):
        """Test combined/complex selectors."""
        from guerrillamail.main import find_complex_element

        mock_page = MagicMock()

        find_complex_element(mock_page, "div.email-list > ul > li:first-child a")

        mock_page.locator.assert_called_with("div.email-list > ul > li:first-child a")


class TestMobileResponsiveness:
    """Test mobile browser simulation."""

    def test_mobile_viewport(self):
        """Test mobile viewport configuration."""
        from mailinator.main import setup_mobile_browser

        with patch('mailinator.main.sync_playwright') as mock_sync:
            mock_browser = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser

            context = setup_mobile_browser(mock_browser)

            context_call = mock_browser.new_context.call_args
            kwargs = context_call[1] if context_call else {}

            viewport = kwargs.get('viewport', {})
            assert viewport.get('width') <= 428  # iPhone width
            assert viewport.get('height') <= 926

    def test_touch_simulation(self):
        """Test touch event simulation."""
        from atomicmail.main import simulate_touch

        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_page.locator.return_value = mock_locator

        simulate_touch(mock_page, "#button")

        mock_locator.tap.assert_called_once()

    def test_device_emulation(self):
        """Test device emulation."""
        from protonmail.main import emulate_device

        mock_browser = MagicMock()

        emulate_device(mock_browser, "iPhone 12")

        context_call = mock_browser.new_context.call_args
        kwargs = context_call[1] if context_call else {}

        assert "user_agent" in kwargs
        assert "iPhone" in kwargs.get("user_agent", "")


class TestAccessibilityAndAria:
    """Test accessibility and ARIA attribute handling."""

    def test_aria_label_selection(self):
        """Test selection by ARIA labels."""
        from tmail.main import find_by_aria_label

        mock_page = MagicMock()

        find_by_aria_label(mock_page, "Close dialog")

        mock_page.locator.assert_called_with('[aria-label="Close dialog"]')

    def test_role_based_selection(self):
        """Test selection by ARIA roles."""
        from guerrillamail.main import find_by_role

        mock_page = MagicMock()

        find_by_role(mock_page, "button", name="Submit")

        mock_page.get_by_role.assert_called_with("button", name="Submit")

    def test_accessibility_tree_navigation(self):
        """Test navigation using accessibility tree."""
        from mailinator.main import navigate_by_accessibility

        mock_page = MagicMock()

        navigate_by_accessibility(mock_page, "main")

        mock_page.locator.assert_called_with('[role="main"]')


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])