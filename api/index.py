from app.main import app
from sqlmodel import SQLModel, create_engine
from app.config import settings
from scripts.populate_series import populate_series

# Initialize database ONCE at cold start (not per request)
db_url = settings.get_database_url()
print(f"🔌 Initializing database: {db_url.split('@')[0] if '@' in db_url else 'SQLite'}")

engine = create_engine(db_url, echo=False)
SQLModel.metadata.create_all(engine)
populate_series()

print("Database ready")

# Export app for Vercel
handler = app

# For Render deployment (traditional server)
# No handler needed for Render - just export the app
__all__ = ["app"]