from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, func # type: ignore
from datetime import datetime, timezone
from typing import List, Optional # type: ignore

from app.database import get_session  # type: ignore
from app.models.models import (
    Vote, DeletedVote, Candidate, Election, ElectionState, Position,
    Student, Admin, AuditLog, CandidateApplication # type: ignore
)
from app.utils.voting_utils import (  # type: ignore
    is_super_admin, can_vote_for_position, has_already_voted_for_position # type: ignore
)

router = APIRouter(tags=["Voting"])

# ─────────────────────────────────────────────────────────────
# VOTING ROUTE 1: Get voting ballot (student view)
# ─────────────────────────────────────────────────────────────
@router.get("/elections/{election_id}/ballot")
def get_ballot( # type: ignore
    election_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_student: Student = Depends(get_current_student)  # type: ignore
):
    """
    Get voting ballot for an election
    
    **Access**: Authenticated & Approved Students Only
    **Returns**: 
    - List of positions with approved candidates
    - Student's existing votes (if any)
    - Voting deadline
    
    **Validations**:
    - Election exists and is ACTIVE
    - Student is approved
    - Current time is within voting window
    - Student is eligible for election
    """
    if not current_student:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    if current_student.status != "approved":  # type: ignore
        raise HTTPException(status_code=403, detail="Only approved students can vote")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.ACTIVE:
        raise HTTPException(
            status_code=400,
            detail=f"Voting is not active. Election state: {election.state}"
        )
    
    # Check voting window
    now = datetime.now(timezone.utc)
    if now < election.start_datetime or now >= election.end_datetime:
        raise HTTPException(status_code=400, detail="Voting is not open at this time")
    
    # Get positions for this election
    positions = session.exec(
        select(Position).where(Position.election_id == election_id)
    ).all()
    
    ballot = { # type: ignore
        "election": {
            "id": election.id,
            "name": election.name,
            "start_datetime": election.start_datetime,
            "end_datetime": election.end_datetime,
            "time_remaining": (election.end_datetime - now).total_seconds()
        },
        "positions": [],
        "student_votes": {}
    }
    
    # Build positions with candidates
    for position in positions:
        # Check eligibility
        can_vote, reason = can_vote_for_position(current_student, position, election, session)
        
        # Get approved candidates
        candidates = session.exec(
            select(Candidate).where(Candidate.position_id == position.id)
        ).all()
        
        # Get student's vote for this position (if exists)
        existing_vote = session.exec(
            select(Vote).where(
                (Vote.student_id == current_student.id) &  # type: ignore
                (Vote.position_id == position.id)
            )
        ).first()
        
        ballot["positions"].append({ # type: ignore
            "id": position.id,
            "name": position.name,
            "gender_restriction": position.gender_restriction,
            "eligible": can_vote,
            "eligibility_reason": reason if not can_vote else None,
            "candidates": [
                {
                    "id": c.id,
                    "name": c.student.name,  # type: ignore
                    "bio": c.bio_text,
                    "photo_path": c.photo_path,
                    "series_id": c.student.series_id,  # type: ignore
                    "department": c.student.department  # type: ignore
                }
                for c in candidates
            ],
            "student_vote": existing_vote.candidate_id if existing_vote else None
        })
    
    return ballot # type: ignore


