import importlib

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect


def test_quota_migration_is_repeatable_on_sqlite(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'migration.db').as_posix()}")
    migration = importlib.import_module("app.migrations.versions.0006_model_quota")
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            migration.upgrade()
        assert {"model_quota_windows", "model_quota_leases"}.issubset(inspect(connection).get_table_names())
        assert {"counter_id", "expires_at"}.issubset({col for idx in inspect(connection).get_indexes("model_quota_leases") for col in idx["column_names"]})
    engine.dispose()
