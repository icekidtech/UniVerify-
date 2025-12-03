"""
Database configuration and session management for UniVerify
"""

from sqlmodel import create_engine, Session
from sqlalchemy.pool import StaticPool
from app.config import settings
from typing import Generator

# Determine database URL
DATABASE_URL = settings.get_database_url() or "sqlite:///./univerify.db"

if not settings.get_database_url():
    # Fallback to SQLite if no URL configured
    print("⚠️ No DATABASE_URL configured, using SQLite for development")

print(f"🔌 Connecting to: {DATABASE_URL.split('@')[0] if '@' in DATABASE_URL else 'SQLite (dev)'}")

# Create engine with appropriate configuration
if "sqlite" in DATABASE_URL.lower():
    # SQLite configuration for development
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    # PostgreSQL configuration for production (Supabase)
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,  # Verify connections before using
    )

def get_session() -> Generator[Session, None, None]:
    """Dependency for getting database session"""
    with Session(engine) as session:
        yield session