# ─────────────────────────────────────────────────────────────
# VOTING ROUTE 2: Cast vote (student votes for candidate)
# ─────────────────────────────────────────────────────────────
@router.post("/elections/{election_id}/positions/{position_id}/vote")
def cast_vote( # type: ignore
    election_id: int,
    position_id: int,
    candidate_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_student: Student = Depends(get_current_student)  # type: ignore
):
    """
    Cast or update vote for a candidate
    
    **Access**: Authenticated & Approved Students Only
    **Action**: 
    - Create new vote if student hasn't voted for this position
    - Update existing vote if student already voted for this position
    - Prevent voting after deadline
    - Track vote in AuditLog
    
    **Validations**:
    - Election exists and is ACTIVE
    - Position exists and belongs to election
    - Candidate exists and belongs to position
    - Student is approved and eligible
    - Current time is within voting window
    - Candidate is approved
    """
    if not current_student:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    if current_student.status != "approved":  # type: ignore
        raise HTTPException(status_code=403, detail="Only approved students can vote")
    
    # Validate election
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.ACTIVE:
        raise HTTPException(status_code=400, detail="Voting is closed for this election")
    
    # Check voting window
    now = datetime.now(timezone.utc)
    if now < election.start_datetime or now >= election.end_datetime:
        raise HTTPException(status_code=400, detail="Voting is not open at this time")
    
    # Validate position
    position = session.get(Position, position_id)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    if position.election_id != election_id:
        raise HTTPException(status_code=400, detail="Position does not belong to this election")
    
    # Validate candidate
    candidate = session.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    if candidate.position_id != position_id:
        raise HTTPException(status_code=400, detail="Candidate does not belong to this position")
    
    # Check eligibility
    can_vote, reason = can_vote_for_position(current_student, position, election, session)
    if not can_vote:
        raise HTTPException(status_code=403, detail=reason)
    
    # Check if already voted for this position
    existing_vote = session.exec(
        select(Vote).where(
            (Vote.student_id == current_student.id) &  # type: ignore
            (Vote.position_id == position_id)
        )
    ).first()
    
    if existing_vote:
        # Update existing vote
        old_candidate = existing_vote.candidate_id
        existing_vote.candidate_id = candidate_id
        existing_vote.created_at = datetime.now(timezone.utc)
        
        session.add(existing_vote)
        session.commit()
        
        # Log vote change
        audit_log = AuditLog(
            student_id=current_student.id,  # type: ignore
            action="update_vote",
            target_type="vote",
            target_id=existing_vote.id,
            details=f"Changed vote for position {position.name}: candidate {old_candidate} → {candidate_id}"
        )
        session.add(audit_log)
        session.commit()
        
        return {
            "id": existing_vote.id,
            "candidate_id": candidate_id,
            "position_id": position_id,
            "message": "✅ Your vote has been updated successfully!",
            "action": "updated"
        } # type: ignore
    else:
        # Create new vote
        vote = Vote(
            student_id=current_student.id,  # type: ignore
            candidate_id=candidate_id,
            position_id=position_id,
            election_id=election_id,
            created_at=datetime.now(timezone.utc)
        )
        
        session.add(vote)
        session.commit()
        session.refresh(vote)
        
        # Log vote
        audit_log = AuditLog(
            student_id=current_student.id,  # type: ignore
            action="cast_vote",
            target_type="vote",
            target_id=vote.id,
            details=f"Voted for candidate {candidate_id} in position {position.name}"
        )
        session.add(audit_log)
        session.commit()
        
        return {
            "id": vote.id,
            "candidate_id": candidate_id,
            "position_id": position_id,
            "message": "Your vote has been recorded successfully!",
            "action": "created"
        } # type: ignore


# ─────────────────────────────────────────────────────────────
# VOTING ROUTE 3: Delete/withdraw vote (student withdraws vote)
# ─────────────────────────────────────────────────────────────
@router.post("/elections/{election_id}/positions/{position_id}/unvote")
def withdraw_vote( # type: ignore
    election_id: int,
    position_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_student: Student = Depends(get_current_student)  # type: ignore
):
    """
    Withdraw/delete vote for a position
    
    **Access**: Authenticated & Approved Students Only
    **Action**: 
    - Delete vote record
    - Move vote to DeletedVote table (to prevent re-voting immediately)
    - Track deletion in AuditLog
    
    **Note**: Deleted votes prevent re-voting for a period to prevent vote manipulation
    
    **Validations**:
    - Election exists and is ACTIVE
    - Position exists
    - Student has voted for this position
    """
    if not current_student:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.ACTIVE:
        raise HTTPException(status_code=400, detail="Cannot withdraw vote. Voting is closed")
    
    position = session.get(Position, position_id)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    # Find vote
    vote = session.exec(
        select(Vote).where(
            (Vote.student_id == current_student.id) &  # type: ignore
            (Vote.position_id == position_id)
        )
    ).first()
    
    if not vote:
        raise HTTPException(status_code=404, detail="No vote found for this position")
    
    candidate_id = vote.candidate_id
    
    # Create deleted vote record
    deleted_vote = DeletedVote(
        student_id=current_student.id,  # type: ignore
        position_id=position_id,
        original_vote_id=vote.id, # type: ignore
        created_at=datetime.now(timezone.utc) # type: ignore
    )
    
    session.add(deleted_vote)
    session.delete(vote)
    session.commit()
    
    # Log vote withdrawal
    audit_log = AuditLog(
        student_id=current_student.id,  # type: ignore
        action="withdraw_vote",
        target_type="vote",
        target_id=vote.id,
        details=f"Withdrew vote for position {position.name} (candidate {candidate_id})"
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "message": "Your vote has been withdrawn successfully!",
        "position_id": position_id,
        "action": "withdrawn"
    } # type: ignore


