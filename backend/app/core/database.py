from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from typing import Generator
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    import app.models  # noqa: F401 — register all models with Base.metadata
    from sqlalchemy import inspect, text

    try:
        Base.metadata.create_all(bind=engine)

        # create_all() only creates missing tables; add columns introduced
        # after a table already existed (e.g. requirements.project_id).
        inspector = inspect(engine)
        if "requirements" in inspector.get_table_names():
            columns = [c["name"] for c in inspector.get_columns("requirements")]
            if "project_id" not in columns:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE requirements ADD COLUMN project_id VARCHAR(36)"))
                logger.info("Migrated requirements table: added project_id column")

        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        raise
