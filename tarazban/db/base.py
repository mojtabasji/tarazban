from __future__ import annotations

import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from tarazban.config import settings

def _make_engine(db_url: str):
    if db_url.startswith("sqlite"): 
        # Ensure local data directory exists when using file-based SQLite
        try:
            if db_url.startswith("sqlite:///./"):
                data_dir = Path("./").resolve() / Path(db_url.split("sqlite:///./", 1)[1]).parent
                data_dir.mkdir(parents=True, exist_ok=True)
            elif db_url.startswith("sqlite:///"):
                db_path = Path(db_url.split("sqlite:///", 1)[1])
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return create_engine(
            db_url,
            future=True,
            pool_pre_ping=True,
            connect_args={"check_same_thread": False},
        )
    return create_engine(db_url, future=True, pool_pre_ping=True)

engine = _make_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, future=True)

Base = declarative_base()


def init_db() -> None:
    # Late import to avoid circulars
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
