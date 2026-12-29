import pytest
from pydantic import ValidationError

from app.core.config import Settings

STRONG = "x" * 40


def test_production_rejects_development_secrets() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY, CREDENTIALS_ENCRYPTION_KEY, WEBHOOK_SECRET"):
        Settings(environment="production", _env_file=None)  # type: ignore[call-arg]


def test_production_rejects_short_secret() -> None:
    with pytest.raises(ValidationError, match="WEBHOOK_SECRET"):
        Settings(
            environment="production",
            jwt_secret_key=STRONG,
            credentials_encryption_key=STRONG,
            webhook_secret="short",
            _env_file=None,  # type: ignore[call-arg]
        )


def test_production_accepts_strong_secrets() -> None:
    settings = Settings(
        environment="production",
        jwt_secret_key=STRONG,
        credentials_encryption_key=STRONG,
        webhook_secret=STRONG,
        _env_file=None,  # type: ignore[call-arg]
    )
    assert settings.environment == "production"


def test_development_keeps_defaults() -> None:
    assert Settings(environment="development", _env_file=None).jwt_secret_key  # type: ignore[call-arg]