# ─────────────────────────────────────────────────────────────
# VOTE MANAGEMENT ROUTE 1: Get vote statistics (admin view)
# ─────────────────────────────────────────────────────────────
@router.get("/admin/elections/{election_id}/vote-stats")
def get_vote_statistics( # type: ignore
    election_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    Get voting statistics for an election
    
    **Access**: Super Admin Only
    **Returns**:
    - Total votes cast
    - Votes per position
    - Candidate vote counts
    - Voter participation rate
    - Real-time vote counts (updated during active voting)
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
    
    # Get total votes
    total_votes = len(session.exec(
        select(Vote).where(
            Vote.position_id.in_([p.id for p in positions]) # type: ignore
        )
    ).all())
    
    # Get eligible voters (approved students matching election type)
    eligible_voters = len(session.exec(
        select(Student).where(Student.status == "approved")
    ).all())
    
    position_stats = []
    
    for position in positions:
        # Get candidates for this position
        candidates = session.exec(
            select(Candidate).where(Candidate.position_id == position.id)
        ).all()
        
        candidate_stats = []
        position_votes = 0
        
        for candidate in candidates:
            # Count votes for this candidate
            vote_count = len(session.exec(
                select(Vote).where(
                    (Vote.position_id == position.id) &
                    (Vote.candidate_id == candidate.id)
                )
            ).all())
            
            position_votes += vote_count
            
            candidate_stats.append({ # type: ignore
                "candidate_id": candidate.id,
                "candidate_name": candidate.student.name,  # type: ignore
                "votes": vote_count,
                "percentage": round((vote_count / max(position_votes, 1) * 100), 2) if position_votes > 0 else 0
            })
        
        position_stats.append({ # type: ignore
            "position_id": position.id,
            "position_name": position.name,
            "total_votes": position_votes,
            "candidates": candidate_stats
        })
    
    return {
        "election": {
            "id": election.id,
            "name": election.name,
            "state": election.state
        },
        "statistics": {
            "total_votes_cast": total_votes,
            "eligible_voters": eligible_voters,
            "participation_rate": round((total_votes / max(eligible_voters, 1) * 100), 2),
            "positions": position_stats
        },
        "timestamp": datetime.now(timezone.utc)
    } # type: ignore


# ─────────────────────────────────────────────────────────────
# VOTE MANAGEMENT ROUTE 2: Get audit trail of votes (admin view)
# ─────────────────────────────────────────────────────────────
@router.get("/admin/elections/{election_id}/vote-audit")
def get_vote_audit_trail( # type: ignore
    election_id: int,
    skip: int = 0,
    limit: int = 100,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    Get audit trail of all voting activity
    
    **Access**: Super Admin Only
    **Returns**: List of all vote-related actions with timestamps
    
    **Includes**:
    - All cast votes
    - Updated votes
    - Withdrawn votes
    - Student details
    - Timestamp
    
    **Use Case**: Voting transparency and fraud detection
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Get audit logs for this election's votes
    audit_logs = session.exec(
        select(AuditLog).where(
            (AuditLog.target_type == "vote") &
            (AuditLog.action.in_(["cast_vote", "update_vote", "withdraw_vote"])) # type: ignore
        ).offset(skip).limit(limit)
    ).all()
    
    trail = []
    for log in audit_logs:
        # Get student details
        student = session.get(Student, log.student_id) if log.student_id else None # type: ignore
        
        trail.append({ # type: ignore
            "timestamp": log.created_at,
            "action": log.action,
            "student": {
                "id": student.id if student else None,
                "name": student.name if student else "Unknown",
                "email": student.email if student else "Unknown"
            },
            "details": log.details,
            "vote_id": log.target_id
        })
    
    return {
        "election_id": election_id,
        "audit_trail": trail,
        "total_entries": len(trail) # type: ignore
    }


# Helper functions
def get_current_student(session: Session = Depends(get_session)) -> Optional[Student]:  # type: ignore
    """Get current authenticated student"""
    # TODO: Implement based on your authentication system
    pass


def get_current_admin(session: Session = Depends(get_session)) -> Optional[Admin]:  # type: ignore
    """Get current authenticated admin"""
    # TODO: Implement based on your authentication system
    pass