"""SQLite persistence configuration."""
from __future__ import annotations

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/edgevision.db")
kwargs = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
if DATABASE_URL in ("sqlite://", "sqlite:///:memory:"):
    engine = create_engine(DATABASE_URL, connect_args=kwargs, poolclass=StaticPool)
else:
    engine = create_engine(DATABASE_URL, connect_args=kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

class Base(DeclarativeBase): pass

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

