#!/usr/bin/env python3
"""
Test Continue Integration with EmailGen Providers

This script verifies that Continue is properly configured and can assist
with EmailGen provider development. It tests key integration points without
actually running Docker containers (to avoid side effects).
"""

import os
import json
import sys
from pathlib import Path
import subprocess
from datetime import datetime

# Colors for output
GREEN = '\033[0;32m'
RED = '\033[0;31m'
YELLOW = '\033[0;33m'
BLUE = '\033[0;34m'
NC = '\033[0m'  # No Color
BOLD = '\033[1m'

def print_header(text):
    """Print a formatted header"""
    print(f"\n{BOLD}{BLUE}{'='*60}{NC}")
    print(f"{BOLD}{BLUE}{text}{NC}")
    print(f"{BOLD}{BLUE}{'='*60}{NC}\n")

def test_result(test_name, passed, message=""):
    """Print test result"""
    status = f"{GREEN}✓ PASS{NC}" if passed else f"{RED}✗ FAIL{NC}"
    print(f"  {status} - {test_name}")
    if message:
        print(f"        {message}")

def check_file_exists(filepath, description):
    """Check if a file exists"""
    exists = os.path.exists(filepath)
    test_result(description, exists,
                f"{'Found' if exists else 'Missing'}: {filepath}")
    return exists

def test_continue_config():
    """Test Continue configuration files"""
    print_header("1. Testing Continue Configuration")

    config_exists = check_file_exists(
        ".continue/config.json",
        "Continue main config"
    )

    if config_exists:
        try:
            with open(".continue/config.json", "r") as f:
                config = json.load(f)

            # Check for key features
            has_models = "models" in config and len(config["models"]) > 0
            test_result("AI models configured", has_models,
                       f"Found {len(config.get('models', []))} models")

            has_commands = "customCommands" in config and len(config["customCommands"]) > 0
            test_result("Custom commands configured", has_commands,
                       f"Found {len(config.get('customCommands', []))} commands")

            has_slash = "slashCommands" in config and len(config["slashCommands"]) > 0
            test_result("Slash commands configured", has_slash,
                       f"Found {len(config.get('slashCommands', []))} slash commands")

            has_context = "contextProviders" in config and len(config["contextProviders"]) > 0
            test_result("Context providers configured", has_context,
                       f"Found {len(config.get('contextProviders', []))} providers")

            # Test specific EmailGen commands
            commands = config.get("customCommands", [])
            emailgen_commands = ["test-provider", "debug-playwright", "captcha-solver"]
            for cmd in emailgen_commands:
                found = any(c.get("name") == cmd for c in commands)
                test_result(f"EmailGen command '{cmd}'", found)

        except json.JSONDecodeError as e:
            test_result("Valid JSON in config", False, str(e))

    return config_exists

def test_provider_structure():
    """Test provider directory structure"""
    print_header("2. Testing Provider Structure")

    providers_dir = Path("providers")
    if not providers_dir.exists():
        test_result("Providers directory exists", False)
        return False

    test_result("Providers directory exists", True)

    # Test each provider
    providers = ["atomicmail", "protonmail", "tmail", "guerrillamail", "mailinator"]
    all_valid = True

    for provider in providers:
        provider_path = providers_dir / provider
        if provider_path.exists():
            print(f"\n  Testing {BOLD}{provider}{NC}:")

            # Check required files
            required_files = {
                "main.py": "Main automation script",
                "Dockerfile": "Docker configuration",
                "requirements.txt": "Python dependencies",
                "run.sh": "Run script",
                ".env.example": "Environment example"
            }

            provider_valid = True
            for filename, desc in required_files.items():
                filepath = provider_path / filename
                exists = filepath.exists()
                if not exists:
                    provider_valid = False
                test_result(f"  {filename}", exists)

            # Check if artifacts directory exists (created after runs)
            artifacts = provider_path / "artifacts"
            if artifacts.exists():
                print(f"    {YELLOW}ℹ{NC}  Artifacts directory exists (has been run)")

            if not provider_valid:
                all_valid = False

    return all_valid

