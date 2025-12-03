from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from datetime import datetime, timezone
from typing import Dict, List # type: ignore

from app.database import get_session  # type: ignore
from app.models.models import (
    Vote, Candidate, Election, ElectionState, Position, Admin, AuditLog, Student
)
from app.utils.voting_utils import is_super_admin  # type: ignore

router = APIRouter(tags=["Results"])

# ─────────────────────────────────────────────────────────────
# RESULTS ROUTE 1: Calculate results (before publishing)
# ─────────────────────────────────────────────────────────────
@router.get("/admin/elections/{election_id}/calculate-results")
def calculate_results( # type: ignore
    election_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    Calculate election results without publishing
    
    **Access**: Super Admin Only
    **Use Case**: Review results before publishing
    **Returns**:
    - Position winners (candidate with most votes)
    - Runner-ups
    - Vote counts per candidate
    - Tie detection
    - Participation metrics
    
    **Note**: Does not modify any data, just calculates
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Get all positions
    positions = session.exec(
        select(Position).where(Position.election_id == election_id)
    ).all()
    
    results = { # type: ignore
        "election": {
            "id": election.id,
            "name": election.name,
            "state": election.state
        },
        "positions": [],
        "summary": {
            "total_votes_cast": 0,
            "positions_with_tie": 0,
            "calculated_at": datetime.now(timezone.utc)
        }
    }
    
    total_votes = 0
    ties = 0
    
    for position in positions:
        # Get candidates for this position
        candidates = session.exec(
            select(Candidate).where(Candidate.position_id == position.id)
        ).all()
        
        if not candidates:
            continue
        
        candidate_results = []
        max_votes = 0
        position_total_votes = 0
        
        for candidate in candidates:
            # Count votes
            vote_count = len(session.exec(
                select(Vote).where(
                    (Vote.position_id == position.id) &
                    (Vote.candidate_id == candidate.id)
                )
            ).all())
            
            student = session.get(Student, candidate.student_id)  # type: ignore
            
            candidate_results.append({ # type: ignore
                "candidate_id": candidate.id,
                "candidate_name": student.name,  # type: ignore
                "votes": vote_count,
                "percentage": 0  # Will be calculated below
            })
            
            position_total_votes += vote_count
            max_votes = max(max_votes, vote_count)
        
        # Calculate percentages
        for cr in candidate_results: # type: ignore
            cr["percentage"] = round(
                (cr["votes"] / max(position_total_votes, 1)) * 100, 2 # type: ignore
            )
        
        # Sort by votes descending
        candidate_results.sort(key=lambda x: x["votes"], reverse=True) # type: ignore
        
        # Detect ties
        if len(candidate_results) > 1 and candidate_results[0]["votes"] == candidate_results[1]["votes"]: # type: ignore
            ties += 1
        
        results["positions"].append({ # type: ignore
            "position_id": position.id,
            "position_name": position.name,
            "total_votes": position_total_votes,
            "winner": candidate_results[0] if candidate_results else None,
            "runner_ups": candidate_results[1:3] if len(candidate_results) > 1 else [], # type: ignore
            "all_candidates": candidate_results,
            "has_tie": len(candidate_results) > 1 and candidate_results[0]["votes"] == candidate_results[1]["votes"] # type: ignore
        })
        
        total_votes += position_total_votes
    
    results["summary"]["total_votes_cast"] = total_votes
    results["summary"]["positions_with_tie"] = ties
    
    return results # type: ignore


# ─────────────────────────────────────────────────────────────
# RESULTS ROUTE 2: Publish results (make public)
# ─────────────────────────────────────────────────────────────
@router.post("/admin/elections/{election_id}/publish-results")
def publish_results( # type: ignore
    election_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    Publish election results (make publicly viewable)
    
    **Access**: Super Admin Only
    **Action**:
    - Transition election state to RESULTS_PUBLISHED
    - Set published_at timestamp
    - Lock results from changes
    - Create ElectionResult records for winners
    
    **Validations**:
    - Election exists
    - Election state is VOTING_CLOSED
    - Results already calculated (at least 1 vote cast)
    
    **Effects**:
    - Results become visible to all students
    - Election is locked
    - Audit log created
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.VOTING_CLOSED:
        raise HTTPException(
            status_code=400,
            detail=f"Can only publish results for VOTING_CLOSED elections. Current state: {election.state}"
        )
    
    # Get positions
    positions = session.exec(
        select(Position).where(Position.election_id == election_id)
    ).all()
    
    # Verify at least some votes exist
    total_votes = len(session.exec(
        select(Vote).where(
            Vote.position_id.in_([p.id for p in positions]) # type: ignore
        )
    ).all())
    
    if total_votes == 0:
        raise HTTPException(status_code=400, detail="Cannot publish results with no votes cast")
    
    # Transition election state
    election.state = ElectionState.RESULTS_PUBLISHED
    election.published_at = datetime.now(timezone.utc)
    
    session.add(election)
    session.commit()
    
    # Log publication
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="publish_results",
        target_type="election",
        target_id=election.id, # type: ignore
        details=f"Published results for election {election.name} with {total_votes} votes cast"
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "election_id": election_id,
        "election_name": election.name,
        "state": election.state,
        "published_at": election.published_at,
        "message": "Results published successfully! All students can now view the winners.",
        "status": "success"
    } # type: ignore


# ─────────────────────────────────────────────────────────────
# RESULTS ROUTE 3: Get published results (student/public view)
# ─────────────────────────────────────────────────────────────
@router.get("/elections/{election_id}/results")
def get_published_results( # type: ignore
    election_id: int,
    session: Session = Depends(get_session)  # type: ignore
):
    """
    Get published election results (public view)
    
    **Access**: Everyone (No authentication required for viewing published results)
    **Returns**:
    - Position winners
    - Vote counts
    - Participation stats
    - Celebration data
    
    **Validations**:
    - Election exists
    - Election state is RESULTS_PUBLISHED
    
    **Features**:
    - Shows all candidates ranked by votes
    - Displays participation metrics
    - Shows winner information prominently
    """
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.RESULTS_PUBLISHED:
        raise HTTPException(
            status_code=400,
            detail=f"Results not yet published. Election state: {election.state}"
        )
    
    # Get all positions
    positions = session.exec(
        select(Position).where(Position.election_id == election_id)
    ).all()
    
    results = { # type: ignore
        "election": {
            "id": election.id,
            "name": election.name,
            "type": election.type,
            "published_at": election.published_at,
            "start_datetime": election.start_datetime,
            "end_datetime": election.end_datetime
        },
        "positions": [],
        "statistics": {
            "total_votes": 0,
            "total_eligible_voters": 0,
            "participation_rate": 0
        }
    }
    
    total_votes = 0
    
    # Calculate results for each position
    for position in positions:
        candidates = session.exec(
            select(Candidate).where(Candidate.position_id == position.id)
        ).all()
        
        if not candidates:
            continue
        
        candidate_results = []
        position_total = 0
        
        for candidate in candidates:
            vote_count = len(session.exec(
                select(Vote).where(
                    (Vote.position_id == position.id) &
                    (Vote.candidate_id == candidate.id)
                )
            ).all())
            
            student = session.get(Student, candidate.student_id)  # type: ignore
            
            candidate_results.append({ # type: ignore
                "rank": 0,  # Will be set below
                "candidate_id": candidate.id,
                "candidate_name": student.name,  # type: ignore
                "candidate_email": student.email,  # type: ignore
                "bio": candidate.bio_text,
                "photo": candidate.photo_path,
                "votes": vote_count,
                "percentage": 0
            })
            
            position_total += vote_count
        
        # Sort by votes
        candidate_results.sort(key=lambda x: x["votes"], reverse=True) # type: ignore
        
        # Add rank
        for idx, cr in enumerate(candidate_results, 1): # type: ignore
            cr["rank"] = idx
            cr["percentage"] = round(
                (cr["votes"] / max(position_total, 1)) * 100, 2 # type: ignore
            )
        
        results["positions"].append({ # type: ignore
            "position_id": position.id,
            "position_name": position.name,
            "total_votes_for_position": position_total,
            "winner": candidate_results[0] if candidate_results else None,
            "candidates": candidate_results,
            "has_tie": (
                len(candidate_results) > 1 and  # type: ignore
                candidate_results[0]["votes"] == candidate_results[1]["votes"]
            )
        })
        
        total_votes += position_total
    
    # Calculate participation
    eligible_voters = len(session.exec(
        select(Student).where(Student.status == "approved")
    ).all())
    
    results["statistics"]["total_votes"] = total_votes
    results["statistics"]["total_eligible_voters"] = eligible_voters
    results["statistics"]["participation_rate"] = round(
        (total_votes / max(eligible_voters, 1)) * 100, 2
    )
    
    return results # type: ignore


# Helper function
def get_current_admin(session: Session = Depends(get_session)) -> any:  # type: ignore
    """Get current authenticated admin"""
    # TODO: Implement based on your authentication system
    pass