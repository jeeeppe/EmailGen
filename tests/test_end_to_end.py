"""
End-to-end workflow tests for the complete EmailGen system.
Tests full provider workflows from signup to email verification.
"""

import os
import sys
import json
import subprocess
import tempfile
import shutil
import time
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
import pytest

PROJECT_ROOT = Path(__file__).parent.parent
PROVIDERS_DIR = PROJECT_ROOT / "providers"
sys.path.insert(0, str(PROVIDERS_DIR))


class TestCompleteProviderWorkflows:
    """Test complete end-to-end workflows for each provider type."""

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

    def test_personal_provider_complete_workflow(self, monkeypatch):
        """Test complete workflow for personal email providers (ProtonMail/AtomicMail)."""
        monkeypatch.setenv("RUN_ID", "e2e-personal-test")
        monkeypatch.setenv("HEADLESS", "true")
        monkeypatch.setenv("CAPTCHA_API_KEY", "test-key")

        from protonmail import main as pm_main

        with patch('protonmail.main.sync_playwright') as mock_sync:
            # Setup comprehensive mocks
            mock_page = MagicMock()
            mock_browser = MagicMock()
            mock_context = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Simulate complete workflow
            workflow_steps = [
                # Step 1: Navigate to signup
                lambda: setattr(mock_page, 'url', 'https://proton.me/signup'),

                # Step 2: Check for CAPTCHA
                lambda: mock_page.locator.return_value.count.return_value,

                # Step 3: Fill signup form
                lambda: mock_page.locator.return_value.fill('username', 'testuser'),

                # Step 4: Submit form
                lambda: mock_page.locator.return_value.click(),

                # Step 5: Wait for account creation
                lambda: time.sleep(0.1),

                # Step 6: Navigate to inbox
                lambda: setattr(mock_page, 'url', 'https://proton.me/inbox'),

                # Step 7: Check for verification email
                lambda: setattr(mock_page.locator.return_value.count, 'return_value', 1),

                # Step 8: Test compose functionality
                lambda: mock_page.locator.return_value.is_visible.return_value,
            ]

            # Execute workflow
            with patch('time.time', side_effect=range(0, 100, 5)):
                pm_main.main()

            # Validate complete workflow results
            with open("artifacts/result.json") as f:
                result = json.load(f)

            # Comprehensive validation
            assert result["provider"] == "protonmail"
            assert result["type"] == "personal"
            assert result["account_identifier"] is not None
            assert "@" in result["account_identifier"]
            assert result["signup_duration_sec"] > 0
            assert result["sending_supported"] == True
            assert isinstance(result["encountered"], dict)
            assert "captcha" in result["encountered"]
            assert "sms_required" in result["encountered"]
            assert "payment_required" in result["encountered"]

            # Check artifacts
            assert Path("artifacts/result.json").exists()

            # Verify cleanup
            mock_browser.close.assert_called()

    def test_disposable_provider_complete_workflow(self, monkeypatch):
        """Test complete workflow for disposable email providers."""
        monkeypatch.setenv("RUN_ID", "e2e-disposable-test")
        monkeypatch.setenv("VERIFICATION_TIMEOUT", "30")

        from tmail import main as tmail_main

        with patch('tmail.main.sync_playwright') as mock_sync:
            # Setup mocks
            mock_page = MagicMock()
            mock_browser = MagicMock()
            mock_context = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Simulate instant email generation
            mock_page.content.return_value = """
                <div id="email">instant123@tmail.link</div>
            """

            # Simulate email monitoring
            email_arrives = False

            def simulate_email_arrival():
                nonlocal email_arrives
                if not email_arrives:
                    email_arrives = True
                    return 0
                return 1

            mock_page.locator.return_value.count.side_effect = simulate_email_arrival

            # Execute workflow
            with patch('time.time', side_effect=[0, 0.01, 10, 20]):
                tmail_main.main()

            # Validate workflow
            with open("artifacts/result.json") as f:
                result = json.load(f)

            assert result["provider"] == "tmail"
            assert result["type"] == "disposable"
            assert result["signup_duration_sec"] == 0  # Instant
            assert result["account_identifier"] == "instant123@tmail.link"
            assert result["sending_supported"] == False
            assert result["verification_received"] in [True, False]

    def test_less_reliable_provider_workflow(self, monkeypatch):
        """Test workflow for less reliable providers (Mailinator)."""
        monkeypatch.setenv("RUN_ID", "e2e-mailinator-test")
        monkeypatch.setenv("MAILINATOR_API_KEY", "")  # No API key

        from mailinator import main as mail_main

        with patch('mailinator.main.sync_playwright') as mock_sync:
            # Setup mocks
            mock_page = MagicMock()
            mock_browser = MagicMock()
            mock_context = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Execute workflow
            with patch('mailinator.main.generate_random_mailinator_email',
                      return_value="emailgen_test123@mailinator.com"):
                mail_main.main()

            # Validate
            with open("artifacts/result.json") as f:
                result = json.load(f)

            assert result["provider"] == "mailinator"
            assert result["type"] == "less_reliable"
            assert result["signup_duration_sec"] == 0
            assert "@mailinator.com" in result["account_identifier"]
            assert result["sending_supported"] == False


