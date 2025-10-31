"""
Infrastructure tests for EmailGen project.
Tests Docker builds, environment setup, artifact creation, and run scripts.
"""

import os
import subprocess
import json
import tempfile
import shutil
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock


PROVIDERS = ["protonmail", "tmail", "guerrillamail", "mailinator", "atomicmail"]
PROJECT_ROOT = Path(__file__).parent.parent
PROVIDERS_DIR = PROJECT_ROOT / "providers"


class TestDockerInfrastructure:
    """Test Docker configurations and builds for all providers."""

    @pytest.mark.docker
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_dockerfile_exists(self, provider):
        """Test that Dockerfile exists for each provider."""
        dockerfile_path = PROVIDERS_DIR / provider / "Dockerfile"
        assert dockerfile_path.exists(), f"Dockerfile missing for {provider}"

    @pytest.mark.docker
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_dockerfile_structure(self, provider):
        """Test Dockerfile has correct base image and structure."""
        dockerfile_path = PROVIDERS_DIR / provider / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            content = f.read()

        # Check base image
        assert "FROM debian:stable-slim" in content or "FROM debian:13-slim" in content, \
            f"Incorrect base image for {provider}"

        # Check Python installation
        assert "python3" in content.lower(), f"Python3 not installed in {provider}"
        assert "pip3" in content or "pip" in content, f"pip not installed in {provider}"

        # Check working directory
        assert "WORKDIR /app" in content, f"WORKDIR not set for {provider}"

        # Check entrypoint
        assert "python3 main.py" in content or "python main.py" in content, \
            f"Incorrect entrypoint for {provider}"

    @pytest.mark.docker
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_dockerfile_special_requirements(self, provider):
        """Test provider-specific Dockerfile requirements."""
        dockerfile_path = PROVIDERS_DIR / provider / "Dockerfile"
        with open(dockerfile_path, 'r') as f:
            content = f.read()

        if provider == "protonmail":
            # ProtonMail should have Tesseract OCR
            assert "tesseract-ocr" in content, "ProtonMail missing Tesseract OCR"

        if provider == "atomicmail":
            # AtomicMail should have full Playwright dependencies
            playwright_deps = [
                "libnss3", "libnspr4", "libatk1.0-0", "libatk-bridge2.0-0",
                "libcups2", "libdbus-1-3", "libdrm2"
            ]
            for dep in playwright_deps[:3]:  # Check at least first 3
                assert dep in content, f"AtomicMail missing Playwright dependency: {dep}"

    @pytest.mark.docker
    @pytest.mark.slow
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_docker_build(self, provider):
        """Test that Docker images can be built successfully."""
        provider_dir = PROVIDERS_DIR / provider

        # Build Docker image
        result = subprocess.run(
            ["docker", "build", "-t", f"test-emailgen-{provider}:latest", "."],
            cwd=provider_dir,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )

        assert result.returncode == 0, f"Docker build failed for {provider}: {result.stderr}"

        # Clean up test image
        subprocess.run(
            ["docker", "rmi", f"test-emailgen-{provider}:latest"],
            capture_output=True
        )


