from __future__ import annotations
import os
import sys
import pathlib
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, MetaData

# Alembic Config
config = context.config

# Logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Ensure project root is importable if needed
BASE_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from dotenv import load_dotenv
load_dotenv(BASE_DIR / '.env')


def get_db_url() -> str:
    return (
        os.getenv("DATABASE_URL")
        or os.getenv("SQLALCHEMY_DATABASE_URL")
        or config.get_main_option("sqlalchemy.url")
    )

# Use DB reflection (avoids relying on ORM models being perfect)
target_metadata = MetaData()

def include_object(object, name, type_, reflected, compare_to_object):
    if type_ == 'table' and name == 'alembic_version':
        return False
    # Skip non-public schemas and auto indexes
    if type_ == "index":
        return False
    schema = getattr(object, "schema", None)
    if schema not in (None, "public"):
        return False
    return True

def run_migrations_offline() -> None:
    url = get_db_url()
    context.configure(
            version_table_schema='public',
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=False,
        compare_server_default=False,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    conf = config.get_section(config.config_ini_section)
    conf["sqlalchemy.url"] = get_db_url()

    connectable = engine_from_config(
        conf, prefix="sqlalchemy.", poolclass=pool.NullPool
    )

    with connectable.connect() as connection:
        # Reflect current DB objects into target_metadata
        target_metadata.reflect(bind=connection)

        context.configure(
            version_table_schema='public',
            connection=connection,
            target_metadata=target_metadata,
            compare_type=False,
            compare_server_default=False,
            include_object=include_object,
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
