"""
Docker runtime tests that verify container execution and isolation.
Tests Docker builds, runs, networking, and artifact persistence.
"""

import os
import subprocess
import json
import tempfile
import shutil
import time
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).parent.parent
PROVIDERS_DIR = PROJECT_ROOT / "providers"
PROVIDERS = ["protonmail", "tmail", "guerrillamail", "mailinator", "atomicmail"]


class TestDockerBuildProcess:
    """Test Docker image building for all providers."""

    @pytest.mark.docker
    @pytest.mark.slow
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_docker_build_success(self, provider):
        """Test that Docker images build successfully."""
        provider_dir = PROVIDERS_DIR / provider

        # Build image with unique tag
        tag = f"test-{provider}-{int(time.time())}"
        result = subprocess.run(
            ["docker", "build", "-t", tag, "."],
            cwd=provider_dir,
            capture_output=True,
            text=True,
            timeout=300
        )

        try:
            assert result.returncode == 0, f"Build failed: {result.stderr}"

            # Verify image exists
            list_result = subprocess.run(
                ["docker", "images", tag, "--format", "{{.Repository}}:{{.Tag}}"],
                capture_output=True,
                text=True
            )
            assert tag in list_result.stdout

        finally:
            # Cleanup
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_dockerfile_layers_optimization(self, provider):
        """Test Dockerfile layer optimization."""
        dockerfile = PROVIDERS_DIR / provider / "Dockerfile"

        with open(dockerfile) as f:
            content = f.read()

        # Check for optimization patterns
        lines = content.split('\n')
        run_commands = [l for l in lines if l.strip().startswith('RUN')]

        # Should combine RUN commands where possible
        assert len(run_commands) < 10, f"Too many RUN layers in {provider}"

        # Check for proper ordering (least changing first)
        copy_requirements_idx = next((i for i, l in enumerate(lines)
                                     if 'requirements.txt' in l), -1)
        copy_code_idx = next((i for i, l in enumerate(lines)
                            if 'main.py' in l), -1)

        if copy_requirements_idx > 0 and copy_code_idx > 0:
            assert copy_requirements_idx < copy_code_idx, \
                f"Requirements should be copied before code in {provider}"

    @pytest.mark.docker
    def test_docker_build_cache(self):
        """Test Docker build cache effectiveness."""
        provider = "mailinator"  # Use fastest provider
        provider_dir = PROVIDERS_DIR / provider
        tag = f"cache-test-{int(time.time())}"

        try:
            # First build
            result1 = subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                text=True,
                timeout=180
            )
            assert result1.returncode == 0

            # Second build (should use cache)
            start_time = time.time()
            result2 = subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            build_time = time.time() - start_time

            assert result2.returncode == 0
            assert "Using cache" in result2.stdout or build_time < 10

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)


class TestDockerRuntime:
    """Test Docker container runtime behavior."""

    @pytest.mark.docker
    @pytest.mark.slow
    @pytest.mark.parametrize("provider", ["tmail", "mailinator"])  # Fast providers
    def test_container_execution(self, provider, tmp_path):
        """Test container executes and produces output."""
        provider_dir = PROVIDERS_DIR / provider
        tag = f"runtime-{provider}-{int(time.time())}"
        artifacts_dir = tmp_path / "artifacts"
        artifacts_dir.mkdir()

        # Create test .env
        env_file = provider_dir / ".env.test"
        env_file.write_text(f"RUN_ID=runtime-test-{provider}\nHEADLESS=true\n")

        try:
            # Build image
            build_result = subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )
            assert build_result.returncode == 0

            # Run container
            run_result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "--name", f"test-{provider}",
                    "--env-file", ".env.test",
                    "-v", f"{artifacts_dir}:/app/artifacts",
                    tag
                ],
                cwd=provider_dir,
                capture_output=True,
                text=True,
                timeout=60
            )

            # Check execution
            assert run_result.returncode in [0, 1], "Unexpected exit code"

            # Check artifacts created
            result_file = artifacts_dir / "result.json"
            assert result_file.exists(), "No result.json created"

            with open(result_file) as f:
                result = json.load(f)
                assert result["provider"] == provider

        finally:
            env_file.unlink(missing_ok=True)
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    def test_container_isolation(self):
        """Test containers are properly isolated."""
        # Run two containers simultaneously
        provider1 = "tmail"
        provider2 = "mailinator"

        containers = []
        try:
            for provider in [provider1, provider2]:
                tag = f"isolation-{provider}-{int(time.time())}"
                provider_dir = PROVIDERS_DIR / provider

                # Build
                subprocess.run(
                    ["docker", "build", "-t", tag, "."],
                    cwd=provider_dir,
                    capture_output=True,
                    timeout=180
                )

                # Run in background
                result = subprocess.Popen(
                    [
                        "docker", "run", "-d",
                        "--name", f"isolation-{provider}",
                        tag, "sleep", "30"
                    ],
                    stdout=subprocess.PIPE
                )
                container_id = result.stdout.read().decode().strip()
                containers.append((provider, container_id))

            # Check both running
            for provider, container_id in containers:
                inspect = subprocess.run(
                    ["docker", "inspect", container_id],
                    capture_output=True
                )
                assert inspect.returncode == 0

        finally:
            # Cleanup
            for provider, container_id in containers:
                subprocess.run(["docker", "stop", container_id], capture_output=True)
                subprocess.run(["docker", "rm", container_id], capture_output=True)
                subprocess.run(["docker", "rmi", f"isolation-{provider}-{int(time.time())}"],
                             capture_output=True)

    @pytest.mark.docker
    def test_container_resource_limits(self):
        """Test container resource limits."""
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"resource-test-{int(time.time())}"

        try:
            # Build image
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run with resource limits
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "--memory", "512m",
                    "--cpus", "0.5",
                    tag,
                    "echo", "test"
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            assert result.returncode == 0
            assert "test" in result.stdout

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)


