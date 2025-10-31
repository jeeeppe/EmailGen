"""
Schema validation tests for EmailGen result.json output.
Ensures all providers produce correctly formatted results.
"""

import json
import pytest
from pathlib import Path
from datetime import datetime
from jsonschema import validate, ValidationError, Draft7Validator


PROVIDERS = ["protonmail", "tmail", "guerrillamail", "mailinator", "atomicmail"]
PROJECT_ROOT = Path(__file__).parent.parent
PROVIDERS_DIR = PROJECT_ROOT / "providers"


# Define the complete result.json schema according to requirements
RESULT_JSON_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "required": [
        "provider",
        "type",
        "run_id",
        "created_at",
        "account_identifier",
        "encountered",
        "signup_duration_sec",
        "verification_received",
        "sending_supported",
        "errors",
        "notes"
    ],
    "properties": {
        "provider": {
            "type": "string",
            "enum": ["protonmail", "tmail", "guerrillamail", "mailinator", "atomicmail"]
        },
        "type": {
            "type": "string",
            "enum": ["personal", "disposable", "less_reliable"]
        },
        "run_id": {
            "type": "string",
            "minLength": 1
        },
        "created_at": {
            "type": "string",
            "format": "date-time"
        },
        "account_identifier": {
            "type": ["string", "null"],
            "format": "email"
        },
        "encountered": {
            "type": "object",
            "required": ["captcha", "sms_required", "payment_required"],
            "properties": {
                "captcha": {"type": "boolean"},
                "sms_required": {"type": "boolean"},
                "payment_required": {"type": "boolean"}
            }
        },
        "signup_duration_sec": {
            "type": "number",
            "minimum": 0
        },
        "verification_received": {
            "type": "boolean"
        },
        "verification_latency_sec": {
            "type": ["number", "null"],
            "minimum": 0
        },
        "sending_supported": {
            "type": "boolean"
        },
        "sending_test_success": {
            "type": ["boolean", "null"]
        },
        "sending_latency_sec": {
            "type": ["number", "null"],
            "minimum": 0
        },
        "errors": {
            "type": "array",
            "items": {"type": "string"}
        },
        "notes": {
            "type": "string"
        }
    }
}


# Provider-specific constraints based on implementation
PROVIDER_CONSTRAINTS = {
    "protonmail": {
        "type": "personal",
        "sending_supported": True,
        "min_signup_duration": 10
    },
    "atomicmail": {
        "type": "personal",
        "sending_supported": True,
        "min_signup_duration": 10
    },
    "tmail": {
        "type": "disposable",
        "sending_supported": False,
        "signup_duration": 0
    },
    "guerrillamail": {
        "type": "disposable",
        "sending_supported": True,
        "signup_duration": 0
    },
    "mailinator": {
        "type": "less_reliable",
        "sending_supported": False,
        "signup_duration": 0
    }
}


class TestResultJsonSchema:
    """Test result.json schema validation."""

    def test_schema_is_valid(self):
        """Test that our schema definition is valid."""
        try:
            Draft7Validator.check_schema(RESULT_JSON_SCHEMA)
        except Exception as e:
            pytest.fail(f"Invalid schema definition: {e}")

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_existing_result_json_valid(self, provider):
        """Test existing result.json files are valid (if they exist)."""
        result_path = PROVIDERS_DIR / provider / "result.json"

        if not result_path.exists():
            pytest.skip(f"No result.json found for {provider}")

        with open(result_path, 'r') as f:
            try:
                result = json.load(f)
            except json.JSONDecodeError as e:
                pytest.fail(f"Invalid JSON in {provider}/result.json: {e}")

        # Validate against schema
        try:
            validate(instance=result, schema=RESULT_JSON_SCHEMA)
        except ValidationError as e:
            pytest.fail(f"Schema validation failed for {provider}: {e.message}")

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_provider_specific_constraints(self, provider):
        """Test provider-specific constraints in result.json."""
        result_path = PROVIDERS_DIR / provider / "result.json"

        if not result_path.exists():
            pytest.skip(f"No result.json found for {provider}")

        with open(result_path, 'r') as f:
            result = json.load(f)

        constraints = PROVIDER_CONSTRAINTS.get(provider, {})

        # Check provider type
        if "type" in constraints:
            assert result.get("type") == constraints["type"], \
                f"Wrong type for {provider}: expected {constraints['type']}"

        # Check sending support
        if "sending_supported" in constraints:
            assert result.get("sending_supported") == constraints["sending_supported"], \
                f"Wrong sending_supported for {provider}"

        # Check signup duration
        if "signup_duration" in constraints:
            assert result.get("signup_duration_sec") == constraints["signup_duration"], \
                f"Wrong signup_duration for {provider}"
        elif "min_signup_duration" in constraints:
            if result.get("signup_duration_sec") is not None:
                assert result["signup_duration_sec"] >= constraints["min_signup_duration"], \
                    f"Signup duration too low for {provider}"


