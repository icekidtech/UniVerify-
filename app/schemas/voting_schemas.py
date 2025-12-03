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