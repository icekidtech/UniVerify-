from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Allow direct DATABASE_URL or build from components
    database_url: str | None = None
    
    user: str = ""
    password: str = ""
    host: str = ""
    port: int = 5432
    dbname: str = ""
    secret_key: str
    jwt_secret_key: str
    
    # Supabase/PostgreSQL optional fields
    direct_url: str | None = None
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    supabase_service_role_key: str | None = None
    
    # Super admin initialization fields
    super_admin_email: str | None = None
    super_admin_password: str | None = None
    super_admin_name: str | None = None
    
    def get_database_url(self) -> str:
        """Get DATABASE_URL with priority: env var > built from components > SQLite fallback"""
        # 1. Use direct DATABASE_URL if provided
        if self.database_url:
            return self.database_url
        
        # 2. Build from components if all provided
        if self.user and self.password and self.host and self.dbname:
            return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.dbname}"
        
        # 3. Fallback to SQLite for development
        return "sqlite:///./univerify.db"
    
    class Config:
        env_file = ".env"
        extra = "forbid"
        case_sensitive = False

settings = Settings()  # type: ignore