"""
Database Session and Engine Management for AgentWorld.
Uses SQLite with WAL mode for high concurrency and strict relational integrity.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from .models import Base


def create_engine_for_path(db_path: str = ":memory:", echo: bool = False) -> Engine:
    """Create a SQLite engine with WAL mode and foreign key constraints enabled."""
    if db_path.startswith("sqlite:///"):
        db_path = db_path.replace("sqlite:///", "")

    if db_path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        url = f"sqlite:///{os.path.abspath(db_path)}"
        engine = create_engine(url, echo=echo, connect_args={"check_same_thread": False})
    else:
        url = "sqlite:///:memory:"
        engine = create_engine(
            url,
            echo=echo,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )


    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        if db_path != ":memory:":
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()

    return engine


def init_db(engine: Engine) -> None:
    """Create all tables in the database engine."""
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_db_session(engine: Engine) -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations."""
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
