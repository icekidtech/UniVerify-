import uvicorn
from sqlmodel import SQLModel, create_engine
from app.config import settings
from scripts.populate_series import populate_series

def init_database():
    """Initialize database and populate initial data"""
    # Create all tables
    engine = create_engine(settings.database_url, echo=False)
    SQLModel.metadata.create_all(engine) # type: ignore
    
    # Populate series data
    print("\n📊 Checking and populating series data...")
    populate_series()
    print("✅ Database initialization complete!\n")

if __name__ == "__main__":
    # Initialize database on startup
    init_database()
    
    # Start the server
    uvicorn.run("app.main:app", reload=True)  # type: ignore