"""
Schemas for voting system endpoints
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class ElectionCreate(BaseModel):
    """Schema for creating an election"""
    name: str = Field(..., min_length=1, max_length=255)
    type: str = Field(..., description="'series' or 'departmental'")
    start_datetime: datetime
    end_datetime: datetime

class ElectionUpdate(BaseModel):
    """Schema for updating an election"""
    name: Optional[str] = None
    type: Optional[str] = None
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None

class ElectionResponse(BaseModel):
    """Schema for election response"""
    id: int
    name: str
    type: str
    state: str
    start_datetime: datetime
    end_datetime: datetime
    created_at: datetime
    created_by: int
    published_at: Optional[datetime] = None
    position_count: int = 0
    vote_count: int = 0
    
    class Config:
        from_attributes = True

class PositionCreate(BaseModel):
    """Schema for creating a position"""
    name: str = Field(..., min_length=1, max_length=255)
    gender_restriction: str = Field(default="All", description="All, Male, Female, Other, Male-Female")
    series_id: Optional[int] = None
    department: Optional[str] = None
    is_hardcoded: Optional[bool] = False

class PositionUpdate(BaseModel):
    """Schema for updating a position"""
    name: Optional[str] = None
    gender_restriction: Optional[str] = None
    series_id: Optional[int] = None
    department: Optional[str] = None

class PositionResponse(BaseModel):
    """Schema for position response"""
    id: int
    name: str
    gender_restriction: str
    series_id: Optional[int] = None
    department: Optional[str] = None
    is_hardcoded: bool
    candidate_count: int = 0
    application_count: int = 0
    created_at: datetime
    
    class Config:
        from_attributes = True

class ApplicationCreate(BaseModel):
    """Schema for creating an application"""
    bio_text: Optional[str] = Field(None, max_length=500)
    use_existing_photo: bool = True

class ApplicationResponse(BaseModel):
    """Schema for application response"""
    id: int
    student_id: int
    position_id: int
    status: str  # pending, approved, rejected
    bio_text: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[int] = None
    
    class Config:
        from_attributes = True

class ApplicationApprovalResponse(BaseModel):
    """Schema for approval response"""
    id: int
    status: str
    candidate_id: int
    message: str
    timestamp: datetime