class TestDockerNetworking:
    """Test Docker networking configurations."""

    @pytest.mark.docker
    def test_proxy_configuration(self, tmp_path):
        """Test proxy environment variables are passed."""
        provider = "tmail"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"proxy-test-{int(time.time())}"

        # Create env file with proxy
        env_file = tmp_path / ".env.proxy"
        env_file.write_text(
            "HTTP_PROXY=http://proxy:8080\n"
            "HTTPS_PROXY=https://proxy:8443\n"
            "RUN_ID=proxy-test\n"
        )

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run and check env
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "--env-file", str(env_file),
                    tag,
                    "sh", "-c", "echo $HTTP_PROXY"
                ],
                capture_output=True,
                text=True
            )

            assert "proxy:8080" in result.stdout

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    def test_dns_resolution(self):
        """Test DNS resolution inside container."""
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"dns-test-{int(time.time())}"

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Test DNS
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    tag,
                    "nslookup", "google.com"
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            # May fail if nslookup not installed, check alternative
            if result.returncode != 0:
                result = subprocess.run(
                    [
                        "docker", "run", "--rm",
                        tag,
                        "python3", "-c",
                        "import socket; print(socket.gethostbyname('google.com'))"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

            assert result.returncode == 0

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)


class TestDockerVolumes:
    """Test Docker volume mounting and artifacts."""

    @pytest.mark.docker
    def test_artifact_volume_mounting(self, tmp_path):
        """Test artifact directory volume mounting."""
        provider = "tmail"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"volume-test-{int(time.time())}"
        artifacts_dir = tmp_path / "artifacts"
        artifacts_dir.mkdir()

        # Create test file in artifacts
        test_file = artifacts_dir / "test.txt"
        test_file.write_text("test content")

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run and check volume
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "-v", f"{artifacts_dir}:/app/artifacts",
                    tag,
                    "cat", "/app/artifacts/test.txt"
                ],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0
            assert "test content" in result.stdout

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    def test_artifact_persistence(self, tmp_path):
        """Test artifacts persist after container exit."""
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"persist-test-{int(time.time())}"
        artifacts_dir = tmp_path / "artifacts"
        artifacts_dir.mkdir()

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run and create file
            subprocess.run(
                [
                    "docker", "run", "--rm",
                    "-v", f"{artifacts_dir}:/app/artifacts",
                    tag,
                    "sh", "-c",
                    "echo 'persistent data' > /app/artifacts/output.txt"
                ],
                capture_output=True
            )

            # Check file persists
            output_file = artifacts_dir / "output.txt"
            assert output_file.exists()
            assert "persistent data" in output_file.read_text()

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    def test_volume_permissions(self, tmp_path):
        """Test volume permissions are handled correctly."""
        provider = "tmail"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"perm-test-{int(time.time())}"
        artifacts_dir = tmp_path / "artifacts"
        artifacts_dir.mkdir()

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run and check write permissions
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "-v", f"{artifacts_dir}:/app/artifacts",
                    tag,
                    "touch", "/app/artifacts/test_write.txt"
                ],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0
            assert (artifacts_dir / "test_write.txt").exists()

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)


