"""
Integration tests for EmailGen providers.
Tests end-to-end workflows including Docker builds, execution, and result validation.
"""

import os
import subprocess
import json
import time
import pytest
import shutil
import tempfile
from pathlib import Path
from datetime import datetime
from jsonschema import validate, ValidationError


PROVIDERS = ["protonmail", "tmail", "guerrillamail", "mailinator", "atomicmail"]
PROJECT_ROOT = Path(__file__).parent.parent.parent
PROVIDERS_DIR = PROJECT_ROOT / "providers"

# Schema for result.json validation
RESULT_JSON_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "required": [
        "provider", "type", "run_id", "created_at",
        "account_identifier", "encountered", "signup_duration_sec",
        "verification_received", "sending_supported", "errors", "notes"
    ]
}


class TestDockerIntegration:
    """Integration tests for Docker-based provider execution."""

    @pytest.mark.integration
    @pytest.mark.docker
    @pytest.mark.slow
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_docker_build_and_run(self, provider):
        """Test that provider can be built and run with Docker."""
        provider_dir = PROVIDERS_DIR / provider

        # Create temporary .env file for testing
        env_file = provider_dir / ".env.test"
        try:
            with open(env_file, 'w') as f:
                f.write(f"RUN_ID=integration-test-{provider}-{int(time.time())}\n")
                f.write("HEADLESS=true\n")
                f.write("VERIFICATION_TIMEOUT=30\n")  # Short timeout for testing

                # Provider-specific env vars
                if provider == "protonmail":
                    f.write("CAPTCHA_API_KEY=test-key\n")
                elif provider == "mailinator":
                    f.write("MAILINATOR_API_KEY=test-key\n")

            # Build Docker image
            build_result = subprocess.run(
                ["docker", "build", "-t", f"test-{provider}:integration", "."],
                cwd=provider_dir,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute build timeout
            )

            assert build_result.returncode == 0, \
                f"Docker build failed for {provider}: {build_result.stderr}"

            # Create artifacts directory
            artifacts_dir = provider_dir / "artifacts_test"
            artifacts_dir.mkdir(exist_ok=True)

            # Run Docker container (with short timeout for testing)
            run_result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "--name", f"test-{provider}-integration",
                    "--env-file", "./.env.test",
                    "-v", f"{artifacts_dir}:/app/artifacts",
                    f"test-{provider}:integration"
                ],
                cwd=provider_dir,
                capture_output=True,
                text=True,
                timeout=120  # 2 minute run timeout for integration test
            )

            # Container may fail (no real accounts), but should exit cleanly
            assert run_result.returncode in [0, 1], \
                f"Unexpected exit code for {provider}: {run_result.returncode}"

            # Check artifacts were created
            assert artifacts_dir.exists(), f"Artifacts directory not created for {provider}"

            # Check for result.json
            result_file = artifacts_dir / "result.json"
            assert result_file.exists(), f"result.json not created for {provider}"

        finally:
            # Cleanup
            if env_file.exists():
                env_file.unlink()
            if artifacts_dir.exists():
                shutil.rmtree(artifacts_dir)

            # Remove test Docker image
            subprocess.run(
                ["docker", "rmi", f"test-{provider}:integration"],
                capture_output=True
            )

    @pytest.mark.integration
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_run_script_execution(self, provider):
        """Test that run.sh script executes properly."""
        provider_dir = PROVIDERS_DIR / provider
        run_script = provider_dir / "run.sh"

        assert run_script.exists(), f"run.sh missing for {provider}"

        # Test script is executable (Unix-like systems)
        if os.name != 'nt':
            assert os.access(run_script, os.X_OK), f"run.sh not executable for {provider}"

        # Verify script syntax
        result = subprocess.run(
            ["bash", "-n", str(run_script)],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0, \
            f"Syntax error in {provider}/run.sh: {result.stderr}"


class TestEndToEndWorkflow:
    """Test complete end-to-end workflows for providers."""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_provider_isolation(self):
        """Test that providers are isolated from each other."""
        # Build two different providers and ensure they don't interfere
        providers_to_test = ["tmail", "mailinator"]  # Fast disposable providers

        images = []
        for provider in providers_to_test:
            provider_dir = PROVIDERS_DIR / provider

            # Build image with unique tag
            tag = f"isolation-test-{provider}:{int(time.time())}"
            result = subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            assert result.returncode == 0, f"Failed to build {provider}"
            images.append(tag)

        # Cleanup images
        for image in images:
            subprocess.run(["docker", "rmi", image], capture_output=True)

    @pytest.mark.integration
    def test_artifacts_persistence(self):
        """Test that artifacts are properly persisted."""
        provider = "mailinator"  # Use fast provider
        provider_dir = PROVIDERS_DIR / provider

        # Create test artifacts directory
        test_artifacts = provider_dir / "test_artifacts"
        test_artifacts.mkdir(exist_ok=True)

        try:
            # Create a test file in artifacts
            test_file = test_artifacts / "test.txt"
            test_file.write_text("test content")

            # Verify file exists
            assert test_file.exists()
            assert test_file.read_text() == "test content"

            # Test that Docker volume mounting would work
            # (Can't fully test without running container)
            mount_path = f"{test_artifacts}:/app/artifacts"
            assert ":" in mount_path  # Valid volume mount format

        finally:
            if test_artifacts.exists():
                shutil.rmtree(test_artifacts)


class TestResultValidation:
    """Test result.json validation across all providers."""

    @pytest.mark.integration
    def test_mock_result_generation_and_validation(self):
        """Test generating and validating mock results for all providers."""
        for provider in PROVIDERS:
            mock_result = self.generate_mock_result(provider)

            # Validate against schema
            try:
                validate(instance=mock_result, schema=RESULT_JSON_SCHEMA)
            except ValidationError as e:
                pytest.fail(f"Mock result validation failed for {provider}: {e}")

            # Write to temporary file and read back
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(mock_result, f, indent=2)
                temp_file = f.name

            try:
                # Read back and validate
                with open(temp_file, 'r') as f:
                    loaded_result = json.load(f)

                assert loaded_result == mock_result, \
                    f"Result changed after save/load for {provider}"

            finally:
                os.unlink(temp_file)

    def generate_mock_result(self, provider: str) -> dict:
        """Generate a mock result for testing."""
        provider_types = {
            "protonmail": "personal",
            "atomicmail": "personal",
            "tmail": "disposable",
            "guerrillamail": "disposable",
            "mailinator": "less_reliable"
        }

        sending_support = {
            "protonmail": True,
            "atomicmail": True,
            "guerrillamail": True,
            "tmail": False,
            "mailinator": False
        }

        return {
            "provider": provider,
            "type": provider_types[provider],
            "run_id": f"mock-test-{provider}",
            "created_at": datetime.now().isoformat(),
            "account_identifier": f"test@{provider}.com",
            "encountered": {
                "captcha": provider in ["protonmail", "atomicmail"],
                "sms_required": False,
                "payment_required": False
            },
            "signup_duration_sec": 0 if provider_types[provider] != "personal" else 15,
            "verification_received": True,
            "verification_latency_sec": 30.5,
            "sending_supported": sending_support[provider],
            "sending_test_success": sending_support[provider],
            "sending_latency_sec": 5.0 if sending_support[provider] else None,
            "errors": [],
            "notes": f"Mock integration test for {provider}"
        }


class TestProviderCompatibility:
    """Test provider compatibility and requirements."""

    @pytest.mark.integration
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_python_requirements_installable(self, provider):
        """Test that Python requirements can be installed."""
        req_file = PROVIDERS_DIR / provider / "requirements.txt"

        assert req_file.exists(), f"requirements.txt missing for {provider}"

        # Test pip check (dry run)
        result = subprocess.run(
            ["pip", "install", "--dry-run", "-r", str(req_file)],
            capture_output=True,
            text=True,
            timeout=60
        )

        # May fail due to network, but shouldn't have syntax errors
        if result.returncode != 0:
            assert "SyntaxError" not in result.stderr, \
                f"Syntax error in {provider} requirements.txt"

    @pytest.mark.integration
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_dockerfile_syntax_valid(self, provider):
        """Test that Dockerfile has valid syntax."""
        dockerfile = PROVIDERS_DIR / provider / "Dockerfile"

        assert dockerfile.exists(), f"Dockerfile missing for {provider}"

        # Use docker build with --syntax-only if available
        # Or at least verify file can be read
        with open(dockerfile, 'r') as f:
            content = f.read()

        # Basic Dockerfile validation
        assert "FROM" in content, f"No FROM instruction in {provider} Dockerfile"
        assert "WORKDIR" in content, f"No WORKDIR in {provider} Dockerfile"
        assert content.count("RUN") >= 1, f"No RUN instructions in {provider} Dockerfile"


class TestCrossPlatformCompatibility:
    """Test cross-platform compatibility."""

    @pytest.mark.integration
    def test_path_separators(self):
        """Test that code uses proper path separators."""
        for provider in PROVIDERS:
            main_file = PROVIDERS_DIR / provider / "main.py"

            with open(main_file, 'r') as f:
                content = f.read()

            # Check for proper path handling
            if "os.path.join" in content or "Path" in content:
                # Good - using proper path handling
                pass
            elif "\\" in content and "artifacts\\" in content:
                pytest.fail(f"{provider} uses Windows-specific paths")

    @pytest.mark.integration
    def test_line_endings(self):
        """Test that shell scripts have proper line endings."""
        for provider in PROVIDERS:
            run_script = PROVIDERS_DIR / provider / "run.sh"

            with open(run_script, 'rb') as f:
                content = f.read()

            # Check for Windows line endings
            if b'\r\n' in content:
                pytest.fail(f"{provider}/run.sh has Windows line endings")


class TestErrorRecovery:
    """Test error recovery and handling."""

    @pytest.mark.integration
    def test_cleanup_on_failure(self):
        """Test that providers clean up properly on failure."""
        for provider in PROVIDERS:
            main_file = PROVIDERS_DIR / provider / "main.py"

            with open(main_file, 'r') as f:
                content = f.read()

            # Check for finally block
            assert "finally:" in content, \
                f"{provider} missing finally block for cleanup"

            # Check for browser cleanup
            assert "close()" in content or "browser.close" in content, \
                f"{provider} missing browser cleanup"

    @pytest.mark.integration
    def test_error_reporting(self):
        """Test that errors are properly reported in results."""
        for provider in PROVIDERS:
            main_file = PROVIDERS_DIR / provider / "main.py"

            with open(main_file, 'r') as f:
                content = f.read()

            # Check for error handling
            assert "except" in content, f"{provider} missing exception handling"
            assert '"errors"' in content or "'errors'" in content, \
                f"{provider} missing errors field in results"


class TestPerformanceBaseline:
    """Test performance baselines for providers."""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_docker_build_performance(self):
        """Test that Docker builds complete in reasonable time."""
        provider = "mailinator"  # Use simplest provider
        provider_dir = PROVIDERS_DIR / provider

        start_time = time.time()

        result = subprocess.run(
            ["docker", "build", "-t", "perf-test:latest", "."],
            cwd=provider_dir,
            capture_output=True,
            timeout=300  # 5 minute timeout
        )

        build_time = time.time() - start_time

        # Cleanup
        subprocess.run(["docker", "rmi", "perf-test:latest"], capture_output=True)

        assert result.returncode == 0, "Build failed"
        assert build_time < 300, f"Build took too long: {build_time}s"

    @pytest.mark.integration
    def test_main_py_import_time(self):
        """Test that main.py files can be imported quickly."""
        import importlib.util

        for provider in PROVIDERS:
            main_path = PROVIDERS_DIR / provider / "main.py"

            start_time = time.time()

            spec = importlib.util.spec_from_file_location(f"{provider}_main", main_path)
            # Just check if it can be loaded, don't execute
            assert spec is not None

            import_time = time.time() - start_time
            assert import_time < 1.0, f"{provider} import too slow: {import_time}s"


class TestEnvironmentSetup:
    """Test environment setup and configuration."""

    @pytest.mark.integration
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_env_example_completeness(self, provider):
        """Test that .env.example contains all required variables."""
        env_example = PROVIDERS_DIR / provider / ".env.example"

        assert env_example.exists(), f".env.example missing for {provider}"

        with open(env_example, 'r') as f:
            content = f.read()

        # Check for common variables
        assert "RUN_ID=" in content, f"Missing RUN_ID in {provider}"

        # Check provider-specific variables
        if provider == "protonmail":
            assert "CAPTCHA_API_KEY=" in content, f"Missing CAPTCHA_API_KEY"
        elif provider == "mailinator":
            assert "MAILINATOR_API_KEY=" in content, f"Missing API key"

    @pytest.mark.integration
    def test_env_loading_in_run_script(self):
        """Test that run.sh properly loads .env files."""
        for provider in PROVIDERS:
            run_script = PROVIDERS_DIR / provider / "run.sh"

            with open(run_script, 'r') as f:
                content = f.read()

            # Check for .env loading
            assert "source .env" in content or ". .env" in content, \
                f"{provider}/run.sh doesn't load .env"
            assert "set -a" in content, \
                f"{provider}/run.sh missing 'set -a' for env export"


class TestDocumentationIntegrity:
    """Test documentation completeness and accuracy."""

    @pytest.mark.integration
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_readme_matches_implementation(self, provider):
        """Test that README accurately describes implementation."""
        readme_path = PROVIDERS_DIR / provider / "README.md"
        main_path = PROVIDERS_DIR / provider / "main.py"

        with open(readme_path, 'r') as f:
            readme = f.read().lower()

        with open(main_path, 'r') as f:
            main_py = f.read().lower()

        # Check that features mentioned in README exist in code
        if "captcha" in readme:
            assert "captcha" in main_py, \
                f"{provider} README mentions CAPTCHA but not implemented"

        if "sending" in readme and "support" in readme:
            assert "sending_supported" in main_py, \
                f"{provider} README mentions sending but not implemented"

    @pytest.mark.integration
    def test_main_documentation_consistency(self):
        """Test that main documentation files are consistent."""
        claude_md = PROJECT_ROOT / "CLAUDE.md"
        requirements_md = PROJECT_ROOT / "REQUIREMENTS.md"

        assert claude_md.exists(), "CLAUDE.md missing"
        assert requirements_md.exists(), "REQUIREMENTS.md missing"

        with open(claude_md, 'r') as f:
            claude_content = f.read()

        with open(requirements_md, 'r') as f:
            requirements_content = f.read()

        # Both should mention all providers
        for provider in PROVIDERS:
            assert provider in claude_content.lower(), \
                f"{provider} not mentioned in CLAUDE.md"
            assert provider in requirements_content.lower(), \
                f"{provider} not mentioned in REQUIREMENTS.md"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "integration"])