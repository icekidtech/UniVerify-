from sqlmodel import SQLModel, Field, Relationship # type: ignore
from enum import Enum
from datetime import datetime, timezone
from typing import Optional, List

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
    name: str  # e.g., "Software Engineering"
    description: Optional[str] = None  # e.g., "Join our Software Engineering community"
    original_link: str
    icon_emoji: Optional[str] = None  # e.g., "💻", "🔧"
    access_level: str = "Series-Specific"  # Series-Specific, Department-Wide, All-Students
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    gender_restriction: str = "All"  # All, Male, Female, Other, Male-Female (no Other)
    status: str = "Active"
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

# Election State Enum
class ElectionState(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    VOTING_CLOSED = "voting_closed"
    RESULTS_PUBLISHED = "results_published"

# Election Model
class Election(SQLModel, table=True):
    """Election metadata and state management"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)  # e.g., "2024/2025 Leadership Elections"
    type: str  # "series" or "departmental"
    state: ElectionState = Field(default=ElectionState.DRAFT)
    start_datetime: datetime
    end_datetime: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: int = Field(foreign_key="admin.id")  # Super admin ID
    published_at: Optional[datetime] = None
    is_active: bool = True
    
    # Relationships
    positions: List["Position"] = Relationship(back_populates="election", cascade_delete=True) # type: ignore
    applications: List["CandidateApplication"] = Relationship(back_populates="election", cascade_delete=True) # type: ignore
    votes: List["Vote"] = Relationship(back_populates="election", cascade_delete=True) # type: ignore

# Position Model
class Position(SQLModel, table=True):
    """Office/post to vote for"""
    id: Optional[int] = Field(default=None, primary_key=True)
    election_id: int = Field(foreign_key="election.id")
    name: str  # e.g., "President", "Secretary", or custom name
    gender_restriction: str  # "All", "Male", "Female", "Other", "Male-Female"
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    is_hardcoded: bool = False  # True if President/VP/Secretary/Treasurer/Welfare Officer
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    
    # Relationships
    election: Election = Relationship(back_populates="positions")
    applications: List["CandidateApplication"] = Relationship(back_populates="position", cascade_delete=True) # type: ignore
    candidates: List["Candidate"] = Relationship(back_populates="position", cascade_delete=True) # type: ignore
    votes: List["Vote"] = Relationship(back_populates="position", cascade_delete=True) # type: ignore

# Candidate Application Model
class CandidateApplication(SQLModel, table=True):
    """Student applying for a position"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    position_id: int = Field(foreign_key="position.id")
    status: str = "pending"  # "pending", "approved", "rejected"
    bio_text: Optional[str] = None  # Optional bio (max 500 chars)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[int] = None  # Super admin ID
    is_active: bool = True
    
    # Relationships
    student: "Student" = Relationship(back_populates="candidate_applications")
    position: Position = Relationship(back_populates="applications")
    election: Election = Relationship(back_populates="applications")
    candidate: Optional["Candidate"] = Relationship(back_populates="application")

# Candidate Model (Approved applicant)
class Candidate(SQLModel, table=True):
    """Approved applicant ready for voting"""
    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="candidateapplication.id", unique=True)
    position_id: int = Field(foreign_key="position.id")
    photo_path: Optional[str] = None  # Cloudinary URL (separate from Student.photo_path)
    bio_text: Optional[str] = None  # Copied from application
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    
    # Relationships
    application: CandidateApplication = Relationship(back_populates="candidate")
    position: Position = Relationship(back_populates="candidates")
    votes: List["Vote"] = Relationship(back_populates="candidate", cascade_delete=True) # type: ignore

# Vote Model
class Vote(SQLModel, table=True):
    """Student's vote for a candidate"""
    __tablename__ = "vote" # type: ignore
    
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id", index=True)
    position_id: int = Field(foreign_key="position.id", index=True)
    candidate_id: int = Field(foreign_key="candidate.id")
    election_id: int = Field(foreign_key="election.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    
    # Unique constraint to prevent duplicate votes per position
    __table_args__ = (UniqueConstraint('student_id', 'position_id', name='uq_student_position_vote'),) # type: ignore
    
    # Relationships
    student: "Student" = Relationship(back_populates="votes")
    position: Position = Relationship(back_populates="votes")
    candidate: Candidate = Relationship(back_populates="votes")
    election: Election = Relationship(back_populates="votes")

# Deleted Vote Model (Track deleted votes to prevent re-voting)
class DeletedVote(SQLModel, table=True):
    """Track deleted votes to prevent re-voting"""
    __tablename__ = "deleted_vote" # type: ignore
    
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int
    position_id: int
    deleted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Unique constraint to track deleted votes
    __table_args__ = (UniqueConstraint('student_id', 'position_id', name='uq_deleted_vote'),) # type: ignore