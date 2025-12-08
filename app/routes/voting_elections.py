from fastapi import APIRouter, Depends, HTTPException, Query, Request # type: ignore
from sqlmodel import Session, select
from datetime import datetime, timezone
from typing import List, Optional # type: ignore
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from urllib.parse import quote, unquote # type: ignore

from app.database import get_session # type: ignore
from app.models.models import Election, ElectionState, Admin, AuditLog, Position, Candidate, Series, CandidateApplication # type: ignore
from app.utils.voting_utils import is_super_admin # type: ignore
from app.schemas.voting_schemas import ElectionCreate, ElectionUpdate, ElectionResponse, PositionCreate, PositionUpdate # type: ignore

router = APIRouter(prefix="/admin/elections", tags=["Elections"])

templates = Jinja2Templates(directory="templates")

# ─────────────────────────────────────────────────────────────
# DEPENDENCY: Get current admin from JWT token
# ─────────────────────────────────────────────────────────────
def get_current_admin(request: Request, session: Session = Depends(get_session)): # type: ignore
    """Get current admin from JWT token"""
    token = request.cookies.get("admin_token")
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Verify token (use the verify_token function from main.py)
    from app.main import verify_token
    payload = verify_token(token)
    
    if not payload or payload.get("type") != "admin":
        raise HTTPException(status_code=401, detail="Invalid token")
    
    admin_id = int(payload["sub"])
    admin = session.get(Admin, admin_id)
    
    if not admin or not admin.is_active:
        raise HTTPException(status_code=401, detail="Admin not found or inactive")
    
    return admin

# ─────────────────────────────────────────────────────────────
# HELPER: Create slug from election name
# ─────────────────────────────────────────────────────────────
def create_slug(text: str) -> str:
    """Convert election name to URL-friendly slug"""
    import re
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[-\s]+', '-', text)
    return text.rstrip('-')

