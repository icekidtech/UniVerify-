"""
Database migration runner for voting system
Execute this once after setting up the database
"""

import os
from sqlalchemy import text
from app.database import engine, get_session # type: ignore
from sqlmodel import SQLModel

def run_voting_migration():
    """Execute the voting system migration SQL"""
    
    # Read migration SQL
    migration_dir = os.path.dirname(__file__)
    migration_file = os.path.join(migration_dir, "voting_migration.sql")
    
    with open(migration_file, 'r') as f:
        migration_sql = f.read()
    
    # Execute migration
    with engine.connect() as connection: # type: ignore
        # Split by semicolon and execute each statement
        statements = [s.strip() for s in migration_sql.split(';') if s.strip()]
        for statement in statements:
            try:
                connection.execute(text(statement)) # type: ignore
                print(f"✅ Executed: {statement[:60]}...")
            except Exception as e:
                print(f"⚠️ Error executing: {statement[:60]}...")
                print(f"   Error: {str(e)}")
        
        connection.commit() # type: ignore
    
    print("\n✅ Voting system migration completed!")

def create_all_tables():
    """Create all SQLModel tables"""
    SQLModel.metadata.create_all(engine) # type: ignore
    print("✅ All SQLModel tables created!")

if __name__ == "__main__":
    print("Running voting system migration...")
    try:
        create_all_tables()
        run_voting_migration()
    except Exception as e:
        print(f"❌ Migration failed: {str(e)}")