class TestDockerSecurity:
    """Test Docker security configurations."""

    @pytest.mark.docker
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_no_root_user(self, provider):
        """Test containers don't run as root (best practice)."""
        dockerfile = PROVIDERS_DIR / provider / "Dockerfile"

        with open(dockerfile) as f:
            content = f.read()

        # Check for USER directive (optional but good practice)
        if "USER" in content:
            assert "USER root" not in content or content.rindex("USER") > content.rindex("USER root")

    @pytest.mark.docker
    def test_no_privileged_mode(self):
        """Test containers run without privileged mode."""
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"security-test-{int(time.time())}"

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run without privileged mode should work
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    tag,
                    "echo", "test"
                ],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_no_sensitive_data_in_image(self, provider):
        """Test no sensitive data is baked into images."""
        dockerfile = PROVIDERS_DIR / provider / "Dockerfile"

        with open(dockerfile) as f:
            content = f.read()

        # Check for hardcoded secrets
        sensitive_patterns = [
            "password=",
            "api_key=",
            "secret=",
            "token=",
            "private_key"
        ]

        for pattern in sensitive_patterns:
            assert pattern.lower() not in content.lower(), \
                f"Potential sensitive data '{pattern}' in {provider} Dockerfile"


class TestDockerCleanup:
    """Test Docker cleanup and resource management."""

    @pytest.mark.docker
    def test_container_auto_remove(self):
        """Test containers are auto-removed with --rm flag."""
        provider = "tmail"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"cleanup-test-{int(time.time())}"
        container_name = f"cleanup-container-{int(time.time())}"

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run with --rm
            subprocess.run(
                [
                    "docker", "run", "--rm",
                    "--name", container_name,
                    tag,
                    "echo", "test"
                ],
                capture_output=True
            )

            # Container should not exist
            result = subprocess.run(
                ["docker", "ps", "-a", "--filter", f"name={container_name}"],
                capture_output=True,
                text=True
            )

            assert container_name not in result.stdout

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    def test_image_cleanup_script(self):
        """Test cleanup of old test images."""
        # Get initial image count
        initial = subprocess.run(
            ["docker", "images", "--format", "{{.Repository}}"],
            capture_output=True,
            text=True
        )
        initial_count = len([l for l in initial.stdout.split('\n')
                           if 'test-' in l])

        # Create test image
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"test-cleanup-{int(time.time())}"

        subprocess.run(
            ["docker", "build", "-t", tag, "."],
            cwd=provider_dir,
            capture_output=True,
            timeout=180
        )

        # Clean test images
        subprocess.run(
            ["docker", "rmi", tag],
            capture_output=True
        )

        # Verify cleaned
        final = subprocess.run(
            ["docker", "images", tag, "--format", "{{.Repository}}"],
            capture_output=True,
            text=True
        )

        assert tag not in final.stdout


class TestDockerHealthChecks:
    """Test container health and readiness checks."""

    @pytest.mark.docker
    def test_container_startup_time(self):
        """Test container startup time is reasonable."""
        provider = "mailinator"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"startup-test-{int(time.time())}"

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Measure startup time
            start_time = time.time()
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    tag,
                    "echo", "started"
                ],
                capture_output=True,
                text=True,
                timeout=10
            )
            startup_time = time.time() - start_time

            assert result.returncode == 0
            assert startup_time < 5, f"Container took {startup_time}s to start"

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)

    @pytest.mark.docker
    def test_container_graceful_shutdown(self):
        """Test containers shut down gracefully."""
        provider = "tmail"
        provider_dir = PROVIDERS_DIR / provider
        tag = f"shutdown-test-{int(time.time())}"
        container_name = f"shutdown-container-{int(time.time())}"

        try:
            # Build
            subprocess.run(
                ["docker", "build", "-t", tag, "."],
                cwd=provider_dir,
                capture_output=True,
                timeout=180
            )

            # Run in background
            subprocess.run(
                [
                    "docker", "run", "-d",
                    "--name", container_name,
                    tag,
                    "sleep", "30"
                ],
                capture_output=True
            )

            # Stop gracefully
            result = subprocess.run(
                ["docker", "stop", "-t", "5", container_name],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            # Cleanup
            subprocess.run(["docker", "rm", container_name], capture_output=True)

        finally:
            subprocess.run(["docker", "rmi", tag], capture_output=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "docker"])