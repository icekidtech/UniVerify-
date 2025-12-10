from pydantic import Field
from pydantic_settings import BaseSettings # type: ignore
from dotenv import load_dotenv
import os

# CRITICAL: Load .env file explicitly
load_dotenv()

class Settings(BaseSettings):
    # Allow direct DATABASE_URL or build from components
    database_url: str | None = os.getenv("DATABASE_URL")
    
    user: str = os.getenv("user", "")
    password: str = os.getenv("password", "")
    host: str = os.getenv("host", "")
    port: int = int(os.getenv("port", "5432"))
    dbname: str = os.getenv("dbname", "")
    
    secret_key: str = os.getenv("SECRET_KEY", "")
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "")
    
    # Supabase/PostgreSQL optional fields
    direct_url: str | None = os.getenv("DIRECT_URL")
    supabase_url: str | None = os.getenv("SUPABASE_URL")
    supabase_anon_key: str | None = os.getenv("SUPABASE_ANON_KEY")
    supabase_service_role_key: str | None = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    # Super admin initialization fields
    super_admin_email: str | None = os.getenv("SUPER_ADMIN_EMAIL")
    super_admin_password: str | None = os.getenv("SUPER_ADMIN_PASSWORD")
    super_admin_name: str | None = os.getenv("SUPER_ADMIN_NAME")
    
    # Cloudinary fields
    cloudinary_cloud_name: str | None = os.getenv("CLOUDINARY_CLOUD_NAME")
    cloudinary_api_key: str | None = os.getenv("CLOUDINARY_API_KEY")
    cloudinary_api_secret: str | None = os.getenv("CLOUDINARY_API_SECRET")
    
    # ADD GMAIL FIELDS
    gmail_address: str | None = os.getenv("GMAIL_ADDRESS")
    gmail_app_password: str | None = os.getenv("GMAIL_APP_PASSWORD")
    system_email_name: str = os.getenv("SYSTEM_EMAIL_NAME", "Faculty of Computing")
    
    # Brevo Email Configuration
    brevo_api_key: str = Field(default="", env="BREVO_API_KEY") # type: ignore
    brevo_sender_email: str = Field(default="edwinidopise@gmail.com", env="BREVO_SENDER_EMAIL") # type: ignore
    brevo_sender_name: str = Field(default="Faculty of Computing", env="BREVO_SENDER_NAME") # type: ignore
    
    def get_database_url(self) -> str: # type: ignore
        """Get DATABASE_URL with priority: env var > built from components > SQLite fallback"""
        if self.database_url:
            return self.database_url
        
        if self.user and self.password and self.host and self.dbname:
            return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.dbname}"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Create global settings instance
settings = Settings()

# Debug output (remove after testing)
print(f"Settings Loaded:")
print(f"SUPER_ADMIN_EMAIL: {settings.super_admin_email}")
print(f"SUPER_ADMIN_NAME: {settings.super_admin_name}")
print(f"DATABASE_URL: {'✓' if settings.database_url else '✗'}")
print(f"CLOUDINARY_CLOUD_NAME: {'✓' if settings.cloudinary_cloud_name else '✗'}")
print(f"GMAIL_ADDRESS: {'✓' if settings.gmail_address else '✗'}")