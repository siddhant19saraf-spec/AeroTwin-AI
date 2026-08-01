"""Model ↔ migration schema parity (D16 release guard).

Tests previously built the schema from ORM models (Base.metadata.create_all),
which masked drift: alembic migrations were missing auth columns, whole
tables, and used singular names for prediction history tables. This suite
statically compares ORM metadata against the migration files so a migrated
database is guaranteed to work at runtime.
"""

import glob
import os
import re

import pytest

from app.models.base import Base

MIGRATIONS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "alembic", "versions")

# Tables created under legacy singular names by migration 0002 that no
# model uses; the model-derived plural tables are created by 0010.
LEGACY_SINGULAR = {"prediction_history", "forecast_history", "recommendation_history", "risk_history"}


def _read_migrations() -> dict[str, str]:
    """table name -> migration file source (later files win on re-creation)."""
    sources: dict[str, str] = {}
    for path in sorted(glob.glob(os.path.join(MIGRATIONS_DIR, "*.py"))):
        src = open(path, encoding="utf-8").read()
        for m in re.finditer(r'create_table\(\s*["\']([a-z_]+)["\']', src):
            sources[m.group(1)] = src
    return sources


def _table_columns(src: str, table: str) -> set[str]:
    """Column names inside the create_table(...) block for `table`."""
    m = re.search(r'create_table\(\s*["\']' + table + r'["\']', src)
    if not m:
        return set()
    start = m.start()
    # Find the matching close paren of the create_table call: track depth
    # from the opening "(". Column names appear as sa.Column("name", ...).
    open_idx = src.find("(", start)
    depth = 0
    end = len(src)
    for i in range(open_idx, len(src)):
        if src[i] == "(":
            depth += 1
        elif src[i] == ")":
            depth -= 1
            if depth == 0:
                end = i
                break
    cols = set(re.findall(r'sa\.Column\(\s*"([a-z_]+)"', src[start:end]))
    if "* _timestamp_cols()" in src[start:end]:
        cols.update({"created_at", "updated_at"})
    return cols


def test_every_model_table_exists_in_migrations():
    sources = _read_migrations()
    missing = sorted(set(Base.metadata.tables) - set(sources))
    assert missing == [], f"tables declared by models but never migrated: {missing}"


def test_no_unexpected_migration_only_tables():
    sources = _read_migrations()
    migration_only = set(sources) - set(Base.metadata.tables)
    assert migration_only <= LEGACY_SINGULAR, (
        f"migrations create tables with no model: {sorted(migration_only - LEGACY_SINGULAR)}"
    )


def test_users_table_has_all_auth_columns():
    sources = _read_migrations()
    assert "users" in sources
    cols = _table_columns(sources["users"], "users")
    for path in glob.glob(os.path.join(MIGRATIONS_DIR, "*.py")):
        src = open(path, encoding="utf-8").read()
        cols.update(re.findall(r'op\.add_column\(\s*["\']users["\']\s*,\s*sa\.Column\(\s*"([a-z_]+)"', src))
    for required in [
        "password_hash",
        "is_email_verified",
        "mfa_enabled",
        "mfa_secret",
        "failed_login_attempts",
        "locked_until",
        "last_login_at",
        "preferences",
        "is_active",
    ]:
        assert required in cols, f"users.{required} missing from migrations"


@pytest.mark.parametrize(
    "table",
    [
        "medias",
        "camera_configs",
        "vision_inspections",
        "vision_detections",
        "vision_annotated_images",
        "vision_queue_items",
        "vision_timeline_events",
        "twin_timeline_events",
        "twin_sync_logs",
        "twin_health_records",
        "prediction_historys",
        "forecast_historys",
        "recommendation_historys",
        "risk_historys",
    ],
)
def test_new_tables_cover_all_model_columns(table):
    sources = _read_migrations()
    model_cols = {c.name for c in Base.metadata.tables[table].columns}
    mig_cols = _table_columns(sources[table], table)
    missing = sorted(model_cols - mig_cols)
    assert missing == [], f"{table}: columns declared by model but not migrated: {missing}"