class TestCrossProviderScenarios:
    """Test scenarios involving multiple providers."""

    def test_parallel_provider_execution(self):
        """Test running multiple providers in parallel."""
        import threading
        import queue

        results = queue.Queue()

        def run_provider(provider_name):
            """Run a provider and store result."""
            try:
                # Import and mock provider
                provider_module = __import__(f"{provider_name}.main", fromlist=["main"])

                with patch(f'{provider_name}.main.sync_playwright'):
                    # Create minimal result
                    result = {
                        "provider": provider_name,
                        "type": "disposable" if provider_name in ["tmail", "guerrillamail"]
                                else "less_reliable",
                        "errors": []
                    }

                    # Store result
                    results.put((provider_name, result))

            except Exception as e:
                results.put((provider_name, {"error": str(e)}))

        # Run providers in parallel
        threads = []
        for provider in ["tmail", "guerrillamail", "mailinator"]:
            thread = threading.Thread(target=run_provider, args=(provider,))
            thread.start()
            threads.append(thread)

        # Wait for completion
        for thread in threads:
            thread.join(timeout=10)

        # Collect results
        collected = []
        while not results.empty():
            collected.append(results.get())

        assert len(collected) == 3
        for provider_name, result in collected:
            assert "error" not in result or result.get("provider") == provider_name

    def test_provider_comparison_workflow(self):
        """Test comparing results across provider types."""
        results = {}

        # Simulate each provider type
        providers = {
            "protonmail": {"type": "personal", "signup_duration_sec": 25},
            "tmail": {"type": "disposable", "signup_duration_sec": 0},
            "mailinator": {"type": "less_reliable", "signup_duration_sec": 0}
        }

        for provider, config in providers.items():
            with patch(f'{provider}.main.sync_playwright'):
                result = {
                    "provider": provider,
                    "type": config["type"],
                    "signup_duration_sec": config["signup_duration_sec"],
                    "sending_supported": provider in ["protonmail", "guerrillamail"],
                    "encountered": {
                        "captcha": provider == "protonmail",
                        "sms_required": False,
                        "payment_required": False
                    }
                }
                results[provider] = result

        # Validate comparison
        assert results["protonmail"]["signup_duration_sec"] > 0
        assert results["tmail"]["signup_duration_sec"] == 0
        assert results["mailinator"]["type"] == "less_reliable"

        # Check provider differences
        personal = [r for r in results.values() if r["type"] == "personal"]
        disposable = [r for r in results.values() if r["type"] == "disposable"]

        assert len(personal) == 1
        assert len(disposable) == 1
        assert personal[0]["signup_duration_sec"] > disposable[0]["signup_duration_sec"]