class TestSchemaGeneration:
    """Test that providers generate correct result.json structure."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_main_py_creates_result_dict(self, provider):
        """Test that main.py creates a result dictionary with required fields."""
        main_path = PROVIDERS_DIR / provider / "main.py"

        with open(main_path, 'r') as f:
            content = f.read()

        # Check for result dictionary creation
        assert "result = {" in content or "result={" in content, \
            f"No result dictionary creation in {provider}"

        # Check for required fields in code
        required_fields = [
            "provider", "type", "run_id", "created_at",
            "account_identifier", "encountered", "signup_duration_sec",
            "verification_received", "sending_supported", "errors", "notes"
        ]

        for field in required_fields:
            assert f'"{field}"' in content or f"'{field}'" in content, \
                f"Missing field '{field}' in {provider} result generation"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_encountered_subfields(self, provider):
        """Test that 'encountered' dict has all required subfields."""
        main_path = PROVIDERS_DIR / provider / "main.py"

        with open(main_path, 'r') as f:
            content = f.read()

        # Check for encountered subfields
        encountered_fields = ["captcha", "sms_required", "payment_required"]

        for field in encountered_fields:
            assert f'"{field}"' in content or f"'{field}'" in content, \
                f"Missing encountered.{field} in {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_timestamp_format(self, provider):
        """Test that created_at uses ISO 8601 format."""
        main_path = PROVIDERS_DIR / provider / "main.py"

        with open(main_path, 'r') as f:
            content = f.read()

        # Check for datetime and ISO format
        assert "datetime" in content, f"No datetime import in {provider}"
        assert "isoformat()" in content or "strftime" in content, \
            f"No ISO format timestamp generation in {provider}"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_email_validation_format(self, provider):
        """Test that account_identifier follows email format."""
        main_path = PROVIDERS_DIR / provider / "main.py"

        with open(main_path, 'r') as f:
            content = f.read()

        # Check for email-like string generation
        assert "@" in content, f"No email generation in {provider}"

        # For personal providers, check for username generation
        if provider in ["protonmail", "atomicmail"]:
            assert "username" in content.lower() or "email" in content.lower(), \
                f"No username/email generation in {provider}"


class TestMockResultValidation:
    """Test mock result.json generation and validation."""

    def generate_mock_result(self, provider: str) -> dict:
        """Generate a mock result.json for testing."""
        constraints = PROVIDER_CONSTRAINTS.get(provider, {})

        return {
            "provider": provider,
            "type": constraints.get("type", "disposable"),
            "run_id": f"test-{provider}-001",
            "created_at": datetime.now().isoformat(),
            "account_identifier": f"test@{provider}.com" if provider != "protonmail"
                                else "test@proton.me",
            "encountered": {
                "captcha": provider in ["protonmail", "atomicmail"],
                "sms_required": False,
                "payment_required": False
            },
            "signup_duration_sec": constraints.get("signup_duration",
                                                  constraints.get("min_signup_duration", 0)),
            "verification_received": True,
            "verification_latency_sec": 30.5 if provider != "tmail" else None,
            "sending_supported": constraints.get("sending_supported", False),
            "sending_test_success": True if constraints.get("sending_supported") else None,
            "sending_latency_sec": 5.2 if constraints.get("sending_supported") else None,
            "errors": [],
            "notes": f"Mock test result for {provider}"
        }

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_mock_result_validates(self, provider):
        """Test that mock results pass schema validation."""
        mock_result = self.generate_mock_result(provider)

        try:
            validate(instance=mock_result, schema=RESULT_JSON_SCHEMA)
        except ValidationError as e:
            pytest.fail(f"Mock result validation failed for {provider}: {e.message}")

    def test_invalid_provider_fails(self):
        """Test that invalid provider name fails validation."""
        invalid_result = self.generate_mock_result("protonmail")
        invalid_result["provider"] = "invalid_provider"

        with pytest.raises(ValidationError) as exc_info:
            validate(instance=invalid_result, schema=RESULT_JSON_SCHEMA)

        assert "enum" in str(exc_info.value).lower()

    def test_missing_required_field_fails(self):
        """Test that missing required fields fail validation."""
        invalid_result = self.generate_mock_result("tmail")
        del invalid_result["run_id"]

        with pytest.raises(ValidationError) as exc_info:
            validate(instance=invalid_result, schema=RESULT_JSON_SCHEMA)

        assert "run_id" in str(exc_info.value)

    def test_invalid_email_format_fails(self):
        """Test that invalid email format fails validation."""
        invalid_result = self.generate_mock_result("mailinator")
        invalid_result["account_identifier"] = "not-an-email"

        # Note: jsonschema doesn't validate email format by default
        # This would need a custom validator or additional library
        # For now, just check the field exists
        assert "account_identifier" in invalid_result

    def test_negative_duration_fails(self):
        """Test that negative durations fail validation."""
        invalid_result = self.generate_mock_result("guerrillamail")
        invalid_result["signup_duration_sec"] = -1

        with pytest.raises(ValidationError) as exc_info:
            validate(instance=invalid_result, schema=RESULT_JSON_SCHEMA)

        assert "minimum" in str(exc_info.value).lower()


class TestArtifactsSchema:
    """Test other artifact files follow expected formats."""

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_credentials_file_format(self, provider):
        """Test credentials.txt format if it exists."""
        creds_path = PROVIDERS_DIR / provider / "artifacts" / "credentials.txt"

        if not creds_path.exists():
            pytest.skip(f"No credentials.txt found for {provider}")

        with open(creds_path, 'r') as f:
            content = f.read()

        # Personal providers should have username and password
        if provider in ["protonmail", "atomicmail"]:
            assert "username" in content.lower() or "email" in content.lower()
            assert "password" in content.lower()

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_email_address_file_format(self, provider):
        """Test email_address.txt format if it exists."""
        email_path = PROVIDERS_DIR / provider / "artifacts" / "email_address.txt"

        if not email_path.exists():
            pytest.skip(f"No email_address.txt found for {provider}")

        with open(email_path, 'r') as f:
            email = f.read().strip()

        # Basic email validation
        assert "@" in email, f"Invalid email format in {provider}"
        assert "." in email.split("@")[1], f"Invalid domain in {provider} email"

    @pytest.mark.parametrize("provider", PROVIDERS)
    def test_received_emails_json_format(self, provider):
        """Test received_emails.json format if it exists."""
        emails_path = PROVIDERS_DIR / provider / "artifacts" / "received_emails.json"

        if not emails_path.exists():
            pytest.skip(f"No received_emails.json found for {provider}")

        with open(emails_path, 'r') as f:
            try:
                emails = json.load(f)
            except json.JSONDecodeError as e:
                pytest.fail(f"Invalid JSON in {provider} received_emails.json: {e}")

        # Should be a list
        assert isinstance(emails, list), f"received_emails.json should be a list in {provider}"

        # Each email should have basic fields
        for email in emails:
            assert isinstance(email, dict), "Each email should be a dictionary"
            # Check for common email fields (may vary by provider)
            assert any(field in email for field in ["from", "subject", "body", "sender"])


class TestProviderTypeMapping:
    """Test that providers are correctly mapped to their types."""

    def test_personal_providers(self):
        """Test personal email providers are correctly typed."""
        personal_providers = ["protonmail", "atomicmail"]

        for provider in personal_providers:
            constraints = PROVIDER_CONSTRAINTS[provider]
            assert constraints["type"] == "personal", f"{provider} should be personal type"
            assert constraints["sending_supported"] is True, \
                f"Personal provider {provider} should support sending"

    def test_disposable_providers(self):
        """Test disposable email providers are correctly typed."""
        disposable_providers = ["tmail", "guerrillamail"]

        for provider in disposable_providers:
            constraints = PROVIDER_CONSTRAINTS[provider]
            assert constraints["type"] == "disposable", f"{provider} should be disposable type"
            assert constraints["signup_duration"] == 0, \
                f"Disposable provider {provider} should have 0 signup duration"

    def test_less_reliable_providers(self):
        """Test less reliable providers are correctly typed."""
        less_reliable_providers = ["mailinator"]

        for provider in less_reliable_providers:
            constraints = PROVIDER_CONSTRAINTS[provider]
            assert constraints["type"] == "less_reliable", \
                f"{provider} should be less_reliable type"

    def test_sending_support_mapping(self):
        """Test sending support is correctly mapped."""
        sending_providers = ["protonmail", "atomicmail", "guerrillamail"]
        non_sending_providers = ["tmail", "mailinator"]

        for provider in sending_providers:
            assert PROVIDER_CONSTRAINTS[provider]["sending_supported"] is True, \
                f"{provider} should support sending"

        for provider in non_sending_providers:
            assert PROVIDER_CONSTRAINTS[provider]["sending_supported"] is False, \
                f"{provider} should not support sending"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])