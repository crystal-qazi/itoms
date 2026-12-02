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


def test_antivirus_scan_is_enabled_by_default():
    assert Config.DOCUMENT_ANTIVIRUS_SCAN is True


@pytest.mark.parametrize("value,expected", [
    ("true", True), ("TRUE", True), ("1", True), ("yes", True), ("on", True),
    ("false", False), ("0", False), ("no", False), ("off", False), ("", False),
])
def test_antivirus_scan_env_parsing(monkeypatch, value, expected):
    from itoms.config import _env_bool
    monkeypatch.setenv("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", value)
    assert _env_bool("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", True) is expected
    assert _env_bool("ITOMS_DOCUMENT_ANTIVIRUS_SCAN_MISSING", True) is True


def test_antivirus_scan_invalid_value_raises(monkeypatch):
    from itoms.config import _env_bool
    monkeypatch.setenv("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", "maybe")
    with pytest.raises(RuntimeError, match="must be a boolean"):
        _env_bool("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", True)


def test_antivirus_scan_non_boolean_config_is_refused():
    with pytest.raises(RuntimeError, match="ITOMS_DOCUMENT_ANTIVIRUS_SCAN"):
        Config.validate({"TESTING": True, "DOCUMENT_ANTIVIRUS_SCAN": "false"})


@pytest.mark.parametrize("environment", ["production", "staging", "unspecified", "", "develop"])
def test_antivirus_scan_bypass_refused_outside_exact_development(environment):
    with pytest.raises(RuntimeError, match="ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false"):
        Config.validate({
            "TESTING": True, "DOCUMENT_ANTIVIRUS_SCAN": False, "ENVIRONMENT": environment,
        })


def test_antivirus_scan_bypass_accepted_in_development():
    Config.validate({
        "TESTING": True, "DOCUMENT_ANTIVIRUS_SCAN": False, "ENVIRONMENT": "DEVELOPMENT",
    })


def test_antivirus_scan_bypass_never_depends_on_debug():
    Config.validate({
        "TESTING": True, "DEBUG": False, "DOCUMENT_ANTIVIRUS_SCAN": False, "ENVIRONMENT": "development",
    })
    with pytest.raises(RuntimeError, match="ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false"):
        Config.validate({
            "TESTING": True, "DEBUG": True, "DOCUMENT_ANTIVIRUS_SCAN": False, "ENVIRONMENT": "production",
        })


def test_app_startup_refuses_scan_bypass_outside_development(monkeypatch):
    from itoms import create_app
    monkeypatch.delenv("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", raising=False)
    monkeypatch.delenv("ITOMS_ENVIRONMENT", raising=False)

    class ProductionWithoutScan(Config):
        TESTING = True
        ENVIRONMENT = "production"
        DOCUMENT_ANTIVIRUS_SCAN = False

    with pytest.raises(RuntimeError, match="ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false"):
        create_app(ProductionWithoutScan)


def test_app_startup_accepts_scan_bypass_in_development(monkeypatch):
    from itoms import create_app
    monkeypatch.delenv("ITOMS_DOCUMENT_ANTIVIRUS_SCAN", raising=False)
    monkeypatch.delenv("ITOMS_ENVIRONMENT", raising=False)

    class DevelopmentWithoutScan(Config):
        TESTING = True
        ENVIRONMENT = "development"
        DOCUMENT_ANTIVIRUS_SCAN = False

    app = create_app(DevelopmentWithoutScan)
    assert app.config["DOCUMENT_ANTIVIRUS_SCAN"] is False
    assert app.config["ENVIRONMENT"] == "development"


def test_app_factory_enforces_production_cookie_security_defaults():
    from itoms import create_app

    class ProductionCookieConfig(Config):
        TESTING = False
        SECRET_KEY = "production-test-secret-that-is-long-enough"
        ENVIRONMENT = "production"
        AUTH_BYPASS = False
        DOCUMENT_ANTIVIRUS_SCAN = True
        TOTP_ENCRYPTION_KEY = Fernet.generate_key().decode("ascii")

    app = create_app(ProductionCookieConfig)
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["PERMANENT_SESSION_LIFETIME"] == 3600


def test_app_factory_keeps_http_development_cookie_accessible():
    from itoms import create_app

    class DevelopmentCookieConfig(Config):
        TESTING = False
        SECRET_KEY = "development-test-secret-that-is-long-enough"
        ENVIRONMENT = "development"
        AUTH_BYPASS = False
        DOCUMENT_ANTIVIRUS_SCAN = True
        TOTP_ENCRYPTION_KEY = Fernet.generate_key().decode("ascii")

    app = create_app(DevelopmentCookieConfig)
    assert app.config["SESSION_COOKIE_SECURE"] is False
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["PERMANENT_SESSION_LIFETIME"] == 3600
