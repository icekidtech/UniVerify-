"""
SQLModel database models for UniVerify
Includes: Series, Student, Admin, Elections, Voting, Audit
"""

from sqlmodel import SQLModel, Field, Relationship, Session, create_engine  # type: ignore
from sqlalchemy import UniqueConstraint  # ✅ Import UniqueConstraint
from enum import Enum
from datetime import datetime, timezone
from typing import Optional, List

# ═════════════════════════════════════════════════════════════
# FOUNDATION MODELS
# ═════════════════════════════════════════════════════════════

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
    """Student model with voting eligibility"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(unique=True)
    phone: str = Field(unique=True)
    reg_number: str = Field(unique=True)
    department: str
    gender: str  # "Male", "Female", "Other"
    photo_path: str
    proof_of_admission_path: str  # PDF/Image from Cloudinary
    passcode: str
    passcode_hash: Optional[str] = None
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    status: str = "pending"  # pending, approved, rejected
    submitted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    approved_at: Optional[datetime] = None
    approved_by: Optional[int] = None
    is_active: bool = True
    
    # FIX: Define relationships AFTER all models are loaded
    # These will be populated later
    candidate_applications: List["CandidateApplication"] = Relationship(
        back_populates="student",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    votes: List["Vote"] = Relationship(
        back_populates="student",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Admin(SQLModel, table=True):
    """Admin model - created from existing student account"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: Optional[int] = Field(default=None, foreign_key="student.id")
    email: str = Field(unique=True)
    password_hash: str
    name: str
    passcode: str = ""
    passcode_hash: Optional[str] = None
    phone: Optional[str] = None
    role: str  # "super_admin", "admin"
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: Optional[int] = None
    is_active: bool = True


class WhatsAppGroup(SQLModel, table=True):  # type: ignore
    """WhatsApp group model - series-specific with access control"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: Optional[str] = None
    original_link: str
    icon_emoji: Optional[str] = None
    access_level: str = "Series-Specific"
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    gender_restriction: str = "All"
    status: str = "Active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True


class AccessToken(SQLModel, table=True):
    """Access tokens for WhatsApp group invitations"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    group_id: int = Field(foreign_key="whatsappgroup.id")
    token: str = Field(unique=True)
    expires_at: datetime
    used: bool = False
    used_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AuditLog(SQLModel, table=True):
    """Audit trail for admin actions"""
    id: Optional[int] = Field(default=None, primary_key=True)
    admin_id: int
    action: str
    target_type: str
    target_id: int
    details: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ═════════════════════════════════════════════════════════════
# VOTING SYSTEM MODELS
# ═════════════════════════════════════════════════════════════

class ElectionState(str, Enum):
    """Election state enum"""
    DRAFT = "draft"
    ACTIVE = "active"
    VOTING_CLOSED = "voting_closed"
    RESULTS_PUBLISHED = "results_published"


class Election(SQLModel, table=True):
    """Election model"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    type: str  # 'series' or 'departmental'
    state: str = Field(default="draft")
    start_datetime: datetime
    end_datetime: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: int = Field(foreign_key="admin.id")
    published_at: Optional[datetime] = None
    
    # Relationships with cascade delete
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
    """Position/office model"""
    id: Optional[int] = Field(default=None, primary_key=True)
    election_id: int = Field(foreign_key="election.id")
    name: str = Field(index=True)
    gender_restriction: str = Field(default="All")
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None
    is_hardcoded: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    election: Optional[Election] = Relationship(back_populates="positions")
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
    """Candidate application model"""
    __tablename__ = "candidate_application"  # type: ignore 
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
    student: Optional[Student] = Relationship(back_populates="candidate_applications")
    position: Optional[Position] = Relationship(back_populates="applications")
    election: Optional[Election] = Relationship(back_populates="applications")


class Candidate(SQLModel, table=True):
    """Candidate model (approved applicant)"""
    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="candidate_application.id") 
    position_id: int = Field(foreign_key="position.id")
    election_id: Optional[int] = Field(default=None, foreign_key="election.id")
    photo_path: Optional[str] = None
    bio_text: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    application: Optional[CandidateApplication] = Relationship()
    position: Optional[Position] = Relationship(back_populates="candidates")
    election: Optional[Election] = Relationship(back_populates="candidates")
    votes: List["Vote"] = Relationship(
        back_populates="candidate",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Vote(SQLModel, table=True):
    """Vote model with unique constraint"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    election_id: int = Field(foreign_key="election.id")
    position_id: int = Field(foreign_key="position.id")
    candidate_id: int = Field(foreign_key="candidate.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Unique constraint - one vote per student per position
    __table_args__ = (  # type: ignore
        UniqueConstraint('student_id', 'position_id', name='uq_student_position_vote'),
    )
    
    # Relationships
    student: Optional[Student] = Relationship(back_populates="votes")
    election: Optional[Election] = Relationship(back_populates="votes")
    position: Optional[Position] = Relationship(back_populates="votes")
    candidate: Optional[Candidate] = Relationship(back_populates="votes")


class DeletedVote(SQLModel, table=True):
    """Deleted vote audit trail"""
    __tablename__ = "deleted_vote"  # type: ignore
    
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int
    election_id: int
    position_id: int
    candidate_id: int
    deleted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reason: Optional[str] = None