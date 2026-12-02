"""Alembic environment: online migrations against DATABASE_URL."""

from alembic import context
from sqlalchemy import create_engine

from bonsai.config import load_settings
from bonsai.db.tables import metadata

target_metadata = metadata

engine = create_engine(load_settings().database_url)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