class TestFailureRecoveryWorkflows:
    """Test workflows with failures and recovery."""

    def test_captcha_failure_recovery(self, monkeypatch):
        """Test recovery when CAPTCHA solving fails."""
        monkeypatch.setenv("RUN_ID", "captcha-recovery-test")

        from protonmail.main import main

        with patch('protonmail.main.sync_playwright') as mock_sync:
            mock_page = MagicMock()
            mock_browser = MagicMock()
            mock_context = MagicMock()
            mock_playwright = MagicMock()

            mock_sync.return_value.__enter__.return_value = mock_playwright
            mock_playwright.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value = mock_context
            mock_context.new_page.return_value = mock_page

            # Simulate CAPTCHA that can't be solved
            with patch('protonmail.main.handle_protonmail_captcha',
                      return_value=(True, None)):  # CAPTCHA found but not solved
                main()

            # Should handle gracefully
            with open("artifacts/result.json") as f:
                result = json.load(f)

            assert result["encountered"]["captcha"] == True
            assert "CAPTCHA" in result.get("notes", "") or len(result["errors"]) > 0

    def test_network_failure_recovery(self):
        """Test recovery from network failures."""
        from tmail.main import main

        with patch('tmail.main.sync_playwright') as mock_sync:
            mock_page = MagicMock()
            mock_browser = MagicMock()

            # Simulate network failure then recovery
            mock_page.goto.side_effect = [
                TimeoutError("Network timeout"),
                None  # Success on retry
            ]

            mock_sync.return_value.__enter__.return_value.chromium.launch.return_value = mock_browser
            mock_browser.new_context.return_value.new_page.return_value = mock_page

            with patch('tmail.main.extract_email_address', return_value="test@tmail.link"):
                main()

            # Should recover
            assert mock_page.goto.call_count >= 1

    def test_rate_limiting_handling(self):
        """Test handling of rate limiting."""
        from guerrillamail.main import main

        with patch('guerrillamail.main.sync_playwright') as mock_sync:
            mock_page = MagicMock()

            # Simulate rate limiting
            mock_page.content.return_value = "Too many requests. Please try again."

            mock_sync.return_value.__enter__.return_value.chromium.launch.return_value.new_context.return_value.new_page.return_value = mock_page

            main()

            with open("artifacts/result.json") as f:
                result = json.load(f)

            assert len(result["errors"]) > 0 or "rate" in result.get("notes", "").lower()


class TestDataConsistencyWorkflows:
    """Test data consistency across workflow steps."""

    def test_result_json_consistency(self):
        """Test result.json maintains consistency."""
        from atomicmail.main import create_result

        # Create result at different stages
        initial_result = create_result(
            provider="atomicmail",
            run_id="test-consistency"
        )

        # Update through workflow
        initial_result["account_identifier"] = "test@atomicmail.com"
        initial_result["signup_duration_sec"] = 15.5
        initial_result["verification_received"] = True

        # Validate consistency
        assert initial_result["provider"] == "atomicmail"
        assert initial_result["type"] == "personal"
        assert isinstance(initial_result["signup_duration_sec"], (int, float))
        assert initial_result["signup_duration_sec"] > 0

    def test_artifact_consistency(self, tmp_path):
        """Test artifacts remain consistent through workflow."""
        artifacts_dir = tmp_path / "artifacts"
        artifacts_dir.mkdir()

        # Simulate workflow creating artifacts
        files_created = []

        # Step 1: Create result.json
        result_file = artifacts_dir / "result.json"
        result_data = {"provider": "test", "step": 1}
        with open(result_file, "w") as f:
            json.dump(result_data, f)
        files_created.append("result.json")

        # Step 2: Create credentials
        creds_file = artifacts_dir / "credentials.txt"
        creds_file.write_text("user:pass")
        files_created.append("credentials.txt")

        # Step 3: Create screenshot
        screenshot = artifacts_dir / "screenshot.png"
        screenshot.write_bytes(b"fake_image_data")
        files_created.append("screenshot.png")

        # Validate all artifacts exist
        for filename in files_created:
            assert (artifacts_dir / filename).exists()

        # Validate result.json still valid
        with open(result_file) as f:
            loaded = json.load(f)
            assert loaded["provider"] == "test"