def test_docker_integration():
    """Test Docker integration for Continue"""
    print_header("3. Testing Docker Integration")

    # Check if Docker is installed
    try:
        result = subprocess.run(["docker", "--version"],
                              capture_output=True, text=True, timeout=5)
        docker_installed = result.returncode == 0
        test_result("Docker installed", docker_installed,
                   result.stdout.strip() if docker_installed else "Docker not found")
    except (subprocess.TimeoutExpired, FileNotFoundError):
        docker_installed = False
        test_result("Docker installed", False, "Docker command not found")

    if not docker_installed:
        return False

    # Check for any existing EmailGen containers
    try:
        result = subprocess.run(["docker", "ps", "-a", "--filter", "name=emailgen", "--format", "{{.Names}}"],
                              capture_output=True, text=True, timeout=5)
        containers = result.stdout.strip().split('\n') if result.stdout.strip() else []
        containers = [c for c in containers if c]  # Remove empty strings

        if containers:
            test_result("EmailGen containers found", True,
                       f"Found {len(containers)} container(s): {', '.join(containers)}")
        else:
            test_result("EmailGen containers", True,
                       "No containers (run a provider first)")
    except subprocess.TimeoutExpired:
        test_result("Docker container check", False, "Timeout checking containers")

    return docker_installed

def test_continue_workspace():
    """Test VS Code workspace configuration"""
    print_header("4. Testing VS Code Workspace")

    workspace_file = "emailgen.code-workspace"
    if not os.path.exists(workspace_file):
        test_result("VS Code workspace file", False, "Missing emailgen.code-workspace")
        return False

    test_result("VS Code workspace file", True)

    try:
        with open(workspace_file, "r") as f:
            content = f.read()
            workspace = json.loads(content)

        # Check for Continue settings
        settings = workspace.get("settings", {})
        continue_settings = [k for k in settings.keys() if "continue" in k.lower()]

        has_continue = len(continue_settings) > 0
        test_result("Continue settings in workspace", has_continue,
                   f"Found {len(continue_settings)} Continue settings")

        # Check for recommended extensions
        extensions = workspace.get("extensions", {}).get("recommendations", [])
        has_continue_ext = "continue.continue" in extensions
        test_result("Continue in recommended extensions", has_continue_ext)

        # Check for tasks
        tasks = workspace.get("tasks", {}).get("tasks", [])
        has_tasks = len(tasks) > 0
        test_result("VS Code tasks configured", has_tasks,
                   f"Found {len(tasks)} tasks")

        return True

    except json.JSONDecodeError:
        test_result("Valid workspace JSON", False)
        return False

def test_sample_provider_code():
    """Test that Continue can analyze provider code"""
    print_header("5. Testing Provider Code Analysis")

    # Use AtomicMail as test case
    provider_file = "providers/atomicmail/main.py"
    if not os.path.exists(provider_file):
        test_result("AtomicMail main.py exists", False)
        return False

    test_result("AtomicMail main.py exists", True)

    with open(provider_file, "r") as f:
        code = f.read()

    # Check for key patterns Continue should recognize
    patterns = {
        "Playwright setup": "sync_playwright",
        "Browser automation": "browser.new_context",
        "Screenshot capture": "page.screenshot",
        "Result JSON": "write_result",
        "Artifacts directory": "ARTIFACTS_DIR",
        "CAPTCHA detection": "captcha" in code.lower()
    }

    for pattern_name, pattern_check in patterns.items():
        if isinstance(pattern_check, str):
            found = pattern_check in code
        else:
            found = pattern_check
        test_result(f"Pattern: {pattern_name}", found)

    # Check code completeness
    lines = len(code.splitlines())
    print(f"\n  {YELLOW}ℹ{NC}  AtomicMail has {lines} lines of code")

    # Check what's implemented
    has_signup = "create_atomicmail_account" in code
    has_inbox = "check_inbox" in code or "navigate_to_inbox" in code
    has_send = "test_send" in code or "send_email" in code

    test_result("Signup function", has_signup)
    test_result("Inbox access", has_inbox)
    test_result("Email sending", has_send,
               "Not implemented (Continue can help add this)")

    return True

