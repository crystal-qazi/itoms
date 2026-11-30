"""Configuration validation tests for required secrets and development auth bypass."""
import pytest
from cryptography.fernet import Fernet
from itoms.config import Config


def test_production_configuration_requires_secret_key():
    with pytest.raises(RuntimeError, match="ITOMS_SECRET_KEY"):
        Config.validate({"TESTING": False, "SECRET_KEY": None})


def test_production_configuration_requires_valid_totp_key():
    with pytest.raises(RuntimeError, match="ITOMS_TOTP_ENCRYPTION_KEY"):
        Config.validate({"TESTING": False, "SECRET_KEY": "configured", "TOTP_ENCRYPTION_KEY": "invalid"})


def test_production_configuration_accepts_fernet_key():
    Config.validate({"TESTING": False, "SECRET_KEY": "configured",
                     "TOTP_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii")})


def test_test_configuration_can_omit_production_secrets():
    Config.validate({"TESTING": True})


def test_auth_bypass_is_disabled_by_default():
    assert Config.AUTH_BYPASS is False


@pytest.mark.parametrize("environment", ["production", "staging", "unspecified", ""])
def test_auth_bypass_refuses_non_development_environment(environment):
    with pytest.raises(RuntimeError, match="ITOMS_ENVIRONMENT=development"):
        Config.validate({
            "TESTING": False, "SECRET_KEY": "configured",
            "AUTH_BYPASS": True, "ENVIRONMENT": environment,
            "AUTH_BYPASS_EMPLOYEE_ID": 42,
            "TOTP_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
        })


def test_auth_bypass_requires_positive_employee_id():
    with pytest.raises(RuntimeError, match="ITOMS_AUTH_BYPASS_EMPLOYEE_ID"):
        Config.validate({
            "TESTING": True, "AUTH_BYPASS": True, "ENVIRONMENT": "development",
            "AUTH_BYPASS_EMPLOYEE_ID": 0,
        })


def test_auth_bypass_accepts_explicit_development_configuration():
    Config.validate({
        "TESTING": True, "AUTH_BYPASS": True, "ENVIRONMENT": "development",
        "AUTH_BYPASS_EMPLOYEE_ID": 42,
    })