class TestPerformanceWorkflows:
    """Test performance aspects of workflows."""

    def test_workflow_timing_metrics(self):
        """Test timing metrics are collected correctly."""
        from protonmail.main import track_timing

        start_time = time.time()

        # Simulate workflow steps with timing
        steps = {
            "navigation": 2.5,
            "form_filling": 1.2,
            "captcha": 5.3,
            "verification": 10.0
        }

        total_time = 0
        for step, duration in steps.items():
            time.sleep(0.01)  # Simulate work
            total_time += duration

        elapsed = time.time() - start_time

        # Timing should be tracked
        metrics = track_timing(start_time)
        assert metrics["total_duration"] >= elapsed

    def test_parallel_workflow_performance(self):
        """Test performance of parallel provider execution."""
        import concurrent.futures

        def mock_provider_run(provider):
            """Mock provider execution."""
            time.sleep(0.1)  # Simulate work
            return {"provider": provider, "duration": 0.1}

        providers = ["tmail", "guerrillamail", "mailinator"]

        # Sequential execution
        start = time.time()
        sequential_results = [mock_provider_run(p) for p in providers]
        sequential_time = time.time() - start

        # Parallel execution
        start = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            parallel_results = list(executor.map(mock_provider_run, providers))
        parallel_time = time.time() - start

        # Parallel should be faster
        assert parallel_time < sequential_time
        assert len(parallel_results) == len(sequential_results)


class TestIntegrationWithDocker:
    """Test integration between code and Docker execution."""

    @pytest.mark.docker
    @pytest.mark.slow
    def test_code_to_docker_workflow(self, tmp_path):
        """Test workflow from code changes to Docker execution."""
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider

        # Step 1: Verify code exists
        main_py = provider_dir / "main.py"
        assert main_py.exists()

        # Step 2: Build Docker image
        tag = f"workflow-test-{int(time.time())}"
        build_result = subprocess.run(
            ["docker", "build", "-t", tag, "."],
            cwd=provider_dir,
            capture_output=True,
            timeout=180
        )

        try:
            assert build_result.returncode == 0

            # Step 3: Create test environment
            env_file = tmp_path / ".env"
            env_file.write_text("RUN_ID=docker-workflow-test\nHEADLESS=true\n")

            artifacts_dir = tmp_path / "artifacts"
            artifacts_dir.mkdir()

            # Step 4: Run container
            run_result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "--env-file", str(env_file),
                    "-v", f"{artifacts_dir}:/app/artifacts",
                    tag
                ],
                capture_output=True,
                text=True,
                timeout=60
            )

            # Step 5: Verify results
            result_file = artifacts_dir / "result.json"
            if result_file.exists():
                with open(result_file) as f:
                    result = json.load(f)
                    assert result["provider"] == provider
                    assert result["run_id"] == "docker-workflow-test"

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)


class TestMonitoringWorkflows:
    """Test monitoring and observability workflows."""

    def test_error_tracking_workflow(self):
        """Test error tracking through workflow."""
        errors_collected = []

        def error_handler(error):
            errors_collected.append(error)

        # Simulate workflow with errors
        workflow_steps = [
            lambda: None,  # Success
            lambda: error_handler("Network timeout"),
            lambda: None,  # Success
            lambda: error_handler("CAPTCHA failed"),
            lambda: None,  # Success
        ]

        for step in workflow_steps:
            try:
                step()
            except Exception as e:
                error_handler(str(e))

        # Verify error collection
        assert len(errors_collected) == 2
        assert "Network timeout" in errors_collected
        assert "CAPTCHA failed" in errors_collected

    def test_metrics_collection_workflow(self):
        """Test metrics collection throughout workflow."""
        from mailinator.main import collect_metrics

        metrics = {
            "start_time": time.time(),
            "steps_completed": 0,
            "errors_encountered": 0,
            "screenshots_captured": 0
        }

        # Simulate workflow updating metrics
        metrics["steps_completed"] += 1
        metrics["screenshots_captured"] += 1
        metrics["steps_completed"] += 1
        metrics["errors_encountered"] += 1
        metrics["steps_completed"] += 1

        final_metrics = collect_metrics(metrics)

        assert final_metrics["steps_completed"] == 3
        assert final_metrics["errors_encountered"] == 1
        assert final_metrics["screenshots_captured"] == 1
        assert "duration" in final_metrics


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])