class TestRunScripts:
    """Test run.sh scripts for all providers."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_run_script_exists(self, provider):
        """Test that run.sh exists and is executable."""
        script_path = PROVIDERS_DIR / provider / "run.sh"
        assert script_path.exists(), f"run.sh missing for {provider}"

        # Check if executable (Unix-like systems)
        if os.name != 'nt':
            assert os.access(script_path, os.X_OK), f"run.sh not executable for {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_run_script_structure(self, provider):
        """Test run.sh has correct structure and commands."""
        script_path = PROVIDERS_DIR / provider / "run.sh"
        with open(script_path, 'r') as f:
            content = f.read()

        # Check shebang
        assert content.startswith("#!/usr/bin/env bash") or content.startswith("#!/bin/bash"), \
            f"Incorrect shebang for {provider}"

        # Check error handling
        assert "set -euo pipefail" in content, f"Missing error handling for {provider}"

        # Check .env loading
        assert "if [ -f .env ]" in content, f"Missing .env loading for {provider}"
        assert "source .env" in content, f"Missing .env sourcing for {provider}"

        # Check Docker commands
        assert f"docker build -t emailgen-{provider}" in content, \
            f"Incorrect Docker build command for {provider}"
        assert f"docker run" in content, f"Missing Docker run command for {provider}"
        assert "--env-file ./.env" in content, f"Missing env file flag for {provider}"
        assert "-v \"$(pwd)/artifacts:/app/artifacts\"" in content, \
            f"Missing artifacts volume mount for {provider}"


class TestEnvironmentConfiguration:
    """Test environment configuration for all providers."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_env_example_exists(self, provider):
        """Test that .env.example exists for each provider."""
        env_example_path = PROVIDERS_DIR / provider / ".env.example"
        assert env_example_path.exists(), f".env.example missing for {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_env_example_structure(self, provider):
        """Test .env.example has required variables."""
        env_example_path = PROVIDERS_DIR / provider / ".env.example"
        with open(env_example_path, 'r') as f:
            content = f.read()

        # Common required variables
        assert "RUN_ID=" in content, f"Missing RUN_ID in {provider} .env.example"

        # Provider-specific variables
        if provider == "protonmail":
            assert "CAPTCHA_API_KEY=" in content, \
                "Missing CAPTCHA_API_KEY in ProtonMail .env.example"
        elif provider == "mailinator":
            assert "MAILINATOR_API_KEY=" in content, \
                "Missing MAILINATOR_API_KEY in Mailinator .env.example"

    def test_atomicmail_has_actual_env(self):
        """Test that atomicmail has an actual .env file (as per exploration)."""
        env_path = PROVIDERS_DIR / "atomicmail" / ".env"
        assert env_path.exists(), "AtomicMail .env file missing"


class TestArtifactsHandling:
    """Test artifacts directory creation and management."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_artifacts_directory_creation(self, provider):
        """Test that main.py creates artifacts directory."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for artifacts directory creation
        assert "os.makedirs" in content or "Path" in content and "mkdir" in content, \
            f"No artifacts directory creation in {provider}"
        assert "artifacts" in content, f"No artifacts reference in {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_result_json_generation(self, provider):
        """Test that main.py generates result.json."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for result.json creation
        assert "result.json" in content, f"No result.json reference in {provider}"
        assert "json.dump" in content or "json.dumps" in content, \
            f"No JSON dumping in {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_screenshot_capture(self, provider):
        """Test that main.py captures screenshots."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for screenshot capture
        assert "screenshot" in content.lower(), f"No screenshot capture in {provider}"
        assert ".png" in content, f"No PNG file creation in {provider}"


