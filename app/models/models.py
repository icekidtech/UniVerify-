from sqlmodel import SQLModel, Field # type: ignore
from datetime import datetime, timezone
from typing import Optional

class Series(SQLModel, table=True):
    """Represents a student series/cohort (e.g., 024, 025)"""
    id: Optional[int] = Field(default=None, primary_key=True)
    series_code: str = Field(unique=True)  # e.g., "024", "025"
    name: str  # e.g., "2024 Series"
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: Optional[int] = None  # super_admin ID
    is_active: bool = True

class Student(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(unique=True)
    phone: str = Field(unique=True)
    reg_number: str = Field(unique=True)
    department: str
    gender: str  # NEW: "Male", "Female", "Other"
    photo_path: str
    proof_of_admission_path: str  # NEW: PDF/Image path from Cloudinary
    passcode: str
    passcode_hash: Optional[str] = None
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    status: str = "pending"  # pending, approved, rejected
    submitted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    approved_at: Optional[datetime] = None
    approved_by: Optional[int] = None
    is_active: bool = True

class Admin(SQLModel, table=True):
    """Now created FROM an existing student account"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: Optional[int] = Field(default=None, foreign_key="student.id")
    email: str = Field(unique=True)
    password_hash: str
    name: str
    passcode: str = ""  # Keep for backward compatibility
    passcode_hash: Optional[str] = None  # NEW: Hashed passcode
    phone: Optional[str] = None
    role: str  # "super_admin", "admin"
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: Optional[int] = None  # super_admin ID
    is_active: bool = True

class WhatsAppGroup(SQLModel, table=True): # type: ignore
    """Now series-specific with access level controls"""
    id: Optional[int] = Field(default=None, primary_key=True)
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")  # Inherited from series
    name: str  # e.g., "Software Engineering"
    original_link: str
    
    # NEW: Access Control Fields
    access_level: str = "global"  # "global", "series", "department"
    # access_level explanation:
    # - "global": Available to all series
    # - "series": Only available to students in series_id
    # - "department": Only available to students in specific department within series_id
    
    department: Optional[str] = None  # Used when access_level == "department"
    # e.g., "Software Engineering", "Computer Science"
    
    description: Optional[str] = None  # e.g., "Join our Software Engineering community"
    icon_emoji: Optional[str] = None  # e.g., "💻", "🔧"
    
    created_by: Optional[int] = None  # admin ID
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True

class AccessToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    group_id: int = Field(foreign_key="whatsappgroup.id")
    token: str
    expires_at: datetime
    used: bool = False
    used_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    admin_id: int
    action: str  # "approve", "reject", "add_group", "delete_group", etc.
    target_type: str  # "student", "whatsapp_group", etc.
    target_id: int
    details: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))