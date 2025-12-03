"""
Voting system utility functions for validation and permission checks
"""

from datetime import datetime, timezone
from typing import Optional # type: ignore
from sqlmodel import Session, select

def is_super_admin(admin) -> bool: # type: ignore
    """
    Check if admin has super admin role
    
    Args:
        admin: Admin object
        
    Returns:
        bool: True if super admin, False otherwise
    """
    return admin is not None and admin.role == "super_admin" # type: ignore


def can_apply_for_position(student, position, session: Session) -> tuple[bool, str]: # type: ignore
    """
    Check if student can apply for a position
    
    Args:
        student: Student object
        position: Position object
        session: Database session
        
    Returns:
        tuple: (can_apply, reason_if_not)
    """
    from app.models.models import CandidateApplication
    
    # Check student is approved
    if student.status != "approved": # type: ignore
        return False, "Only approved students can apply for positions"
    
    # Check gender eligibility
    if position.gender_restriction != "All": # type: ignore
        allowed_genders = position.gender_restriction.split("-") # type: ignore
        if student.gender not in allowed_genders: # type: ignore
            return False, f"Your gender does not match the position's eligibility criteria"
    
    # Check series eligibility (if applicable)
    if position.series_id and student.series_id != position.series_id: # type: ignore
        return False, "You don't belong to the required series for this position"
    
    # Check department eligibility (if applicable)
    if position.department and student.department != position.department: # type: ignore
        return False, "You don't belong to the required department for this position"
    
    # Check for duplicate application
    query = select(CandidateApplication).where(
        (CandidateApplication.student_id == student.id) & # type: ignore
        (CandidateApplication.position_id == position.id) # type: ignore
    )
    existing = session.exec(query).first()
    if existing:
        return False, "You have already applied for this position"
    
    return True, ""


def can_vote_for_position(student, position, election, session: Session) -> tuple[bool, str]: # type: ignore
    """
    Check if student can vote for a position
    
    Args:
        student: Student object
        position: Position object
        election: Election object
        session: Database session
        
    Returns:
        tuple: (can_vote, reason_if_not)
    """
    from app.models.models import Vote, DeletedVote
    
    # Check student is approved
    if student.status != "approved": # type: ignore
        return False, "Only approved students can vote"
    
    # Check election is active
    if election.state != "active": # type: ignore
        return False, f"Election is {election.state}, voting is not available" # type: ignore
    
    # Check current time is within voting window
    now = datetime.now(timezone.utc)
    if now < election.start_datetime: # type: ignore
        return False, "Voting has not started yet"
    if now >= election.end_datetime: # type: ignore
        return False, "Voting has ended"
    
    # Check gender eligibility
    if position.gender_restriction != "All": # type: ignore
        allowed_genders = position.gender_restriction.split("-") # type: ignore
        if student.gender not in allowed_genders: # type: ignore
            return False, f"Your gender does not match this position's eligibility"
    
    # Check series eligibility (if applicable)
    if position.series_id and student.series_id != position.series_id: # type: ignore
        return False, "You don't belong to the required series for this position"
    
    # Check department eligibility (if applicable)
    if position.department and student.department != position.department: # type: ignore
        return False, "You don't belong to the required department for this position"
    
    # Check if already voted
    query = select(Vote).where(
        (Vote.student_id == student.id) & # type: ignore
        (Vote.position_id == position.id) # type: ignore
    )
    existing_vote = session.exec(query).first()
    if existing_vote:
        return False, "You have already voted for this position"
    
    # Check if vote was deleted (prevent re-voting)
    query = select(DeletedVote).where(
        (DeletedVote.student_id == student.id) & # type: ignore
        (DeletedVote.position_id == position.id) # type: ignore
    )
    deleted_vote = session.exec(query).first()
    if deleted_vote:
        return False, "You cannot vote again after a previous vote was removed for irregularities"
    
    return True, ""


def is_election_active(election) -> bool: # type: ignore
    """
    Check if election is currently active for voting
    
    Args:
        election: Election object
        
    Returns:
        bool: True if election is active and within voting window
    """
    from app.models.models import ElectionState
    
    if election.state != ElectionState.ACTIVE: # type: ignore
        return False
    
    now = datetime.now(timezone.utc)
    return election.start_datetime <= now < election.end_datetime # type: ignore


def has_already_voted_for_position(student, position, session: Session) -> bool: # type: ignore
    """
    Check if student has already voted for a position
    
    Args:
        student: Student object
        position: Position object
        session: Database session
        
    Returns:
        bool: True if student has voted, False otherwise
    """
    from app.models.models import Vote
    
    query = select(Vote).where(
        (Vote.student_id == student.id) & # type: ignore
        (Vote.position_id == position.id) # type: ignore
    )
    return session.exec(query).first() is not None


def has_already_applied_for_position(student, position, session: Session) -> bool: # type: ignore
    """
    Check if student has already applied for a position
    
    Args:
        student: Student object
        position: Position object
        session: Database session
        
    Returns:
        bool: True if student has applied, False otherwise
    """
    from app.models.models import CandidateApplication
    
    query = select(CandidateApplication).where(
        (CandidateApplication.student_id == student.id) & # type: ignore
        (CandidateApplication.position_id == position.id) # type: ignore
    )
    return session.exec(query).first() is not None


def is_results_published(election) -> bool: # type: ignore
    """
    Check if election results have been published
    
    Args:
        election: Election object
        
    Returns:
        bool: True if results published (published_at is set)
    """
    return election.published_at is not None # type: ignore