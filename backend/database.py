import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from .config import settings

# Support external database via DATABASE_URL env var (MariaDB/MySQL/PostgreSQL)
_DATABASE_URL = os.environ.get("DATABASE_URL")

if _DATABASE_URL:
    # External database — use as-is (caller is responsible for driver packages)
    engine = create_engine(_DATABASE_URL, pool_pre_ping=True)
    IS_SQLITE = False
    DB_PATH = None
else:
    # Check if PostgreSQL should be used (when postgres_host is set to something other than default)
    # or when POSTGRES_ENABLED env var is set
    postgres_enabled = os.environ.get("POSTGRES_ENABLED", "").lower() in ("true", "1", "yes")
    
    if postgres_enabled or (settings.postgres_host and settings.postgres_host != "sqlite"):
        # Build PostgreSQL connection URL from settings
        _DATABASE_URL = (
            f"postgresql://{settings.postgres_user}:{settings.postgres_password}"
            f"@{settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}"
        )
        engine = create_engine(_DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=10)
        IS_SQLITE = False
        DB_PATH = None
    else:
        # Default: SQLite
        DB_PATH = os.environ.get("DB_PATH", "/data/lanlens.db")
        _DATABASE_URL = f"sqlite:///{DB_PATH}"
        engine = create_engine(
            _DATABASE_URL,
            connect_args={"check_same_thread": False},
        )
        IS_SQLITE = True

        # SQLite does not enforce foreign key constraints by default.
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
