"""Alembic environment: online migrations against DATABASE_URL."""

from alembic import context
from sqlalchemy import create_engine

from bonsai.config import load_settings

# Set to the tables' MetaData once the first tables exist (Stage 1) to enable autogenerate.
target_metadata = None

engine = create_engine(load_settings().database_url)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
