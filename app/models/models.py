from sqlmodel import SQLModel, Field, Relationship # type: ignore
from sqlalchemy import UniqueConstraint  # ✅ ADD THIS IMPORT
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
    """Election model"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    type: str  # 'series' or 'departmental'
    state: str = Field(default="draft")  # draft, active, voting_closed, results_published
    start_datetime: datetime
    end_datetime: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: int = Field(foreign_key="admin.id")  # Super admin ID
    published_at: Optional[datetime] = None
    
    # FIX: Use sa_relationship_kwargs for cascade delete
    positions: List["Position"] = Relationship(
        back_populates="election",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    applications: List["CandidateApplication"] = Relationship(
        back_populates="election",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    candidates: List["Candidate"] = Relationship(
        back_populates="election",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    votes: List["Vote"] = Relationship(
        back_populates="election",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Position(SQLModel, table=True):
    """Position model"""
    id: Optional[int] = Field(default=None, primary_key=True)
    election_id: int = Field(foreign_key="election.id")
    name: str = Field(index=True)
    gender_restriction: str = Field(default="All")
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    is_hardcoded: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # FIX: Use sa_relationship_kwargs for cascade delete
    election: Election = Relationship(back_populates="positions")
    applications: List["CandidateApplication"] = Relationship(
        back_populates="position",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    candidates: List["Candidate"] = Relationship(
        back_populates="position",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    votes: List["Vote"] = Relationship(
        back_populates="position",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class CandidateApplication(SQLModel, table=True):
    """Candidate Application model"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    election_id: Optional[int] = Field(default=None, foreign_key="election.id")
    position_id: int = Field(foreign_key="position.id")
    status: str = Field(default="pending")  # pending, approved, rejected
    bio_text: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[int] = None
    
    # Relationships
    student: Student = Relationship(back_populates="candidate_applications")
    position: Position = Relationship(back_populates="applications")
    election: Optional[Election] = Relationship(back_populates="applications")


# Candidate Model (Approved applicant)
class Candidate(SQLModel, table=True):
    """Candidate model (approved applicant)"""
    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="candidateapplication.id")
    position_id: int = Field(foreign_key="position.id")
    election_id: Optional[int] = Field(default=None, foreign_key="election.id")
    photo_path: Optional[str] = None
    bio_text: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    application: CandidateApplication = Relationship()
    position: Position = Relationship(back_populates="candidates")
    election: Optional[Election] = Relationship(back_populates="candidates")
    votes: List["Vote"] = Relationship(
        back_populates="candidate",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Vote(SQLModel, table=True):
    """Vote model"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    election_id: int = Field(foreign_key="election.id")
    position_id: int = Field(foreign_key="position.id")
    candidate_id: int = Field(foreign_key="candidate.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Unique constraint: one vote per student per position
    __table_args__ = ( # type: ignore
        UniqueConstraint('student_id', 'position_id', name='uq_student_position_vote'), # type: ignore
    )
    
    # Relationships
    student: Student = Relationship()
    election: Election = Relationship(back_populates="votes")
    position: Position = Relationship(back_populates="votes")
    candidate: Candidate = Relationship(back_populates="votes")


# Deleted Vote Model (Track deleted votes to prevent re-voting)
class DeletedVote(SQLModel, table=True):
    """Deleted Vote record (audit trail)"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int
    election_id: int
    position_id: int
    candidate_id: int
    deleted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reason: Optional[str] = None