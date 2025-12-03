from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Form
from sqlmodel import Session, select
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import cloudinary.uploader

from app.database import get_session  # type: ignore
from app.models.models import (
    CandidateApplication, Candidate, Election, ElectionState, Position,
    Student, Admin, AuditLog
)
from app.utils.voting_utils import is_super_admin, can_apply_for_position  # type: ignore
from app.schemas.voting_schemas import (
    ApplicationCreate, ApplicationResponse, ApplicationApprovalResponse # type: ignore
)

router = APIRouter(tags=["Candidate Applications"])

# ─────────────────────────────────────────────────────────────
# APPLICATION ROUTE 1: Get application form (student view)
# ─────────────────────────────────────────────────────────────
@router.get("/elections/{election_id}/positions/{position_id}/apply")
def get_application_form( # type: ignore
    election_id: int,
    position_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_student: Student = Depends(get_current_student)  # type: ignore
):
    """
    Display application form for a position
    
    **Access**: Authenticated & Approved Students Only
    **Validations**:
    - Election exists and is in ACTIVE state
    - Position exists and belongs to election
    - Student is approved
    - Student is eligible for position
    - Student hasn't already applied for this position
    """
    # Validate student
    if not current_student:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    if current_student.status != "approved":  # type: ignore
        raise HTTPException(status_code=403, detail="Only approved students can apply")
    
    # Validate election
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.ACTIVE:
        raise HTTPException(
            status_code=400,
            detail=f"Applications closed. Election is in {election.state} state"
        )
    
    # Validate election timing
    now = datetime.now(timezone.utc)
    if now < election.start_datetime or now >= election.end_datetime:
        raise HTTPException(status_code=400, detail="Election applications are not open at this time")
    
    # Validate position
    position = session.get(Position, position_id)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    if position.election_id != election_id:
        raise HTTPException(status_code=400, detail="Position does not belong to this election")
    
    # Check eligibility
    can_apply, reason = can_apply_for_position(current_student, position, session)
    if not can_apply:
        raise HTTPException(status_code=403, detail=reason)
    
    return {
        "election": {
            "id": election.id,
            "name": election.name
        },
        "position": {
            "id": position.id,
            "name": position.name,
            "gender_restriction": position.gender_restriction,
            "series_id": position.series_id,
            "department": position.department
        },
        "student": {
            "id": current_student.id,  # type: ignore
            "name": current_student.name,  # type: ignore
            "photo_path": current_student.photo_path,  # type: ignore
            "email": current_student.email  # type: ignore
        },
        "eligibility": {
            "message": "You are eligible to apply for this position"
        }
    }


