from __future__ import annotations

import re
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import Enum

from alembic import command
from app.db.models import Base

API_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def migration_sql(capsys: pytest.CaptureFixture[str]) -> str:
    """The SQL of all migrations, generated offline, so no database is needed."""
    config = Config()
    config.set_main_option("script_location", str(API_ROOT / "alembic"))
    command.upgrade(config, "head", sql=True)
    return capsys.readouterr().out


def test_each_enum_type_is_created_once(migration_sql: str) -> None:
    created = re.findall(r"CREATE TYPE (\w+) AS ENUM", migration_sql)

    assert sorted(created) == ["contact_source_enum", "content_type_enum", "scan_status_enum", "store_enum"]


def test_models_write_the_enum_values_of_the_migration(migration_sql: str) -> None:
    in_database = {
        name: re.findall(r"'([^']*)'", values)
        for name, values in re.findall(r"CREATE TYPE (\w+) AS ENUM \(([^)]*)\)", migration_sql)
    }
    in_models = {
        column.type.name: list(column.type.enums)
        for table in Base.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, Enum)
    }

    assert in_models == in_database