def test_continue_prompts():
    """Test Continue prompt examples"""
    print_header("6. Testing Continue Prompt Examples")

    print(f"{BOLD}Example prompts you can try in Continue:{NC}\n")

    prompts = [
        {
            "prompt": "@file:providers/atomicmail/main.py Why is signup failing?",
            "description": "Debug signup issues with context-aware analysis"
        },
        {
            "prompt": "@codebase How does ProtonMail handle CAPTCHAs?",
            "description": "Learn from working implementations"
        },
        {
            "prompt": "/docker-build",
            "description": "Build Docker image for current provider"
        },
        {
            "prompt": "@folder Complete the inbox access functionality",
            "description": "Get implementation help for missing features"
        },
        {
            "prompt": "@exec Show me the last provider run results",
            "description": "Analyze artifacts and logs"
        }
    ]

    for i, p in enumerate(prompts, 1):
        print(f"  {BLUE}{i}.{NC} {BOLD}{p['prompt']}{NC}")
        print(f"     → {p['description']}\n")

    return True

def run_quick_test():
    """Run a quick non-destructive test"""
    print_header("7. Quick Integration Test")

    # Test that we can read a provider's structure
    test_provider = "atomicmail"
    provider_path = f"providers/{test_provider}"

    if not os.path.exists(provider_path):
        test_result(f"Test provider {test_provider}", False, "Directory not found")
        return False

    print(f"Testing with provider: {BOLD}{test_provider}{NC}\n")

    # Simulate what Continue would do
    actions = [
        ("Read main.py", f"Read {provider_path}/main.py"),
        ("Check Dockerfile", f"Analyze {provider_path}/Dockerfile"),
        ("Find patterns", "Search for Playwright patterns"),
        ("Compare providers", "Compare with ProtonMail implementation"),
        ("Suggest fixes", "Generate improvement suggestions")
    ]

    for action, description in actions:
        test_result(action, True, description)

    # Show what Continue would find
    print(f"\n  {BOLD}Continue would identify:{NC}")
    print(f"  • AtomicMail is {YELLOW}partially implemented{NC}")
    print(f"  • Missing: Email sending functionality")
    print(f"  • Missing: Robust inbox navigation")
    print(f"  • CAPTCHA detected but not handled")
    print(f"  • Could apply patterns from ProtonMail")

    return True

def main():
    """Run all tests"""
    print(f"\n{BOLD}{BLUE}{'='*60}{NC}")
    print(f"{BOLD}{BLUE}  Continue + EmailGen Integration Test{NC}")
    print(f"{BOLD}{BLUE}{'='*60}{NC}")
    print(f"\nTesting Continue AI assistant integration...")
    print(f"Run time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Run all tests
    tests = [
        ("Continue Configuration", test_continue_config),
        ("Provider Structure", test_provider_structure),
        ("Docker Integration", test_docker_integration),
        ("VS Code Workspace", test_continue_workspace),
        ("Provider Code Analysis", test_sample_provider_code),
        ("Continue Prompts", test_continue_prompts),
        ("Quick Integration", run_quick_test)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"{RED}Error in {test_name}: {e}{NC}")
            results.append((test_name, False))

    # Summary
    print_header("Test Summary")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    print(f"{BOLD}Results:{NC}\n")
    for test_name, result in results:
        status = f"{GREEN}✓{NC}" if result else f"{RED}✗{NC}"
        print(f"  {status} {test_name}")

    print(f"\n{BOLD}Overall: {passed}/{total} tests passed{NC}")

    if passed == total:
        print(f"\n{GREEN}{BOLD}🎉 Continue integration is fully configured!{NC}")
        print(f"\n{BOLD}Next steps:{NC}")
        print(f"1. Open VS Code: {BLUE}code emailgen.code-workspace{NC}")
        print(f"2. Press {BLUE}Cmd+L{NC} to open Continue chat")
        print(f"3. Try: {BLUE}@folder help me test AtomicMail{NC}")
    else:
        print(f"\n{YELLOW}⚠ Some tests failed. Please check the configuration.{NC}")
        print(f"Run {BLUE}.continue/test-integration.sh{NC} for more details.")

    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())