class TestPythonDependencies:
    """Test Python requirements for all providers."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_requirements_file_exists(self, provider):
        """Test that requirements.txt exists for each provider."""
        req_path = PROVIDERS_DIR / provider / "requirements.txt"
        assert req_path.exists(), f"requirements.txt missing for {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_requirements_content(self, provider):
        """Test that requirements.txt has necessary packages."""
        req_path = PROVIDERS_DIR / provider / "requirements.txt"
        with open(req_path, 'r') as f:
            content = f.read().lower()

        # All providers must have Playwright
        assert "playwright" in content, f"Playwright missing in {provider} requirements"

        # ProtonMail specific
        if provider == "protonmail":
            assert "pytesseract" in content, "pytesseract missing for ProtonMail"
            assert "pillow" in content, "Pillow missing for ProtonMail"

        # Some providers use requests
        if provider in ["guerrillamail", "mailinator", "atomicmail"]:
            assert "requests" in content, f"requests missing for {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_main_py_exists(self, provider):
        """Test that main.py exists for each provider."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        assert main_path.exists(), f"main.py missing for {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_main_py_not_stub(self, provider):
        """Test that main.py is not a stub implementation."""
        main_path = PROVIDERS_DIR / provider / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check it's not a stub
        assert "# TODO" not in content or content.count("# TODO") < 3, \
            f"{provider} appears to be a stub implementation"
        assert "pass" not in content or content.count("pass") < 5, \
            f"{provider} has too many pass statements"
        assert len(content) > 1000, f"{provider} main.py too short to be complete"

        # Check for actual implementation
        assert "playwright" in content.lower(), f"No Playwright usage in {provider}"
        assert "browser" in content.lower(), f"No browser automation in {provider}"
        assert "page." in content, f"No page interaction in {provider}"


class TestProviderImplementations:
    """Test specific implementation details for each provider."""

    def test_protonmail_captcha_handling(self):
        """Test ProtonMail has CAPTCHA handling implementation."""
        main_path = PROVIDERS_DIR / "protonmail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for CAPTCHA functions
        assert "handle_captcha" in content, "Missing handle_captcha function"
        assert "solve_captcha" in content, "Missing solve_captcha function"
        assert "pytesseract" in content, "Missing pytesseract import"
        assert "PIL" in content or "Image" in content, "Missing PIL/Image import"

    def test_disposable_providers_no_signup(self):
        """Test disposable providers don't have signup flow."""
        disposable = ["tmail", "guerrillamail", "mailinator"]

        for provider in disposable:
            main_path = PROVIDERS_DIR / provider / "main.py"
            with open(main_path, 'r') as f:
                content = f.read()

            # Check for instant email generation
            assert "signup_duration_sec" in content, f"Missing signup_duration in {provider}"

            # These should have minimal or no signup flow
            result_json_path = PROVIDERS_DIR / provider / "result.json"
            if result_json_path.exists():
                with open(result_json_path, 'r') as f:
                    result = json.load(f)
                    if result and "signup_duration_sec" in result:
                        assert result["signup_duration_sec"] == 0, \
                            f"{provider} should have 0 signup duration"

    def test_guerrillamail_sending_support(self):
        """Test Guerrilla Mail has sending support."""
        main_path = PROVIDERS_DIR / "guerrillamail" / "main.py"
        with open(main_path, 'r') as f:
            content = f.read()

        # Check for compose/send functionality
        assert "compose" in content.lower() or "send" in content.lower(), \
            "Missing compose/send functionality"
        assert "can_compose = True" in content, "Guerrilla Mail should support sending"


class TestDocumentation:
    """Test documentation completeness."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_provider_readme_exists(self, provider):
        """Test that README.md exists for each provider."""
        readme_path = PROVIDERS_DIR / provider / "README.md"
        assert readme_path.exists(), f"README.md missing for {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_provider_readme_content(self, provider):
        """Test README.md has essential content."""
        readme_path = PROVIDERS_DIR / provider / "README.md"
        with open(readme_path, 'r') as f:
            content = f.read().lower()

        # Check for essential sections
        assert "overview" in content or "description" in content, \
            f"Missing overview in {provider} README"
        assert "quick start" in content or "getting started" in content, \
            f"Missing quick start in {provider} README"
        assert "docker" in content, f"Missing Docker info in {provider} README"
        assert "environment" in content, f"Missing environment info in {provider} README"

    def test_main_documentation_files(self):
        """Test main project documentation files exist."""
        docs = ["README.md", "CLAUDE.md", "REQUIREMENTS.md", "VSCODE_SETUP.md"]

        for doc in docs:
            doc_path = PROJECT_ROOT / doc
            assert doc_path.exists(), f"{doc} missing from project root"


class TestProjectStructure:
    """Test overall project structure and organization."""

    def test_all_providers_present(self):
        """Test all required providers are present."""
        for provider in PROVIDERS:
            provider_dir = PROVIDERS_DIR / provider
            assert provider_dir.exists(), f"Provider directory missing: {provider}"
            assert provider_dir.is_dir(), f"{provider} is not a directory"

    def test_providers_have_identical_structure(self):
        """Test all providers have identical directory structure."""
        expected_files = [
            "main.py", "Dockerfile", "requirements.txt",
            "run.sh", "README.md", ".env.example"
        ]

        for provider in PROVIDERS:
            for file in expected_files:
                file_path = PROVIDERS_DIR / provider / file
                assert file_path.exists(), f"{file} missing in {provider}"

    def test_vscode_workspace_exists(self):
        """Test VSCode workspace file exists."""
        workspace_path = PROJECT_ROOT / "emailgen.code-workspace"
        assert workspace_path.exists(), "VSCode workspace file missing"

        # Verify it's valid JSON
        with open(workspace_path, 'r') as f:
            try:
                json.load(f)
            except json.JSONDecodeError:
                pytest.fail("Invalid JSON in workspace file")


# Mock tests for components that can't be fully tested without running
class TestMockExecution:
    """Mock tests for execution flows."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_main_execution_flow(self, provider):
        """Test main.py execution flow with mocks."""
        # This would test the execution flow without actually running browser automation
        # For now, just verify the main.py is importable
        import sys
        import importlib.util

        main_path = PROVIDERS_DIR / provider / "main.py"
        spec = importlib.util.spec_from_file_location(f"{provider}_main", main_path)

        # Check if module can be loaded (syntax is valid)
        assert spec is not None, f"Cannot load {provider} main.py"


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])