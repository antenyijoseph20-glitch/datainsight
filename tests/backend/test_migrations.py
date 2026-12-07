from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from backend.app.core.config import get_settings
from backend.app.database.session import create_database_engine


def test_initial_migration_creates_application_tables(monkeypatch, tmp_path):
    database_path = tmp_path / "migration_test.db"
    database_url = f"sqlite+pysqlite:///{database_path}"

    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()

    engine = None

    try:
        alembic_config = Config("alembic.ini")
        command.upgrade(alembic_config, "head")

        engine = create_database_engine(database_url)
        inspector = inspect(engine)

        tables = set(inspector.get_table_names())

        expected_tables = {
            "user_profiles",
            "datasets",
            "analysis_runs",
            "cleaning_runs",
            "alembic_version",
        }

        assert expected_tables.issubset(tables)

        dataset_columns = {
            column["name"]
            for column in inspector.get_columns("datasets")
        }

        assert {"id", "owner_id", "storage_path"}.issubset(dataset_columns)

        analysis_foreign_keys = inspector.get_foreign_keys("analysis_runs")

        assert any(
            foreign_key["constrained_columns"] == ["dataset_id", "owner_id"]
            and foreign_key["referred_columns"] == ["id", "owner_id"]
            for foreign_key in analysis_foreign_keys
        )

    finally:
        if engine is not None:
            engine.dispose()

        get_settings.cache_clear()