# ─────────────────────────────────────────────────────────────
# ROUTE 1: List all elections (HTML page)
# ─────────────────────────────────────────────────────────────
@router.get("", response_class=HTMLResponse)
def list_elections(
    request: Request,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Display elections management page"""
    elections = session.exec(select(Election)).all()
    return templates.TemplateResponse("admin/election/elections.html", {
        "request": request,
        "elections": elections,
        "admin": current_admin
    })

# ─────────────────────────────────────────────────────────────
# ROUTE 2: Create new election (API endpoint)
# ─────────────────────────────────────────────────────────────
@router.post("", response_model=ElectionResponse, status_code=201)
def create_election(
    data: ElectionCreate,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Create a new election in DRAFT state"""
    # Verify super admin access
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Validate datetimes
    if data.start_datetime >= data.end_datetime:
        raise HTTPException(
            status_code=400,
            detail="start_datetime must be before end_datetime"
        )
    
    # Validate type
    if data.type not in ["series", "departmental"]:
        raise HTTPException(
            status_code=400,
            detail="type must be 'series' or 'departmental'"
        )
    
    # Create election in DRAFT state
    election = Election(
        name=data.name, # type: ignore
        type=data.type, # type: ignore
        state=ElectionState.DRAFT,
        start_datetime=data.start_datetime, # type: ignore
        end_datetime=data.end_datetime, # type: ignore
        created_by=current_admin.id, # type: ignore
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(election)
    session.commit()
    session.refresh(election)
    
    # Log to AuditLog
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="create_election",
        target_type="election",
        target_id=election.id, # type: ignore
        details=f"Created election: {election.name} ({election.type})"
    )
    session.add(audit_log)
    session.commit()
    
    return ElectionResponse.from_orm(election) # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 3: Get election details by SLUG (HTML page)
# ─────────────────────────────────────────────────────────────
@router.get("/{election_slug}", response_class=HTMLResponse)
def get_election_detail(
    request: Request,
    election_slug: str,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Get election details page by slug"""
    # Find election by name (case-insensitive) or by ID
    election = None
    
    # Try to find by slug (matching the creation method)
    all_elections = session.exec(select(Election)).all()
    for e in all_elections:
        if create_slug(e.name) == election_slug:
            election = e
            break
    
    # Fallback: try to parse as ID
    if not election:
        try:
            election_id = int(election_slug)
            election = session.get(Election, election_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="Election not found")
    
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Get positions for this election
    positions = session.exec(
        select(Position).where(Position.election_id == election.id)
    ).all()
    
    return templates.TemplateResponse("admin/election/election_detail.html", {
        "request": request,
        "election": election,
        "positions": positions,
        "admin": current_admin
    })

# ─────────────────────────────────────────────────────────────
# ROUTE 4: Get election details (JSON API)
# ─────────────────────────────────────────────────────────────
@router.get("/api/{election_id}", response_model=ElectionResponse)
def get_election_api(
    election_id: int,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Get election details as JSON (for API)"""
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    return ElectionResponse.from_orm(election) # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 5: Update election (draft state only)
# ─────────────────────────────────────────────────────────────
@router.put("/{election_id}", response_model=ElectionResponse)
def update_election(
    election_id: int,
    data: ElectionUpdate,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Update election (only in DRAFT state)"""
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Only super admin can edit
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Can only edit in DRAFT state
    if election.state != ElectionState.DRAFT:
        raise HTTPException(status_code=400, detail="Can only edit elections in DRAFT state")
    
    # Update fields
    if data.name:
        election.name = data.name
    if data.type:
        election.type = data.type
    if data.start_datetime:
        election.start_datetime = data.start_datetime
    if data.end_datetime:
        election.end_datetime = data.end_datetime
    
    session.add(election)
    session.commit()
    session.refresh(election)
    
    return ElectionResponse.from_orm(election) # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 6: Delete election (draft state only)
# ─────────────────────────────────────────────────────────────
@router.delete("/{election_id}")
def delete_election(
    election_id: int,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Delete election (only in DRAFT state)"""
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Only super admin can delete
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Can only delete in DRAFT state
    if election.state != ElectionState.DRAFT:
        raise HTTPException(status_code=400, detail="Can only delete elections in DRAFT state")
    
    session.delete(election)
    session.commit()
    
    return {"message": "Election deleted successfully"}

# Add these imports at the top
from app.models.models import Position # type: ignore

# ... existing code ...

# ─────────────────────────────────────────────────────────────
# ROUTE 7: Add Position to Election
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}/positions", response_model=dict, status_code=201)
def add_position( # type: ignore
    election_id: int,
    data: PositionCreate,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Add a position to an election (draft state only)"""
    # Verify super admin access
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Get election
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Can only add positions to draft elections
    if election.state != ElectionState.DRAFT:
        raise HTTPException(status_code=400, detail="Can only add positions to draft elections")
    
    # Validate gender restriction
    valid_genders = ["All", "Male", "Female", "Other", "Male-Female"]
    if data.gender_restriction not in valid_genders:
        raise HTTPException(status_code=400, detail=f"Invalid gender restriction. Must be one of: {', '.join(valid_genders)}")
    
    # If series_id is provided, verify it exists
    if data.series_id:
        series = session.get(Series, data.series_id)
        if not series:
            raise HTTPException(status_code=404, detail="Series not found")
    
    # Create position
    position = Position(
        election_id=election_id,
        name=data.name,
        gender_restriction=data.gender_restriction,
        series_id=data.series_id,
        department=data.department,
        is_hardcoded=False,
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(position)
    session.commit()
    session.refresh(position)
    
    # Log to AuditLog
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="add_position",
        target_type="position",
        target_id=position.id, # type: ignore
        details=f"Added position '{position.name}' to election '{election.name}'"
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "id": position.id,
        "name": position.name,
        "gender_restriction": position.gender_restriction,
        "series_id": position.series_id,
        "department": position.department,
        "message": "Position added successfully"
    } # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 8: Get Positions for Election
# ─────────────────────────────────────────────────────────────
@router.get("/{election_id}/positions", response_model=list)
def get_election_positions(
    election_id: int,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Get all positions for an election"""
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    positions = session.exec(
        select(Position).where(Position.election_id == election_id)
    ).all()
    
    return positions # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 9: Update Position
# ─────────────────────────────────────────────────────────────
@router.put("/{election_id}/positions/{position_id}", response_model=dict)
def update_position( # type: ignore
    election_id: int,
    position_id: int,
    data: PositionUpdate,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Update a position (draft election only)"""
    # Verify super admin access
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Get election and position
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    position = session.get(Position, position_id)
    if not position or position.election_id != election_id:
        raise HTTPException(status_code=404, detail="Position not found in this election")
    
    # Can only edit positions in draft elections
    if election.state != ElectionState.DRAFT:
        raise HTTPException(status_code=400, detail="Can only edit positions in draft elections")
    
    # Update fields
    if data.name:
        position.name = data.name
    if data.gender_restriction:
        position.gender_restriction = data.gender_restriction
    if data.series_id is not None:
        position.series_id = data.series_id
    if data.department is not None:
        position.department = data.department
    
    session.add(position)
    session.commit()
    session.refresh(position)
    
    return {"message": "Position updated successfully", "position_id": position.id} # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 10: Delete Position
# ─────────────────────────────────────────────────────────────
@router.delete("/{election_id}/positions/{position_id}")
def delete_position(
    election_id: int,
    position_id: int,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Delete a position (draft election only)"""
    # Verify super admin access
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Get election and position
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    position = session.get(Position, position_id)
    if not position or position.election_id != election_id:
        raise HTTPException(status_code=404, detail="Position not found in this election")
    
    # Can only delete positions in draft elections
    if election.state != ElectionState.DRAFT:
        raise HTTPException(status_code=400, detail="Can only delete positions in draft elections")
    
    session.delete(position)
    session.commit()
    
    return {"message": "Position deleted successfully"}