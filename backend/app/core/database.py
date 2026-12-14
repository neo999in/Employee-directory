"""
Database connection (SQLite).

- One SQLAlchemy engine; every request gets its own session via get_db(), always closed afterwards.
- ORM queries are parameterized, so user input can't cause SQL injection.
- The database file location comes only from DATABASE_URL (env var).
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

_url = make_url(settings.DATABASE_URL)
if _url.database and _url.database != ":memory:":
    os.makedirs(os.path.dirname(os.path.abspath(_url.database)), exist_ok=True)

engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
