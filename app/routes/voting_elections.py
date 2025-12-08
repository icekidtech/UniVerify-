from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlmodel import Session, select
from datetime import datetime, timezone
from typing import List, Optional

from app.database import get_session # type: ignore
from app.models.models import Election, ElectionState, Admin, AuditLog, Position, Candidate, Series, CandidateApplication
from app.utils.voting_utils import is_super_admin # type: ignore
from app.schemas.voting_schemas import ElectionCreate, ElectionUpdate, ElectionResponse, PositionCreate, PositionUpdate # type: ignore

router = APIRouter(prefix="/admin/elections", tags=["Elections"])

# ─────────────────────────────────────────────────────────────
# DEPENDENCY: Get current admin from session
# ─────────────────────────────────────────────────────────────
def get_current_admin(request: Request, session: Session = Depends(get_session)): # type: ignore
    """Get current admin from session"""
    admin_id = request.session.get("admin_id")
    
    if not admin_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    admin = session.get(Admin, admin_id)
    if not admin:
        raise HTTPException(status_code=401, detail="Admin not found")
    
    return admin

# ─────────────────────────────────────────────────────────────
# ROUTE 1: List all elections (with pagination & filtering)
# ─────────────────────────────────────────────────────────────
@router.get("", response_model=List[ElectionResponse])
def list_elections( # type: ignore
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin), # type: ignore
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    state: Optional[str] = None
):
    """
    List all elections with optional filtering by state
    
    **Access**: Super Admin Only
    **Query Parameters**:
    - skip: Pagination offset (default: 0)
    - limit: Number of elections per page (default: 10, max: 100)
    - state: Filter by state (draft, active, voting_closed, results_published)
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    query = select(Election).offset(skip).limit(limit)
    
    if state:
        if state not in [s.value for s in ElectionState]:
            raise HTTPException(status_code=400, detail="Invalid election state")
        query = select(Election).where(Election.state == state).offset(skip).limit(limit)
    
    elections = session.exec(query).all()
    
    return [
        ElectionResponse(
            **{**e.model_dump(), 'position_count': len(e.positions), 'vote_count': len(e.votes)} # type: ignore
        )
        for e in elections
    ] # type: ignore


# ─────────────────────────────────────────────────────────────
# ROUTE 2: Get election details
# ─────────────────────────────────────────────────────────────
@router.get("/{election_id}", response_model=ElectionResponse)
def get_election( # type: ignore
    election_id: int,
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Get detailed information about an election
    
    **Access**: Super Admin Only
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    return ElectionResponse(
        **{**election.model_dump(), 'position_count': len(election.positions), 'vote_count': len(election.votes)} # type: ignore
    ) # type: ignore


# ─────────────────────────────────────────────────────────────
# ROUTE 3: Create new election (draft state)
# ─────────────────────────────────────────────────────────────
@router.post("", response_model=ElectionResponse, status_code=201)
def create_election( # type: ignore
    data: ElectionCreate, # type: ignore
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Create a new election in DRAFT state
    
    **Access**: Super Admin Only
    **Validations**:
    - start_datetime must be before end_datetime
    - name must not be empty
    - type must be 'series' or 'departmental'
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    # Validate datetime
    if data.start_datetime >= data.end_datetime: # type: ignore
        raise HTTPException(
            status_code=400,
            detail="start_datetime must be before end_datetime"
        )
    
    # Validate type
    if data.type not in ["series", "departmental"]: # type: ignore
        raise HTTPException(
            status_code=400,
            detail="type must be 'series' or 'departmental'"
        )
    
    # Create election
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
    
    return ElectionResponse(
        **{**election.model_dump(), 'position_count': 0, 'vote_count': 0} # type: ignore
    ) # type: ignore


# ─────────────────────────────────────────────────────────────
# ROUTE 4: Update election (draft state only)
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}", response_model=ElectionResponse)
def update_election( # type: ignore
    election_id: int,
    data: ElectionUpdate, # type: ignore
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Update election details
    
    **Access**: Super Admin Only
    **Restrictions**: Only elections in DRAFT state can be edited
    **Editable Fields**: name, type, start_datetime, end_datetime
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Only allow editing draft elections
    if election.state != ElectionState.DRAFT:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot edit election in {election.state} state. Only draft elections can be edited."
        )
    
    # Validate datetime if provided
    start_dt = data.start_datetime or election.start_datetime # type: ignore
    end_dt = data.end_datetime or election.end_datetime # type: ignore
    
    if start_dt >= end_dt:
        raise HTTPException(
            status_code=400,
            detail="start_datetime must be before end_datetime"
        )
    
    # Update fields
    old_data = election.model_dump()
    if data.name: # type: ignore
        election.name = data.name # type: ignore
    if data.type: # type: ignore
        election.type = data.type # type: ignore
    if data.start_datetime: # type: ignore
        election.start_datetime = data.start_datetime # type: ignore
    if data.end_datetime: # type: ignore
        election.end_datetime = data.end_datetime # type: ignore
    
    session.add(election)
    session.commit()
    session.refresh(election)
    
    # Log to AuditLog
    changes = {k: v for k, v in election.model_dump().items() if old_data.get(k) != v}
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="update_election",
        target_type="election",
        target_id=election.id, # type: ignore
        details=f"Updated election {election_id}: {changes}"
    )
    session.add(audit_log)
    session.commit()
    
    return ElectionResponse(
        **{**election.model_dump(), 'position_count': len(election.positions), 'vote_count': len(election.votes)} # type: ignore
    ) # type: ignore


# ─────────────────────────────────────────────────────────────
# ROUTE 5: Delete election (draft state only)
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}/delete")
def delete_election(
    election_id: int,
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Delete an election
    
    **Access**: Super Admin Only
    **Restrictions**: Only elections in DRAFT state can be deleted
    **Cascade**: Deletes all positions, applications, and votes
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Only allow deleting draft elections
    if election.state != ElectionState.DRAFT:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete election in {election.state} state. Only draft elections can be deleted."
        )
    
    # Log deletion
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="delete_election",
        target_type="election",
        target_id=election.id, # type: ignore
        details=f"Deleted election: {election.name} (cascade deleted {len(election.positions)} positions, {len(election.applications)} applications, {len(election.votes)} votes)"
    )
    session.add(audit_log)
    
    session.delete(election)
    session.commit()
    
    return {"message": f"Election {election_id} deleted successfully", "status": "success"}


# ─────────────────────────────────────────────────────────────
# ROUTE 6: Transition election state
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}/state")
def transition_election_state( # type: ignore
    election_id: int,
    new_state: str,
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Transition election state through the workflow
    
    **Access**: Super Admin Only
    **Valid Flow**: draft → active → voting_closed → results_published
    **Validations**:
    - draft → active: At least 1 position must exist with approved candidates
    - active → voting_closed: Manual transition
    - voting_closed → results_published: Manual transition
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Validate state transition
    valid_transitions = {
        ElectionState.DRAFT: [ElectionState.ACTIVE],
        ElectionState.ACTIVE: [ElectionState.VOTING_CLOSED],
        ElectionState.VOTING_CLOSED: [ElectionState.RESULTS_PUBLISHED],
    }
    
    if election.state not in valid_transitions:
        raise HTTPException(status_code=400, detail=f"Invalid current state: {election.state}")
    
    if new_state not in [s.value for s in valid_transitions.get(election.state, [])]: # type: ignore
        raise HTTPException(
            status_code=400,
            detail=f"Invalid transition from {election.state} to {new_state}"
        )
    
    # Additional validation for draft → active
    if election.state == ElectionState.DRAFT and new_state == ElectionState.ACTIVE:
        if not election.positions:
            raise HTTPException(
                status_code=400,
                detail="Cannot activate election without positions"
            )
        
        # Check if each position has at least one approved candidate
        for position in election.positions:
            candidate_count = session.exec(
                select(Candidate).where(Candidate.position_id == position.id)
            ).all()
            if not candidate_count:
                raise HTTPException(
                    status_code=400,
                    detail=f"Position '{position.name}' has no approved candidates"
                )
    
    # Check if transitioning to voting_closed past end_datetime
    if election.state == ElectionState.ACTIVE and new_state == ElectionState.VOTING_CLOSED:
        now = datetime.now(timezone.utc)
        if now > election.end_datetime:
            # Warning but allow transition
            pass
    
    # Perform transition
    old_state = election.state
    election.state = ElectionState(new_state)
    
    # Set published_at if transitioning to results_published
    if new_state == ElectionState.RESULTS_PUBLISHED:
        election.published_at = datetime.now(timezone.utc)
    
    session.add(election)
    session.commit()
    
    # Log state transition
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="transition_election_state",
        target_type="election",
        target_id=election.id, # type: ignore
        details=f"Transitioned state: {old_state} → {new_state}"
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "message": f"Election transitioned from {old_state} to {new_state}",
        "status": "success",
        "election_id": election_id,
        "new_state": new_state
    } # type: ignore


# ═════════════════════════════════════════════════════════════
# POSITION MANAGEMENT ROUTES (4 routes)
# ═════════════════════════════════════════════════════════════

# ─────────────────────────────────────────────────────────────
# POSITION ROUTE 1: Add position to election
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}/positions", response_model=dict, status_code=201)
def add_position( # type: ignore
    election_id: int,
    data: "PositionCreate", # type: ignore
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Add a new position to an election
    
    **Access**: Super Admin Only
    **Restrictions**: Election must be in DRAFT state
    **Validations**:
    - Position name is required
    - gender_restriction must be valid: All, Male, Female, Other, Male-Female
    - series_id must exist (if provided)
    - department must be valid (if provided)
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Only allow adding positions to draft elections
    if election.state != ElectionState.DRAFT:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot add positions to election in {election.state} state. Only draft elections accept new positions."
        )
    
    # Validate gender restriction
    valid_genders = ["All", "Male", "Female", "Other", "Male-Female"]
    if data.gender_restriction not in valid_genders: # type: ignore
        raise HTTPException(
            status_code=400,
            detail=f"Invalid gender_restriction. Must be one of: {', '.join(valid_genders)}"
        )
    
    # Validate series_id if provided
    if data.series_id: # type: ignore
        series = session.get(Series, data.series_id) # type: ignore
        if not series:
            raise HTTPException(status_code=400, detail="Invalid series_id")
    
    # Create position
    position = Position(
        election_id=election_id,
        name=data.name, # type: ignore
        gender_restriction=data.gender_restriction, # type: ignore
        series_id=data.series_id, # type: ignore
        department=data.department, # type: ignore
        is_hardcoded=data.is_hardcoded or False, # type: ignore
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(position)
    session.commit()
    session.refresh(position)
    
    # Log to AuditLog
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="create_position",
        target_type="position",
        target_id=position.id, # type: ignore
        details=f"Added position '{position.name}' to election {election_id}"
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "id": position.id,
        "name": position.name,
        "gender_restriction": position.gender_restriction,
        "series_id": position.series_id,
        "department": position.department,
        "is_hardcoded": position.is_hardcoded,
        "created_at": position.created_at,
        "message": f"Position '{position.name}' added successfully"
    } # type: ignore


# ─────────────────────────────────────────────────────────────
# POSITION ROUTE 2: List positions for an election
# ─────────────────────────────────────────────────────────────
@router.get("/{election_id}/positions")
def list_positions( # type: ignore
    election_id: int,
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    List all positions for an election with candidate counts
    
    **Access**: Super Admin Only
    **Returns**: List of positions with metadata
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    positions = session.exec(
        select(Position).where(Position.election_id == election_id)
    ).all()
    
    result = []
    for pos in positions:
        # Count approved candidates
        candidate_count = session.exec(
            select(Candidate).where(Candidate.position_id == pos.id)
        ).all()
        
        # Count applications
        app_count = session.exec(
            select(CandidateApplication).where(CandidateApplication.position_id == pos.id)
        ).all()
        
        result.append({ # type: ignore
            "id": pos.id,
            "name": pos.name,
            "gender_restriction": pos.gender_restriction,
            "series_id": pos.series_id,
            "department": pos.department,
            "is_hardcoded": pos.is_hardcoded,
            "candidate_count": len(candidate_count),
            "application_count": len(app_count),
            "created_at": pos.created_at
        })
    
    return result # type: ignore


# ─────────────────────────────────────────────────────────────
# POSITION ROUTE 3: Update position (draft election only)
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}/positions/{position_id}")
def update_position( # type: ignore
    election_id: int,
    position_id: int,
    data: "PositionUpdate", # type: ignore
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Update position details
    
    **Access**: Super Admin Only
    **Restrictions**: Election must be in DRAFT state
    **Editable Fields**: name, gender_restriction, series_id, department
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.DRAFT:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot edit positions in {election.state} election. Only draft elections allow edits."
        )
    
    position = session.get(Position, position_id)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    if position.election_id != election_id:
        raise HTTPException(status_code=400, detail="Position does not belong to this election")
    
    # Validate gender restriction if provided
    if data.gender_restriction: # type: ignore
        valid_genders = ["All", "Male", "Female", "Other", "Male-Female"]
        if data.gender_restriction not in valid_genders: # type: ignore
            raise HTTPException(
                status_code=400,
                detail=f"Invalid gender_restriction. Must be one of: {', '.join(valid_genders)}"
            )
    
    # Validate series_id if provided
    if data.series_id: # type: ignore
        series = session.get(Series, data.series_id) # type: ignore
        if not series:
            raise HTTPException(status_code=400, detail="Invalid series_id")
    
    # Update fields
    old_data = position.model_dump() # type: ignore
    if data.name: # type: ignore
        position.name = data.name # type: ignore
    if data.gender_restriction: # type: ignore
        position.gender_restriction = data.gender_restriction # type: ignore
    if data.series_id is not None: # type: ignore
        position.series_id = data.series_id # type: ignore
    if data.department is not None: # type: ignore
        position.department = data.department # type: ignore
    
    session.add(position)
    session.commit()
    session.refresh(position)
    
    # Log to AuditLog
    changes = {k: v for k, v in position.model_dump().items() if old_data.get(k) != v}
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="update_position",
        target_type="position",
        target_id=position.id, # type: ignore
        details=f"Updated position {position_id}: {changes}"
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "id": position.id,
        "name": position.name, # type: ignore
        "gender_restriction": position.gender_restriction, # type: ignore
        "series_id": position.series_id, # type: ignore
        "department": position.department, # type: ignore
        "is_hardcoded": position.is_hardcoded,
        "message": "Position updated successfully"
    }


# ─────────────────────────────────────────────────────────────
# POSITION ROUTE 4: Delete position (draft election only)
# ─────────────────────────────────────────────────────────────
@router.post("/{election_id}/positions/{position_id}/delete")
def delete_position( # type: ignore
    election_id: int,
    position_id: int,
    session: Session = Depends(get_session), # type: ignore
    current_admin: Admin = Depends(get_current_admin) # type: ignore
):
    """
    Delete a position from an election
    
    **Access**: Super Admin Only
    **Restrictions**: Election must be in DRAFT state
    **Cascade**: Deletes all applications, candidates, and votes for this position
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.DRAFT:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete positions from {election.state} election. Only draft elections allow deletions."
        )
    
    position = session.get(Position, position_id)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    if position.election_id != election_id:
        raise HTTPException(status_code=400, detail="Position does not belong to this election")
    
    # Count cascade deletes
    app_count = len(position.applications)
    candidate_count = len(position.candidates)
    vote_count = len(position.votes)
    
    position_name = position.name
    
    # Log deletion
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="delete_position",
        target_type="position",
        target_id=position.id, # type: ignore
        details=f"Deleted position '{position_name}' (cascade: {app_count} applications, {candidate_count} candidates, {vote_count} votes)"
    )
    session.add(audit_log)
    
    session.delete(position)
    session.commit()
    
    return {
        "message": f"Position '{position_name}' deleted successfully",
        "cascade_deleted": {
            "applications": app_count,
            "candidates": candidate_count,
            "votes": vote_count
        },
        "status": "success"
    } # type: ignore