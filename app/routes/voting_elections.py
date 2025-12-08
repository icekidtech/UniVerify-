from fastapi import APIRouter, Depends, HTTPException, Query, Request # type: ignore
from sqlmodel import Session, select
from datetime import datetime, timezone
from typing import List, Optional # type: ignore
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.database import get_session # type: ignore
from app.models.models import Election, ElectionState, Admin, AuditLog, Position, Candidate, Series, CandidateApplication # type: ignore
from app.utils.voting_utils import is_super_admin # type: ignore
from app.schemas.voting_schemas import ElectionCreate, ElectionUpdate, ElectionResponse, PositionCreate, PositionUpdate # type: ignore

router = APIRouter(prefix="/admin/elections", tags=["Elections"])

templates = Jinja2Templates(directory="templates")

# ─────────────────────────────────────────────────────────────
# DEPENDENCY: Get current admin from session
# ─────────────────────────────────────────────────────────────
def get_current_admin(request: Request, session: Session = Depends(get_session)): # type: ignore
    """Get current admin from JWT token (not session)"""
    # Get token from cookies (same method as main.py uses)
    token = request.cookies.get("admin_token")
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Verify token (use the verify_token function from main.py or import it)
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
# ROUTE 3: Get election details
# ─────────────────────────────────────────────────────────────
@router.get("/{election_id}", response_model=ElectionResponse)
def get_election(
    election_id: int,
    session: Session = Depends(get_session),
    current_admin: Admin = Depends(get_current_admin)
):
    """Get election details"""
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    return ElectionResponse.from_orm(election) # type: ignore

# ─────────────────────────────────────────────────────────────
# ROUTE 4: Update election (draft state only)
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
# ROUTE 5: Delete election (draft state only)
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