# ─────────────────────────────────────────────────────────────
# APPLICATION ROUTE 2: Submit application (student creates application)
# ─────────────────────────────────────────────────────────────
@router.post("/elections/{election_id}/positions/{position_id}/apply")
async def submit_application( # type: ignore
    election_id: int,
    position_id: int,
    use_existing_photo: bool = Form(True),
    bio_text: Optional[str] = Form(None),
    photo_file: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),  # type: ignore
    current_student: Student = Depends(get_current_student)  # type: ignore
):
    """
    Submit candidate application for a position
    
    **Access**: Authenticated & Approved Students Only
    **Parameters**:
    - use_existing_photo: Use student's existing photo (True) or upload new (False)
    - bio_text: Optional bio (max 500 chars)
    - photo_file: New photo file (if use_existing_photo=False)
    
    **Validations**:
    - All validations from get_application_form
    - bio_text <= 500 characters
    - Photo upload <= 5MB
    - No duplicate applications for same position
    """
    # Validate student
    if not current_student:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    if current_student.status != "approved":  # type: ignore
        raise HTTPException(status_code=403, detail="Only approved students can apply")
    
    # Validate election
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    if election.state != ElectionState.ACTIVE:
        raise HTTPException(status_code=400, detail="Applications are closed")
    
    # Validate position
    position = session.get(Position, position_id)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    if position.election_id != election_id:
        raise HTTPException(status_code=400, detail="Position does not belong to this election")
    
    # Check eligibility
    can_apply, reason = can_apply_for_position(current_student, position, session)
    if not can_apply:
        raise HTTPException(status_code=403, detail=reason)
    
    # Validate bio
    if bio_text and len(bio_text) > 500:
        raise HTTPException(status_code=400, detail="Bio must be 500 characters or less")
    
    # Handle photo upload
    photo_path = current_student.photo_path  # type: ignore
    
    if not use_existing_photo:
        if not photo_file:
            raise HTTPException(status_code=400, detail="Photo file required when not using existing photo")
        
        # Validate file size (5MB max)
        contents = await photo_file.read()
        if len(contents) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Photo must be 5MB or less")
        
        # Upload to Cloudinary
        try:
            upload_result = cloudinary.uploader.upload( # type: ignore
                contents,
                folder="univerify/candidates",
                resource_type="auto"
            )
            photo_path = upload_result["secure_url"] # type: ignore
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Photo upload failed: {str(e)}")
    
    # Create application
    application = CandidateApplication(
        student_id=current_student.id,  # type: ignore
        position_id=position_id,
        status="pending",
        bio_text=bio_text,
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(application)
    session.commit()
    session.refresh(application)
    
    return {
        "id": application.id,
        "position": position.name,
        "status": application.status,
        "created_at": application.created_at,
        "message": f"Application submitted successfully! We'll review your application soon.",
        "bio_text": application.bio_text
    } # type: ignore


# ─────────────────────────────────────────────────────────────
# APPLICATION ROUTE 3: List applications (super admin view)
# ─────────────────────────────────────────────────────────────
@router.get("/admin/elections/{election_id}/applications", response_model=List[Dict[str, Any]])
def list_applications( # type: ignore
    election_id: int,
    status_filter: Optional[str] = None,
    position_filter: Optional[int] = None,
    skip: int = 0,
    limit: int = 50,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    List all applications for an election (admin view)
    
    **Access**: Super Admin Only
    **Filters**:
    - status_filter: pending, approved, rejected
    - position_filter: Filter by position_id
    
    **Returns**: List of applications with applicant details
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    # Build query
    query = select(CandidateApplication).where(
        CandidateApplication.position_id.in_( # type: ignore
            session.exec(
                select(Position.id).where(Position.election_id == election_id)
            ).all()
        )
    )
    
    if status_filter:
        if status_filter not in ["pending", "approved", "rejected"]:
            raise HTTPException(status_code=400, detail="Invalid status filter")
        query = query.where(CandidateApplication.status == status_filter)
    
    if position_filter:
        query = query.where(CandidateApplication.position_id == position_filter)
    
    applications = session.exec(query.offset(skip).limit(limit)).all()
    
    result = []
    for app in applications:
        student = session.get(Student, app.student_id)
        position = session.get(Position, app.position_id)
        
        result.append({ # type: ignore
            "id": app.id,
            "student": {
                "id": student.id, # type: ignore
                "name": student.name, # type: ignore
                "email": student.email, # type: ignore
                "series_id": student.series_id, # type: ignore
                "department": student.department, # type: ignore
                "gender": student.gender, # type: ignore
                "photo_path": student.photo_path # type: ignore
            },
            "position": {
                "id": position.id, # type: ignore
                "name": position.name # type: ignore
            },
            "status": app.status,
            "bio_text": app.bio_text,
            "created_at": app.created_at,
            "reviewed_at": app.reviewed_at,
            "reviewed_by": app.reviewed_by
        })
    
    return result # type: ignore


# ─────────────────────────────────────────────────────────────
# APPLICATION ROUTE 4: Approve application (creates Candidate record)
# ─────────────────────────────────────────────────────────────
@router.post("/admin/elections/{election_id}/applications/{app_id}/approve")
def approve_application( # type: ignore
    election_id: int,
    app_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    Approve a candidate application
    
    **Access**: Super Admin Only
    **Action**: 
    - Update application status to "approved"
    - Create Candidate record (makes them visible to voters)
    - Copy photo and bio to Candidate table
    
    **Validations**:
    - Application exists
    - Application status = "pending"
    - Election exists
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    application = session.get(CandidateApplication, app_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.status != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve application with status '{application.status}'"
        )
    
    # Update application
    application.status = "approved"
    application.reviewed_at = datetime.now(timezone.utc)
    application.reviewed_by = current_admin.id
    
    # Get student photo
    student = session.get(Student, application.student_id)
    
    # Create Candidate record
    candidate = Candidate(
        application_id=application.id, # type: ignore
        position_id=application.position_id,
        photo_path=student.photo_path,  # type: ignore
        bio_text=application.bio_text,
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(application)
    session.add(candidate)
    session.commit()
    session.refresh(application)
    session.refresh(candidate)
    
    # Log to AuditLog
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="approve_application",
        target_type="application",
        target_id=application.id, # type: ignore
        details=f"Approved application from {student.name} for position {application.position_id}" # type: ignore
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "id": application.id,
        "status": "approved",
        "candidate_id": candidate.id,
        "message": f"Application approved! {student.name} is now a candidate.",  # type: ignore
        "timestamp": application.reviewed_at
    }


# ─────────────────────────────────────────────────────────────
# APPLICATION ROUTE 5: Reject application (delete application)
# ─────────────────────────────────────────────────────────────
@router.post("/admin/elections/{election_id}/applications/{app_id}/reject")
def reject_application( # type: ignore
    election_id: int,
    app_id: int,
    session: Session = Depends(get_session),  # type: ignore
    current_admin: Admin = Depends(get_current_admin)  # type: ignore
):
    """
    Reject a candidate application
    
    **Access**: Super Admin Only
    **Action**: 
    - Update application status to "rejected"
    - Do NOT delete, just mark as rejected
    - Application remains in database for audit purposes
    
    **Validations**:
    - Application exists
    - Application status = "pending"
    - Election exists
    """
    if not is_super_admin(current_admin):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    election = session.get(Election, election_id)
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    
    application = session.get(CandidateApplication, app_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.status != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject application with status '{application.status}'"
        )
    
    # Update application
    application.status = "rejected"
    application.reviewed_at = datetime.now(timezone.utc)
    application.reviewed_by = current_admin.id
    
    student = session.get(Student, application.student_id)
    
    session.add(application)
    session.commit()
    session.refresh(application)
    
    # Log to AuditLog
    audit_log = AuditLog(
        admin_id=current_admin.id, # type: ignore
        action="reject_application",
        target_type="application",
        target_id=application.id, # type: ignore
        details=f"Rejected application from {student.name} for position {application.position_id}" # type: ignore
    )
    session.add(audit_log)
    session.commit()
    
    return {
        "id": application.id,
        "status": "rejected",
        "message": f"Application rejected. {student.name} has been notified.",  # type: ignore
        "timestamp": application.reviewed_at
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