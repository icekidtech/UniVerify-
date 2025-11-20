import os # type: ignore
import sys
from dotenv import load_dotenv
from sqlmodel import create_engine, Session, select
from app.models.models import Admin
from app.main import hash_password
from app.config import settings

load_dotenv()

def create_admin_locally():
    """Create admin directly without network access"""
    try:
        # Use your local DATABASE_URL from .env
        db_url = settings.database_url
        
        print(f"Attempting to connect to: {db_url[:50]}...") # type: ignore
        
        engine = create_engine(db_url, echo=False) # type: ignore
        
        with Session(engine) as session:
            # Check if admin exists
            existing = session.exec(
                select(Admin).where(Admin.email == "admin@024series.com")
            ).first()
            
            if existing:
                print("✗ Admin already exists!")
                return
            
            # Create admin
            admin = Admin(
                email="admin@024series.com",
                name="Icekid",
                password_hash=hash_password("bsYyvgpI83JQvJ8eigNvTJxbZG4yLwQ1B95oiTjgk"),
                role="super_admin",
                is_active=True
            )
            
            session.add(admin)
            session.commit()
            session.refresh(admin)
            
            print(f"✓ Admin created successfully!")
            print(f"  Email: {admin.email}")
            print(f"  ID: {admin.id}")
            
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    create_admin_locally()