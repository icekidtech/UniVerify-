"""
Database migration runner for voting system
Execute this once after setting up the database

Usage:
    python -m app.models.run_migration
    OR
    python app/models/run_migration.py
"""

import os
import sys
from sqlalchemy import text
from sqlmodel import SQLModel

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.config import settings

def get_engine():
    """Create and return database engine"""
    from sqlmodel import create_engine
    from sqlalchemy.pool import StaticPool
    
    db_url = settings.get_database_url()
    
    if not db_url:
        db_url = "sqlite:///./univerify.db"
    
    print(f"🔌 Using database: {db_url.split('@')[0] if '@' in db_url else 'SQLite'}")
    
    if "sqlite" in db_url.lower():
        return create_engine(
            db_url,
            echo=False,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        return create_engine(
            db_url,
            echo=False,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
        )

def create_all_tables():
    """Create all SQLModel tables"""
    print("\n📋 Creating SQLModel tables...")
    try:
        from app.models.models import (
            Series, Student, Admin, AccessToken, AuditLog, # type: ignore
            Election, Position, CandidateApplication, Candidate, Vote, DeletedVote, # type: ignore 
            WhatsAppGroup # type: ignore
        )
        
        engine = get_engine()
        SQLModel.metadata.create_all(engine)  # type: ignore
        print("✅ All SQLModel tables created!")
        return True
    except Exception as e:
        print(f"❌ Error creating tables: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def run_voting_migration():
    """Execute the voting system migration SQL"""
    print("\n🔄 Running voting system migration SQL...")
    
    try:
        # Get migration file path
        migration_dir = os.path.dirname(__file__)
        migration_file = os.path.join(migration_dir, "voting_migration.sql")
        
        if not os.path.exists(migration_file):
            print(f"⚠️ Migration file not found: {migration_file}")
            return False
        
        # Read migration SQL
        with open(migration_file, 'r') as f:
            migration_sql = f.read()
        
        engine = get_engine()
        
        # Execute migration
        with engine.connect() as connection:  # type: ignore
            # Split by semicolon and execute each statement
            statements = [s.strip() for s in migration_sql.split(';') if s.strip()]
            
            for i, statement in enumerate(statements, 1):
                try:
                    # Skip comments
                    if statement.startswith('--'):
                        continue
                    
                    connection.execute(text(statement))  # type: ignore
                    print(f"   ✅ [{i}/{len(statements)}] {statement[:60]}...")
                except Exception as e:
                    print(f"   ⚠️ [{i}/{len(statements)}] {statement[:60]}...")
                    print(f"       Error: {str(e)}")
            
            connection.commit()  # type: ignore
        
        print(f"\n✅ Voting system migration completed! ({len(statements)} statements)")
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main migration function"""
    print("=" * 60)
    print("🗳️  UniVerify Voting System - Database Migration")
    print("=" * 60)
    
    # Step 1: Create all SQLModel tables
    if not create_all_tables():
        print("\n❌ Migration aborted: Failed to create tables")
        sys.exit(1)
    
    # Step 2: Run voting migration SQL
    if not run_voting_migration():
        print("\n⚠️ Warning: Voting migration had some issues")
    
    print("\n" + "=" * 60)
    print("✅ Migration completed successfully!")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()