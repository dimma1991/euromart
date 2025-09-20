from __future__ import annotations
import os, sys, pathlib
from logging.config import fileConfig
from alembic import context
from sqlalchemy import engine_from_config, pool

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

BASE_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

def get_db_url() -> str:
    return os.getenv("DATABASE_URL") or os.getenv("SQLALCHEMY_DATABASE_URL") or config.get_main_option("sqlalchemy.url")

from app.models import Base
target_metadata = Base.metadata

def include_object(object, name, type_, reflected, compare_to_object):
    if type_ == "index":
        return False
    if hasattr(object, "schema") and object.schema and object.schema not in (None, "public"):
        return False
    return True

def run_migrations_offline():
    url = get_db_url()
    context.configure(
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

def run_migrations_online():
    conf = config.get_section(config.config_ini_section)
    conf["sqlalchemy.url"] = get_db_url()
    connectable = engine_from_config(
        conf, prefix="sqlalchemy.", poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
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
