import pytest
from pydantic import ValidationError

from backend.app.core.config import Settings


def test_default_settings():
    settings = Settings(_env_file=None)

    assert settings.app_name == "DataInsight API"
    assert settings.app_version == "0.1.0"
    assert settings.environment == "development"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.frontend_origins == ["http://localhost:5173"]
    assert settings.max_upload_size_mb == 50
    assert settings.supabase_storage_bucket == "datainsight-datasets"


def test_custom_settings():
    settings = Settings(
        _env_file=None,
        app_name="Custom DataInsight",
        environment="testing",
        frontend_origins=["http://localhost:3000"],
        max_upload_size_mb=100,
        supabase_storage_bucket="custom-datasets",
    )

    assert settings.app_name == "Custom DataInsight"
    assert settings.environment == "testing"
    assert settings.frontend_origins == ["http://localhost:3000"]
    assert settings.max_upload_size_mb == 100
    assert settings.supabase_storage_bucket == "custom-datasets"


def test_invalid_environment_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="invalid")


def test_invalid_upload_limit_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, max_upload_size_mb=0)


def test_empty_storage_bucket_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supabase_storage_bucket="")