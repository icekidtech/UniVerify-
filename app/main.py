from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from sqlmodel import create_engine, Session, select
from app.models.models import Position, Student, WhatsAppGroup, AccessToken, Admin, AuditLog, Series, Election, Candidate
from app.config import settings
from passlib.context import CryptContext
from fastapi.responses import FileResponse # type: ignore
from fastapi.exceptions import RequestValidationError
from difflib import SequenceMatcher
import logging
import jwt
import time  # ← ADD THIS LINE
from datetime import datetime, timedelta, timezone
from typing import Optional
import secrets
import string
import user_agents  # type: ignore # Add to imports: pip install user-agents
import httpx # type: ignore
from io import BytesIO # type: ignore
from contextlib import asynccontextmanager
from sqlmodel import create_engine
from app.services.cloudinary_storage import cloudinary_storage  # ← NEW
from app.services.email_service import email_service  # Email notification service for normal user mails
from app.services.admin_email_service import admin_email_service  # Email notification service for admin mails
from app.services.brevo_email_service import brevo_email_service  # ← NEW
from sqlalchemy import event  # ← ADD THIS IMPORT
from sqlalchemy.pool import QueuePool  # ← ADD THIS IMPORT
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware  # ← ADD THIS
from app.routes.voting_elections import router as voting_router  # ← ADD THIS

# Enable debugging
logging.basicConfig(level=logging.DEBUG)

# Initialize engine globally with better connection handling
db_url = settings.get_database_url()

# IMPROVED ENGINE CONFIGURATION FOR RENDER
if "postgresql" in db_url or "postgres" in db_url:
    # For PostgreSQL on Render (production)
    engine = create_engine(
        db_url,
        echo=False,
        poolclass=QueuePool,
        pool_size=3,  # REDUCED from 5
        max_overflow=5,  # REDUCED from 10
        pool_pre_ping=True,
        pool_recycle=1800,  # REDUCED from 3600 (recycle every 30 min)
        connect_args={
            "connect_timeout": 10,
            "options": "-c statement_timeout=30000"  # 30 second timeout
        }
    )
    
    # Handle disconnection errors gracefully
    @event.listens_for(engine, "connect")
    def receive_connect(dbapi_conn, connection_record): # type: ignore
        connection_record.info['perf_counter'] = time.perf_counter() # type: ignore
    
    @event.listens_for(engine, "checkin")
    def receive_checkin(dbapi_conn, connection_record): # type: ignore
        total_time = time.perf_counter() - connection_record.info['perf_counter'] # type: ignore
        if total_time > 5:
            # Connection was held too long, close it
            dbapi_conn.close() # type: ignore
else:
    # For SQLite (local development)
    engine = create_engine(
        db_url,
        echo=False,
        connect_args={"check_same_thread": False}
    )

# Flag to track if DB is initialized
_db_initialized = False

@asynccontextmanager
async def lifespan(app): # type: ignore
    # Startup: Do minimal work (NO database calls)
    print(f"🔌 Database URL configured")
    yield
    # Shutdown: Cleanup if needed
    print("🛑 Shutting down")

app = FastAPI(title="UniVerify", debug=False, lifespan=lifespan) # type: ignore

# ← ADD THIS LINE RIGHT AFTER app initialization
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def generate_passcode(length: int = 12):
    """Generate a unique alphanumeric passcode"""
    characters = string.ascii_uppercase + string.digits
    passcode = ''.join(secrets.choice(characters) for _ in range(length))
    return passcode

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(
    data: dict[str, str], 
    expires_delta: Optional[timedelta] = None, 
    token_type: str = "student"
) -> str:
    to_encode: dict[str, str | int] = data.copy() # type: ignore
    to_encode["type"] = token_type
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": int(expire.timestamp())})
    encoded_jwt: str = jwt.encode(to_encode, settings.jwt_secret_key, algorithm="HS256")
    return encoded_jwt

def verify_token(token: str):
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

# ============= STUDENT ROUTES =============

@app.get("/")
async def landing_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request}) # type: ignore

@app.get("/register")
async def register_form(request: Request):
    return templates.TemplateResponse("register.html", {"request": request}) # type: ignore

@app.post("/register")
async def register(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    reg_number: str = Form(...),
    department: str = Form(...),
    gender: str = Form(...),
    photo: UploadFile = File(...),
    proof_of_admission: UploadFile = File(...),
):
    """Register student"""
    errors = []
    
    # NORMALIZE: Convert reg_number to uppercase
    reg_number = reg_number.upper().strip()
    gender = gender.strip()

    # Basic validations
    if not email.endswith("@gmail.com"):
        errors.append("Email must be from gmail.com domain.") # type: ignore
    if department not in ["Software Engineering", "Computer Science", "Information Systems", "Data Science", "Cybersecurity"]:
        errors.append("Invalid department.") # type: ignore
    if gender not in ["Male", "Female", "Other"]:
        errors.append("Invalid gender selection.") # type: ignore
    if not photo.filename or not photo.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
        errors.append("Photo must be PNG or JPEG.") # type: ignore
    
    # NEW: Validate proof of admission
    if not proof_of_admission.filename:
        errors.append("Proof of admission is required.") # type: ignore
    elif not proof_of_admission.filename.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg')):
        errors.append("Proof of admission must be PDF, PNG, or JPEG.") # type: ignore
    
    # Read file contents
    photo_content = await photo.read()
    admission_content = await proof_of_admission.read()
    
    if len(photo_content) > 2 * 1024 * 1024:
        errors.append("Photo size must be less than 2MB.") # type: ignore
    
    # NEW: Validate admission file size
    if len(admission_content) > 5 * 1024 * 1024:
        errors.append("Proof of admission must be less than 5MB.") # type: ignore
    
    if not phone or len(phone.replace('+', '').replace(' ', '')) < 10:
        errors.append("Phone number must be valid.") # type: ignore

    if errors:
        return templates.TemplateResponse("register.html", {"request": request, "errors": errors}) # type: ignore # type: ignore

    with Session(engine) as session:
        # Check exact matches
        if session.exec(select(Student).where(Student.reg_number == reg_number)).first():
            errors.append("Registration number already exists.") # type: ignore
        if session.exec(select(Student).where(Student.email == email)).first():
            errors.append("Email already exists.") # type: ignore
        if session.exec(select(Student).where(Student.phone == phone)).first():
            errors.append("Phone number already exists.") # type: ignore

        if errors:
            return templates.TemplateResponse("register.html", {"request": request, "errors": errors}) # type: ignore

        # Fuzzy match name + department
        existing_students = session.exec(select(Student)).all()
        for student in existing_students:
            if SequenceMatcher(None, name.lower(), student.name.lower()).ratio() > 0.85 and department == student.department:
                errors.append("Potential duplicate: similar name and department found.") # type: ignore
                break

        if errors:
            return templates.TemplateResponse("register.html", {"request": request, "errors": errors}) # type: ignore

        # Upload PHOTO to Cloudinary
        print(f"📤 Uploading photo to Cloudinary for {reg_number}...")
        sanitized_reg = reg_number.replace('/', '_').replace('\\', '_')
        file_ext = photo.filename.split('.')[-1].lower() # type: ignore
        photo_filename = f"{sanitized_reg}_photo_{int(datetime.now(timezone.utc).timestamp())}.{file_ext}"
        
        photo_url = cloudinary_storage.upload_photo(
            photo_content,
            photo_filename,
            reg_number
        )
        
        if not photo_url:
            errors.append("Failed to upload photo to Cloudinary. Please try again.") # type: ignore
            return templates.TemplateResponse("register.html", {"request": request, "errors": errors}) # type: ignore

        # NEW: Upload PROOF OF ADMISSION to Cloudinary
        print(f"📤 Uploading proof of admission to Cloudinary for {reg_number}...")
        admission_ext = proof_of_admission.filename.split('.')[-1].lower() # type: ignore
        admission_filename = f"{sanitized_reg}_admission_{int(datetime.now(timezone.utc).timestamp())}.{admission_ext}"
        
        admission_url = cloudinary_storage.upload_document( # type: ignore
            admission_content,
            admission_filename,
            reg_number
        )
        
        if not admission_url:
            errors.append("Failed to upload proof of admission. Please try again.") # type: ignore
            return templates.TemplateResponse("register.html", {"request": request, "errors": errors})

        # Auto-assign series (keeping existing logic)
        from app.utils.utils import extract_series_from_reg_number, get_series_by_code
        series_code = extract_series_from_reg_number(reg_number)
        series = get_series_by_code(session, series_code)
        
        if not series:
            errors.append(f"Series {series_code} not found. Please contact admin.") # type: ignore
            return templates.TemplateResponse("register.html", {"request": request, "errors": errors}) # type: ignore

        # Generate passcode
        passcode = generate_passcode()
        
        # CREATE STUDENT WITH GENDER AND ADMISSION PROOF
        student = Student(
            name=name,
            email=email,
            phone=phone,
            reg_number=reg_number,
            department=department,
            gender=gender,  # NEW
            photo_path=photo_url,
            proof_of_admission_path=admission_url, # type: ignore
            passcode=passcode,
            passcode_hash=hash_password(passcode),
            series_id=series.id
        )
        
        # ADD AND COMMIT IMMEDIATELY
        session.add(student)
        session.commit()
        session.refresh(student)
        
        print(f"✅ Student created: ID={student.id}, Email={email}, Gender={gender}")

    # Send registration email (keeping existing logic)
    email_sent = False
    try:
        print(f"📧 Sending registration email to {email}...")
        # CHANGE: Use send_welcome_email instead of send_registration_email
        email_sent = await brevo_email_service.send_welcome_email(email, name, passcode)
        if email_sent:
            print(f"✅ Registration email sent to {email}")
        else:
            print(f"⚠️ Failed to send registration email to {email}")
    except Exception as e:
        print(f"⚠️ Email error: {str(e)}")

    return templates.TemplateResponse(
        "register_success.html",
        {
            "request": request,
            "student": student,
            "name": name,
            "email": email,
            "passcode": passcode,
            "gender": gender,
            "email_sent": email_sent,
            "note": "If you don't receive the email, check your spam folder or contact support."
        }
    )

@app.get("/login")
async def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request}) # type: ignore

@app.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    reg_number: str = Form(...),
    passcode: str = Form(...),
):
    # NORMALIZE: Convert reg_number to uppercase
    reg_number = reg_number.upper().strip()
    
    with Session(engine) as session:
        student = session.exec(select(Student).where(
            Student.email == email,
            Student.reg_number == reg_number
        )).first()
        
        if not student:
            return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials or passcode."}) # type: ignore

        # NEW: Check hashed passcode if available, else check plaintext (migration)
        passcode_valid = False
        if student.passcode_hash:
            passcode_valid = verify_password(passcode, student.passcode_hash)
        else:
            passcode_valid = (student.passcode == passcode)
        
        if not passcode_valid:
            return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials or passcode."}) # type: ignore

        if student.status == "rejected":
            session.delete(student)
            session.commit()
            return templates.TemplateResponse("login.html", {"request": request, "error": "Your account has been rejected and deleted."}) # type: ignore

        # Create Access token for users
        access_token = create_access_token(data={"sub": str(student.id)}, expires_delta=timedelta(days=7), token_type="student")
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="access_token", value=access_token, httponly=True)
        return response

def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = verify_token(token)
    if not payload or payload.get("type") != "student":
        raise HTTPException(status_code=401, detail="Invalid token")
    user_id = int(payload["sub"])
    with Session(engine) as session:
        student = session.get(Student, user_id)
        if not student:
            raise HTTPException(status_code=401, detail="User not found")
        return student

@app.get("/dashboard")
async def dashboard(request: Request, current_user: Student = Depends(get_current_user)):
    links = []
    if current_user.status == "approved":
        with Session(engine) as session:
            # Get groups that match student's access level
            groups = session.exec(
                select(WhatsAppGroup).where(WhatsAppGroup.is_active == True)
            ).all()
            
            # Filter based on access level AND gender
            accessible_groups = []
            for group in groups:
                # Check ACCESS LEVEL (keep existing logic)
                can_access = False
                
                # Global access - show to everyone (if gender matches)
                if group.access_level == "global":
                    can_access = True
                # Series-specific access
                elif group.access_level == "series" and group.series_id == current_user.series_id:
                    can_access = True
                # Department-specific access
                elif group.access_level == "department" and group.series_id == current_user.series_id and group.department == current_user.department:
                    can_access = True
                
                # ✅ NEW: Check GENDER RESTRICTION (only if access_level already allows)
                if can_access:
                    if group.gender_restriction == "All":
                        pass  # All genders can access
                    elif group.gender_restriction == "Male":
                        can_access = (current_user.gender == "Male")
                    elif group.gender_restriction == "Female":
                        can_access = (current_user.gender == "Female")
                    elif group.gender_restriction == "Other":
                        can_access = (current_user.gender == "Other")
                    elif group.gender_restriction == "Male-Female":
                        can_access = (current_user.gender in ["Male", "Female"])
                
                if can_access:
                    accessible_groups.append(group) # type: ignore
            
            # Generate tokens for accessible groups (rest of logic stays same)
            for group in accessible_groups: # type: ignore
                existing_token = session.exec(select(AccessToken).where(
                    AccessToken.student_id == current_user.id,
                    AccessToken.group_id == group.id, # type: ignore
                    AccessToken.used == False
                )).first()
                
                now_utc = datetime.now(timezone.utc)
                
                # FIX: Handle both naive and aware datetimes
                token_valid = False
                if existing_token and existing_token.expires_at:
                    expires = existing_token.expires_at
                    # If naive, make it aware
                    if expires.tzinfo is None:
                        expires = expires.replace(tzinfo=timezone.utc)
                    token_valid = expires > now_utc
                
                if token_valid:
                    token = existing_token.token # type: ignore
                else:
                    token_data = {"student_id": current_user.id, "group_id": group.id} # type: ignore
                    token = jwt.encode(token_data, settings.jwt_secret_key, algorithm="HS256") # type: ignore
                    access_token = AccessToken(
                        student_id=current_user.id, # type: ignore
                        group_id=group.id, # type: ignore
                        token=token,
                        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
                    )
                    session.add(access_token)
                    session.commit()
                
                links.append({ # type: ignore
                    "name": group.name, # type: ignore
                    "description": group.description, # type: ignore
                    "icon_emoji": group.icon_emoji or "📱", # type: ignore
                    "url": f"/r/{token}"
                })

    return templates.TemplateResponse("dashboard.html", { # type: ignore
        "request": request,
        "user": current_user,
        "links": links
    })

@app.get("/r/{token}")
async def redirect_link(request: Request, token: str):
    """
    Secure WhatsApp group link redirect with device detection.
    - Desktop: Show error message
    - Mobile: Auto-launch WhatsApp or show instructions
    """
    try:
        payload = verify_token(token)
        if not payload or "student_id" not in payload or "group_id" not in payload:
            raise HTTPException(status_code=400, detail="Invalid token")
        
        student_id = payload["student_id"]  # type: ignore
        group_id = payload["group_id"]
        
        with Session(engine) as session:
            # Fetch token record
            token_obj = session.exec( # type: ignore
                select(AccessToken).where(AccessToken.token == token) # type: ignore
            ).first()
            
            if not token_obj or token_obj.used: # type: ignore
                return templates.TemplateResponse("redirect_error.html", { # type: ignore
                    "request": request,
                    "error_title": "Link Already Used",
                    "error_message": "This link has already been used. Please contact your admin for a new one.",
                    "error_code": "TOKEN_USED"
                })
            
            # ===== FIX: Handle datetime comparison =====
            now_utc = datetime.now(timezone.utc)
            expires_at = token_obj.expires_at
            
            # Make both datetimes timezone-aware for comparison
            if expires_at.tzinfo is None:
                # Naive datetime - assume UTC
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if now_utc.tzinfo is None:
                # This shouldn't happen, but just in case
                now_utc = now_utc.replace(tzinfo=timezone.utc)
            
            # Check token expiry
            if now_utc > expires_at:
                return templates.TemplateResponse("redirect_error.html", { # type: ignore
                    "request": request,
                    "error_title": "Link Expired",
                    "error_message": "This link has expired. Please request a new one from your admin.",
                    "error_code": "TOKEN_EXPIRED"
                })
            # ===== END FIX =====
            
            # Fetch group
            group = session.get(WhatsAppGroup, group_id)
            if not group:
                raise HTTPException(status_code=404, detail="Group not found")
            
            # Fetch student
            student = session.get(Student, student_id)
            if not student:
                raise HTTPException(status_code=404, detail="Student not found")
            
            # Device detection
            user_agent = request.headers.get("user-agent", "")
            ua = user_agents.parse(user_agent) # type: ignore
            
            is_mobile = ua.is_mobile # type: ignore
            is_tablet = ua.is_tablet # type: ignore
            device_type = ua.device.family  # type: ignore # e.g., "iPhone", "Android", "Other"
            os_type = ua.os.family  # type: ignore # e.g., "iOS", "Android", "Windows", etc.
            
            # Check if WhatsApp is available on mobile
            is_whatsapp_installed = "WhatsApp" in user_agent or "wv" in user_agent # type: ignore
            has_whatsapp_business = "WhatsApp" in user_agent  # type: ignore # More specific check possible
            
            # ===== DESKTOP/TABLET HANDLING =====
            if not is_mobile or is_tablet:
                return templates.TemplateResponse("redirect_desktop.html", { # type: ignore
                    "request": request,
                    "group_name": group.name,
                    "group_description": group.description,
                    "device_type": "desktop" if not is_tablet else "tablet"
                })
            
            # ===== MOBILE HANDLING =====
            # Mark token as used immediately
            token_obj.used = True
            token_obj.used_at = datetime.now(timezone.utc)
            session.add(token_obj)
            session.commit()
            
            # Log audit
            audit = AuditLog(
                admin_id=0,  # System action
                action="group_link_accessed",
                target_type="whatsapp_group",
                target_id=group.id,  # type: ignore
                details=f"Student {student.reg_number} accessed group {group.name} on {os_type}"
            )
            session.add(audit)
            session.commit()
            
            # Return mobile redirect page with WhatsApp deep link
            return templates.TemplateResponse("redirect_mobile.html", { # type: ignore
                "request": request,
                "group_name": group.name,
                "group_description": group.description,
                "original_link": group.original_link, # type: ignore
                "os_type": os_type,
                "device_type": device_type,
                "is_whatsapp_installed": is_whatsapp_installed,
                "student_name": student.name,
                "series_name": student.series_id  # Could join with Series table
            })
    
    except jwt.ExpiredSignatureError:
        return templates.TemplateResponse("redirect_error.html", { # type: ignore
            "request": request,
            "error_title": "Link Expired",
            "error_message": "This link has expired. Please request a new one.",
            "error_code": "TOKEN_EXPIRED"
        })
    except jwt.InvalidTokenError:
        return templates.TemplateResponse("redirect_error.html", { # type: ignore
            "request": request,
            "error_title": "Invalid Link",
            "error_message": "This link is invalid or corrupted.",
            "error_code": "INVALID_TOKEN"
        })
    except Exception as e:
        logging.error(f"Redirect error: {str(e)}")
        return templates.TemplateResponse("redirect_error.html", { # type: ignore
            "request": request,
            "error_title": "Something Went Wrong",
            "error_message": "An unexpected error occurred. Please try again or contact support.",
            "error_code": "SERVER_ERROR"
        })

# ============= ADMIN ROUTES =============

@app.get("/admin/login")
async def admin_login_form(request: Request):
    return templates.TemplateResponse("admin/login.html", {"request": request}) # type: ignore

@app.post("/admin/login")
async def admin_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    with Session(engine) as session:
        admin = session.exec(select(Admin).where(Admin.email == email, Admin.is_active == True)).first() # type: ignore
        
        if not admin or not verify_password(password, admin.password_hash): # type: ignore
            return templates.TemplateResponse("admin/login.html", {"request": request, "error": "Invalid email or password."}) # type: ignore

        admin_token = create_access_token(data={"sub": str(admin.id), "role": admin.role}, expires_delta=timedelta(days=30), token_type="admin")
        response = RedirectResponse(url="/admin/dashboard", status_code=303)
        response.set_cookie(key="admin_token", value=admin_token, httponly=True)
        return response

def get_current_admin(request: Request):
    token = request.cookies.get("admin_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = verify_token(token)
    if not payload or payload.get("type") != "admin":
        raise HTTPException(status_code=401, detail="Invalid token")
    admin_id = int(payload["sub"])
    
    # ADD RETRY LOGIC FOR STALE CONNECTIONS
    max_retries = 3
    last_error = None # type: ignore
    
    for attempt in range(max_retries):
        try:
            with Session(engine) as session:
                admin = session.get(Admin, admin_id)
                if not admin or not admin.is_active:
                    raise HTTPException(status_code=401, detail="Admin not found or inactive")
                return admin
        except Exception as e:
            last_error = e # type: ignore
            if attempt < max_retries - 1:
                import time
                time.sleep(0.5)  # Brief delay before retry
            else:
                raise HTTPException(status_code=500, detail="Database connection error")

@app.get("/admin/dashboard")
async def admin_dashboard(request: Request, current_admin: Admin = Depends(get_current_admin)):
    with Session(engine) as session:
        if current_admin.role == "super_admin":
            total_students = len(session.exec(select(Student)).all())
            pending_count = len(session.exec(select(Student).where(Student.status == "pending")).all())
            approved_count = len(session.exec(select(Student).where(Student.status == "approved")).all())
            rejected_count = len(session.exec(select(Student).where(Student.status == "rejected")).all())
        else:
            # Regular admin can only see their department/series
            students = session.exec(select(Student).where(
                Student.department == current_admin.department
            )).all()
            total_students = len(students)
            pending_count = len([s for s in students if s.status == "pending"])
            approved_count = len([s for s in students if s.status == "approved"])
            rejected_count = len([s for s in students if s.status == "rejected"])

        stats = {
            "total": total_students,
            "pending": pending_count,
            "approved": approved_count,
            "rejected": rejected_count
        }

    return templates.TemplateResponse("admin/dashboard.html", { # type: ignore # type: ignore
        "request": request,
        "admin": current_admin,
        "stats": stats
    })

@app.get("/admin/requests")
async def admin_requests(request: Request, current_admin: Admin = Depends(get_current_admin)):
    with Session(engine) as session:
        if current_admin.role == "super_admin":
            students = session.exec(select(Student).where(Student.status == "pending")).all()
        else:
            students = session.exec(select(Student).where(
                Student.status == "pending",
                Student.department == current_admin.department
            )).all()

    return templates.TemplateResponse("admin/users_request.html", { # type: ignore
        "request": request,
        "admin": current_admin,
        "students": students
    })

@app.post("/admin/approve/{student_id}")
async def approve_student(request: Request, student_id: int, current_admin: Admin = Depends(get_current_admin)): # type: ignore
    """Approve student registration and send email notification"""
    with Session(engine) as session:
        student = session.get(Student, student_id)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        # Permission check
        if current_admin.role == "admin" and student.department != current_admin.department:
            raise HTTPException(status_code=403, detail="Not authorized to approve this student")

        student.status = "approved"
        student.approved_at = datetime.now(timezone.utc)
        student.approved_by = current_admin.id

        audit = AuditLog(
            admin_id=current_admin.id,  # type: ignore
            action="approve",
            target_type="student",  # type: ignore
            target_id=student.id,   # type: ignore
            details=f"Approved student: {student.name} ({student.reg_number})"
        )
        session.add(audit)
        session.add(student)
        session.commit()
        session.refresh(student)

        # SEND APPROVAL EMAIL
        print(f"📧 Sending approval email to {student.email}...")
        email_sent = await brevo_email_service.send_approval_email(student.email, student.name)
        
        if email_sent:
            print(f"✅ Approval email sent to {student.email}")
        else:
            print(f"⚠️ Failed to send approval email to {student.email}")

        return {
            "success": True,
            "message": "Student approved successfully",
            "email_sent": email_sent
        } # type: ignore

@app.post("/admin/reject/{student_id}")
async def reject_student(request: Request, student_id: int, current_admin: Admin = Depends(get_current_admin)):
    with Session(engine) as session:
        student = session.get(Student, student_id)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        # Permission check - only super_admin can reject, or admin from same department
        if current_admin.role == "admin" and student.department != current_admin.department: # type: ignore
            raise HTTPException(status_code=403, detail="Not authorized to reject this student")

        student.status = "rejected"

        audit = AuditLog(
            admin_id=current_admin.id, # type: ignore
            action="reject",
            target_type="student",  # Add this
            target_id=student.id,  # Change from target_student_id # type: ignore
            details=f"Rejected student: {student.name} ({student.reg_number})"  # Add details
        )
        session.add(audit)
        session.commit()

    # Send rejection email
    email_sent = await brevo_email_service.send_rejection_email(student.email, student.name, reason) # type: ignore
    if email_sent:
        print(f"Rejection email sent to {student.email}")
    else:
        print(f"Failed to send rejection email to {student.email}")

    return RedirectResponse(url="/admin/requests", status_code=303)

@app.get("/admin/users")
async def admin_users(request: Request, current_admin: Admin = Depends(get_current_admin)):
    with Session(engine) as session:
        if current_admin.role == "super_admin":
            users = session.exec(select(Student)).all()
        else:
            users = session.exec(select(Student).where(
                Student.department == current_admin.department
            )).all()

    return templates.TemplateResponse("admin/users.html", { # type: ignore
        "request": request,
        "admin": current_admin,
        "users": users
    })

@app.get("/admin/users/{user_id}")
async def admin_user_detail(request: Request, user_id: int, current_admin: Admin = Depends(get_current_admin)):
    """View detailed user information and manage"""
    with Session(engine) as session:
        user = session.get(Student, user_id)
        
        if not user:
            return templates.TemplateResponse("error.html", { # pyright: ignore[reportUnknownMemberType]
                "request": request,
                "error": "User not found"
            })
        
        # Check if admin has permission
        if current_admin.role != "super_admin" and user.department != current_admin.department:
            return templates.TemplateResponse("error.html", { # pyright: ignore[reportUnknownMemberType]
                "request": request,
                "error": "Access denied"
            })
        
        return templates.TemplateResponse("admin/user_detail.html", { # pyright: ignore[reportUnknownMemberType]
            "request": request,
            "admin": current_admin,
            "user": user
        })

@app.post("/admin/users/{user_id}/delete")
async def admin_delete_user(request: Request, user_id: int, current_admin: Admin = Depends(get_current_admin)): # pyright: ignore[reportUnknownParameterType]
    """Delete a user"""
    with Session(engine) as session:
        user = session.get(Student, user_id)
        
        if not user:
            return {"success": False, "message": "User not found"} # type: ignore
        
        if current_admin.role != "super_admin" and user.department != current_admin.department:
            return {"success": False, "message": "Access denied"} # type: ignore
        
        session.delete(user)
        session.commit()
        
    return {"success": True, "message": "User deleted successfully"} # type: ignore

@app.post("/admin/users/{user_id}/update")
async def admin_update_user( # pyright: ignore[reportUnknownParameterType]
    request: Request,
    user_id: int,
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    current_admin: Admin = Depends(get_current_admin)
):
    """Update user details"""
    with Session(engine) as session:
        user = session.get(Student, user_id)
        
        if not user:
            return {"success": False, "message": "User not found"} # type: ignore
        
        if current_admin.role != "super_admin" and user.department != current_admin.department:
            return {"success": False, "message": "Access denied"} # type: ignore
        
        user.name = name
        user.email = email
        user.phone = phone
        session.add(user)
        session.commit()
        
    return {"success": True, "message": "User updated successfully"} # type: ignore

@app.post("/admin/users/{user_id}/regenerate-passcode")
async def admin_regenerate_user_passcode( # pyright: ignore[reportUnknownParameterType]
    request: Request,
    user_id: int,
    current_admin: Admin = Depends(get_current_admin)
):
    """Admin regenerate passcode for a user"""
    new_passcode = generate_passcode()
    
    with Session(engine) as session:
        user = session.get(Student, user_id)
        
        if not user:
            return {"success": False, "message": "User not found"} # type: ignore
        
        if current_admin.role != "super_admin" and user.department != current_admin.department:
            return {"success": False, "message": "Access denied"} # type: ignore
        
        # Hash the passcode before storing
        user.passcode_hash = hash_password(new_passcode)
        user.passcode = ""  # Clear plaintext for security
        session.add(user)
        session.commit()
        
        # Send email with new passcode
        print(f"📧 Sending new passcode email to {user.email}...")
        email_sent = await brevo_email_service.send_passcode_regeneration_email(
            user.email,
            user.name,
            new_passcode
        )  
        
        if email_sent:
            print(f"✅ Passcode regeneration email sent to {user.email}")
        else:
            print(f"⚠️ Failed to send passcode email to {user.email}")
        
        # RETURN: Include all necessary data for success display
        return {
            "success": True, 
            "message": "Passcode regenerated successfully",
            "passcode": new_passcode, 
            "email": user.email,
            "name": user.name,
            "email_sent": email_sent
        } # type: ignore

@app.get("/admin/logout")
async def admin_logout(request: Request):
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("admin_token")
    return response

@app.get("/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token")
    return response

@app.get("/logout-admin-to-student")
async def logout_admin_to_student(request: Request):
    """Log out admin and redirect to student login"""
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("admin_token")
    return response

# ADD THIS NEW ROUTE
@app.get("/logout-to-admin")
async def logout_to_admin(request: Request):
    """Log out student and redirect to admin login"""
    response = RedirectResponse(url="/admin/login", status_code=303)
    response.delete_cookie("access_token")
    return response

# ============= SETTINGS ROUTES (STUDENT & ADMIN) =============

@app.get("/settings")
async def settings_page(request: Request):
    """Display settings page for logged-in user"""
    # Try admin token first
    admin_token = request.cookies.get("admin_token")
    if admin_token:
        payload = verify_token(admin_token)
        if payload and payload.get("type") == "admin":
            admin_id = int(payload["sub"])
            with Session(engine) as session:
                admin = session.get(Admin, admin_id)
                if admin and admin.is_active:
                    return templates.TemplateResponse("settings.html", { # type: ignore
                        "request": request,
                        "user": admin,
                        "user_type": "admin",
                        "admin": admin  # ← Add this for base_admin.html compatibility
                    })
    
    # Fall back to student token
    student_token = request.cookies.get("access_token")
    if student_token:
        payload = verify_token(student_token)
        if payload and payload.get("type") == "student":
            user_id = int(payload["sub"])
            with Session(engine) as session:
                student = session.get(Student, user_id)
                if student:
                    return templates.TemplateResponse("settings.html", { # type: ignore
                        "request": request,
                        "user": student,
                        "user_type": "student"
                    })
    
    return RedirectResponse(url="/login", status_code=302)

@app.post("/settings/update")
async def update_settings( # type: ignore
    request: Request, 
    name: str = Form(...), 
    email: str = Form(...),
    phone: str = Form(None),
    gender: str = Form(None),  # Add this
    department: str = Form(None)
):
    """Update user settings for student or admin"""
    # Check admin token
    admin_token = request.cookies.get("admin_token")
    if admin_token:
        payload = verify_token(admin_token) # type: ignore
    with Session(engine) as session:
        student = session.get(Student, current_user.id) # type: ignore
        if student:
            student.passcode = new_passcode # type: ignore
            session.add(student)
            session.commit()
            
            # SEND EMAIL WITH NEW PASSCODE
            print(f"📧 Sending new passcode email to {student.email}...")
            email_sent = await email_service.send_passcode_regeneration_email(
                student.email,
                student.name,
                new_passcode # type: ignore
            )
            
            if email_sent:
                print(f"✅ Passcode regeneration email sent to {student.email}")
            else:
                print(f"⚠️ Failed to send passcode email to {student.email}")
            
            return {
                "success": True,
                "passcode": new_passcode, # type: ignore
                "email_sent": email_sent,
                "message": "New passcode generated and sent to your email"
            } # type: ignore
    
    return {"success": False, "message": "Error regenerating passcode"} # type: ignore

# ============= ADMIN MANAGEMENT ROUTES (SUPER ADMIN ONLY) =============

@app.get("/admin/manage-admins")
async def manage_admins(request: Request, current_admin: Admin = Depends(get_current_admin)):
    """Display admin management page (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super admins can access this page")

    with Session(engine) as session:
        admins = session.exec(select(Admin)).all() # type: ignore

    return templates.TemplateResponse("admin/manage_admins.html", {  # type: ignore
        "request": request,
        "admin": current_admin,
        "admins": admins,  # ← Add this variable
        "current_admin": current_admin
    })

@app.get("/admin/create-admin-page")
async def create_admin_page(request: Request, current_admin: Admin = Depends(get_current_admin)):
    """Display page to create admin from student (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super admins can create admins")
    
    return templates.TemplateResponse("admin/create_admin_from_student.html", { # type: ignore
        "request": request,
        "admin": current_admin
    })

@app.post("/admin/add-admin")
async def add_admin(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    department: str = Form(None),
    is_active: str = Form("true"),
    current_admin: Admin = Depends(get_current_admin)
):
    """Add new admin (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    if role not in ["admin", "super_admin"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    with Session(engine) as session:
        # Check if email exists
        if session.exec(select(Admin).where(Admin.email == email)).first():
            raise HTTPException(status_code=400, detail="Email already exists")

        new_admin = Admin(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role=role,
            department=department,
            is_active=is_active.lower() == "true"
        )
        session.add(new_admin)
        session.commit()

    return RedirectResponse(url="/admin/manage-admins", status_code=303)

@app.post("/admin/update-admin/{admin_id}")
async def update_admin(
    request: Request,
    admin_id: int,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(None),
    role: str = Form(...),
    department: str = Form(None),
    is_active: str = Form("true"),
    current_admin: Admin = Depends(get_current_admin)
):
    """Update admin details (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    with Session(engine) as session:
        admin = session.get(Admin, admin_id)
        if not admin:
            raise HTTPException(status_code=404, detail="Admin not found")

        admin.name = name
        admin.email = email
        admin.role = role
        admin.department = department
        admin.is_active = is_active.lower() == "true"
        
        if password:
            admin.password_hash = hash_password(password)

        session.add(admin)
        session.commit()

    return RedirectResponse(url="/admin/manage-admins", status_code=303)

@app.get("/admin/get-admin/{admin_id}")
async def get_admin_data(admin_id: int, current_admin: Admin = Depends(get_current_admin)) -> dict[str, str | int | bool]:
    """Fetch admin data for modal edit (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    with Session(engine) as session:
        admin = session.get(Admin, admin_id)
        if not admin:
            raise HTTPException(status_code=404, detail="Admin not found")

        return {
            "id": admin.id, # type: ignore
            "name": admin.name,
            "email": admin.email,
            "role": admin.role,
            "department": admin.department or "",
            "is_active": admin.is_active
        }

@app.post("/admin/toggle-admin-status/{admin_id}")
async def toggle_admin_status( # type: ignore
    request: Request,
    admin_id: int,
    current_admin: Admin = Depends(get_current_admin)
):
    """Toggle admin active/inactive status (super admin only) and send email notification"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    data = await request.json()
    new_status = data.get("is_active", True)
    
    with Session(engine) as session:
        admin = session.get(Admin, admin_id)
        if not admin:
            raise HTTPException(status_code=404, detail="Admin not found")

        if admin.id == current_admin.id:
            raise HTTPException(status_code=400, detail="Cannot change your own status")

        # Store old status for audit log
        old_status = admin.is_active # type: ignore
        admin.is_active = new_status
        session.add(admin)
        session.flush()
        
        # Create audit log
        action = "activate_admin" if new_status else "deactivate_admin"
        audit = AuditLog(
            admin_id=current_admin.id,  # type: ignore
            action=action,
            target_type="admin",  # type: ignore
            target_id=admin.id,  # type: ignore
            details=f"{'Activated' if new_status else 'Deactivated'} admin: {admin.name} ({admin.email})",
            created_at=datetime.utcnow()  # type: ignore
        )
        session.add(audit)
        session.commit()

        # SEND EMAIL NOTIFICATION
        if new_status == False:  # If deactivating
            print(f"📧 Sending deactivation email to {admin.email}...")
            email_sent = await admin_email_service.send_admin_deactivated_email(
                admin_email=admin.email,
                admin_name=admin.name,
                reason="Your admin account has been temporarily deactivated by system administration.",
                deactivated_by_admin=current_admin.name
            )
            
            if email_sent:
                print(f"✅ Deactivation email sent to {admin.email}")
            else:
                print(f"⚠️ Failed to send deactivation email to {admin.email}")
        elif new_status == True:  # If activating
            print(f"📧 Sending reactivation email to {admin.email}...")
            email_sent = await send_admin_reactivation_email( # type: ignore
                admin_email=admin.email,
                admin_name=admin.name,
                reactivated_by_admin=current_admin.name
            )
            
            if email_sent:
                print(f"✅ Reactivation email sent to {admin.email}")
            else:
                print(f"⚠️ Failed to send reactivation email to {admin.email}")

        return {
            "success": True,
            "message": f"Admin {'activated' if new_status else 'deactivated'} successfully",
            "email_sent": True
        } # type: ignore

@app.delete("/admin/delete-admin/{admin_id}")
async def delete_admin(
    admin_id: int,
    current_admin: Admin = Depends(get_current_admin)
):
    """Delete admin (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    with Session(engine) as session:
        admin = session.get(Admin, admin_id)
        if not admin:
            raise HTTPException(status_code=404, detail="Admin not found")

        if admin.id == current_admin.id:
            raise HTTPException(status_code=400, detail="Cannot delete your own account")

        session.delete(admin)
        session.commit()

    return {"success": True}

@app.get("/admin/settings")
async def admin_settings(request: Request, current_admin: Admin = Depends(get_current_admin)):
    """Display settings page for logged-in admin"""
    return templates.TemplateResponse("settings.html", { # type: ignore
        "request": request,
        "user": current_admin,
        "user_type": "admin"
    })

# ============= WHATSAPP GROUP MANAGEMENT ROUTES (ADMIN ONLY) =============

@app.get("/admin/manage-groups")
async def manage_groups(request: Request, current_admin: Admin = Depends(get_current_admin)):
    """Display WhatsApp group management page (admin/super_admin only)"""
    with Session(engine) as session:
        groups = session.exec(select(WhatsAppGroup)).all()
        series_list = session.exec(select(Series)).all()
        
    return templates.TemplateResponse("admin/manage_groups.html", { # type: ignore
        "request": request,
        "groups": groups,
        "series": series_list,
        "admin": current_admin
    })

@app.post("/admin/add-group")
async def add_whatsapp_group(
    request: Request,
    name: str = Form(...),
    original_link: str = Form(...),
    access_level: str = Form(...),  # "global", "series", "department"
    series_id: Optional[int] = Form(None),
    department: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    icon_emoji: Optional[str] = Form(None),
    gender_restriction: str = Form("All"),  # ADD THIS LINE
    current_admin: Admin = Depends(get_current_admin)
):
    """Add a new WhatsApp group (admin/super_admin only)"""
    
    # STORE admin details BEFORE entering session
    admin_id = current_admin.id
    admin_role = current_admin.role
    admin_series_id = current_admin.series_id
    
    # Permission check: only super_admin can create global groups
    if access_level == "global" and admin_role != "super_admin":
        raise HTTPException(status_code=403, detail="Only Super Admin can create global groups")
    
    # Permission check: admin can only create groups for their series
    if access_level == "series" and admin_role == "admin":
        if series_id != admin_series_id:
            raise HTTPException(status_code=403, detail="You can only manage groups for your series")
    
    with Session(engine) as session:
        # Validate series exists
        if series_id:
            series = session.get(Series, series_id)
            if not series:
                raise HTTPException(status_code=404, detail="Series not found")
        
        # Create new group
        new_group = WhatsAppGroup(
            name=name,
            original_link=original_link, # type: ignore
            access_level=access_level,
            series_id=series_id if access_level != "global" else None,
            department=department if access_level == "department" else None,
            description=description,
            icon_emoji=icon_emoji or "📱",
            gender_restriction=gender_restriction,  # ADD THIS LINE
            is_active=True,
            created_by=admin_id  # type: ignore
        )
        
        session.add(new_group)
        session.flush()
        group_id = new_group.id
        session.commit()
        
        # Create audit log
        audit = AuditLog(
            admin_id=admin_id,   # type: ignore
            action="create_group",
            target_type="whatsapp_group",  # type: ignore
            target_id=group_id,  # type: ignore
            details=f"Created WhatsApp group: {name} (Access: {access_level}, Gender: {gender_restriction})",  # UPDATE MESSAGE
            created_at=datetime.utcnow()  # type: ignore
        )
        session.add(audit)
        session.commit()
        
        print(f"WhatsApp group created: {name} (ID: {group_id}, Gender: {gender_restriction})")
    
    # Redirect OUTSIDE session
    return RedirectResponse(url="/admin/manage-groups?success=Group created successfully", status_code=303)

@app.get("/admin/get-group/{group_id}")
async def get_group_data( # type: ignore
    group_id: int,
    current_admin: Admin = Depends(get_current_admin)
) -> dict: # type: ignore
    """Fetch group data for modal edit (admin/super_admin only)"""
    with Session(engine) as session:
        group = session.get(WhatsAppGroup, group_id)
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Permission check
        if group.access_level == "series" and current_admin.role == "admin":
            if group.series_id != current_admin.series_id:
                raise HTTPException(status_code=403, detail="Not authorized to access this group")
        elif group.access_level == "global" and current_admin.role != "super_admin":
            raise HTTPException(status_code=403, detail="Not authorized to access this group")
        
        return {
            "id": group.id,
            "name": group.name,
            "original_link": group.original_link, # type: ignore
            "access_level": group.access_level,
            "series_id": group.series_id,
            "department": group.department,
            "description": group.description,
            "icon_emoji": group.icon_emoji,
            "gender_restriction": group.gender_restriction,  # ADD THIS LINE
            "is_active": group.is_active,
            "created_at": group.created_at.isoformat()
        } # type: ignore

@app.post("/admin/update-group/{group_id}")
async def update_whatsapp_group(
    request: Request,
    group_id: int,
    name: str = Form(...),
    original_link: str = Form(...),
    access_level: str = Form(...),
    series_id: Optional[int] = Form(None),
    department: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    icon_emoji: Optional[str] = Form(None),
    gender_restriction: str = Form("All"),  # ADD THIS LINE
    is_active: str = Form("true"),
    current_admin: Admin = Depends(get_current_admin)
):
    """Update WhatsApp group (admin/super_admin only)"""
    
    with Session(engine) as session:
        group = session.get(WhatsAppGroup, group_id)
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Permission check
        if group.access_level == "global" and current_admin.role != "super_admin":
            raise HTTPException(status_code=403, detail="Not authorized to edit this group")
        
        if group.access_level == "series" and current_admin.role == "admin":
            if group.series_id != current_admin.series_id:
                raise HTTPException(status_code=403, detail="Not authorized to edit this group")
        
        # Update fields
        group.name = name
        group.original_link = original_link
        group.access_level = access_level
        group.series_id = series_id if access_level != "global" else None
        group.department = department if access_level == "department" else None
        group.description = description
        group.icon_emoji = icon_emoji
        group.gender_restriction = gender_restriction  # ADD THIS LINE
        group.is_active = is_active == "true"
        group.updated_at = datetime.now(timezone.utc)
        
        session.add(group)
        session.commit()
        
        # Log audit
        audit = AuditLog(
            admin_id=current_admin.id, # type: ignore
            action="update_group",
            target_type="whatsapp_group",
            target_id=group.id, # type: ignore
            details=f"Updated group: {name} (Gender: {gender_restriction})"  # ADD THIS LINE
        )
        session.add(audit)
        session.commit()
    
    return RedirectResponse(url="/admin/manage-groups", status_code=303)

@app.post("/admin/delete-group/{group_id}")
async def delete_whatsapp_group( # type: ignore
    group_id: int,
    current_admin: Admin = Depends(get_current_admin)
):
    """Delete WhatsApp group"""
    
    # Store admin details before session
    admin_id = current_admin.id # type: ignore
    admin_role = current_admin.role
    admin_series_id = current_admin.series_id
    
    with Session(engine) as session:
        group = session.get(WhatsAppGroup, group_id)
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Permission check
        if group.access_level == "global" and admin_role != "super_admin":
            raise HTTPException(status_code=403, detail="Only Super Admin can delete global groups")
        
        if group.access_level == "series" and admin_role == "admin":
            if group.series_id != admin_series_id:
                raise HTTPException(status_code=403, detail="You can only manage groups for your series")
        
        group_name = group.name
        
        # Create audit log before deletion
        audit = AuditLog(
            admin_id=current_admin.id, # type: ignore
            action="delete_group",
            target_type="whatsapp_group",  # type: ignore
            target_id=group_id,  # type: ignore
            details=f"Deleted WhatsApp group: {group_name}",
            created_at=datetime.utcnow()  # type: ignore
        )
        session.add(audit)
        
        session.delete(group)
        session.commit()
        
        print(f"✅ WhatsApp group deleted: {group_name}")
    
    return {
        "success": True,
        "message": "Group deleted successfully"
    } # type: ignore

@app.get("/admin/groups-list")
async def get_groups_list(current_admin: Admin = Depends(get_current_admin)) -> dict: # type: ignore
    """Get all accessible groups (JSON response for AJAX)"""
    with Session(engine) as session:
        if current_admin.role == "super_admin":
            # Super admin sees all groups
            groups = session.exec(select(WhatsAppGroup)).all()
        else:
            # Regular admin sees only their series groups
            groups = session.exec(
                select(WhatsAppGroup).where(
                    (WhatsAppGroup.series_id == current_admin.series_id) |
                    (WhatsAppGroup.access_level == "global")
                )
            ).all()
        
        return {
            "groups": [
                {
                    "id": g.id,
                    "name": g.name,
                    "access_level": g.access_level,
                    "series_id": g.series_id,
                    "department": g.department,
                    "description": g.description,
                    "icon_emoji": g.icon_emoji,
                    "gender_restriction": g.gender_restriction or "All",  # ENSURE THIS IS INCLUDED
                    "is_active": g.is_active,
                    "created_at": g.created_at.isoformat()
                }
                for g in groups
            ]
        } # type: ignore

@app.get("/admin/elections")
async def elections_page(request: Request, current_admin: Admin = Depends(get_current_admin)): # type: ignore
    """Display elections management page"""
    with Session(engine) as session:
        elections = session.exec(select(Election)).all()
        return templates.TemplateResponse("admin/election/elections.html", { # type: ignore
            "request": request,
            "admin": current_admin,
            "elections": elections
        })

@app.get("/admin/candidates")
async def candidates_page(request: Request, current_admin: Admin = Depends(get_current_admin)): # type: ignore
    """Display candidates management page"""
    with Session(engine) as session:
        candidates = session.exec(select(Candidate)).all()
        return templates.TemplateResponse("admin/election/candidates.html", { # type: ignore
            "request": request,
            "admin": current_admin,
            "candidates": candidates
        })

@app.get("/admin/voting-results")
async def voting_results_page(request: Request, current_admin: Admin = Depends(get_current_admin)): # type: ignore
    """Display voting results management page"""
    with Session(engine) as session:
        elections = session.exec(select(Election)).all()
        return templates.TemplateResponse("admin/election/results.html", { # type: ignore
            "request": request,
            "admin": current_admin,
            "elections": elections
        })

@app.get("/admin/elections/{election_id}/results")
async def election_results_detail(request: Request, election_id: int, current_admin: Admin = Depends(get_current_admin)): # type: ignore
    """Display detailed results for a specific election"""
    with Session(engine) as session:
        election = session.get(Election, election_id)
        if not election:
            raise HTTPException(status_code=404, detail="Election not found")
        
        # Get positions and candidates
        positions = session.exec( # type: ignore
            select(Position).where(Position.election_id == election_id)
        ).all()
        
        return templates.TemplateResponse("admin/election/results.html", { # type: ignore
            "request": request,
            "admin": current_admin,
            "election": election,
            "positions": positions,
            "statistics": {
                "total_votes": 0,
                "participation_rate": 0,
                "total_eligible_voters": 0
            }
        })

################ ERROR HANDLERS ################

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors (400)"""
    return templates.TemplateResponse("errors/400.html", {"request": request}, status_code=400) # type: ignore

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions based on status code"""
    if exc.status_code == 403:
        return templates.TemplateResponse("errors/403.html", {"request": request}, status_code=403) # type: ignore
    elif exc.status_code == 404:
        return templates.TemplateResponse("errors/404.html", {"request": request}, status_code=404) # type: ignore
    elif exc.status_code == 400:
        return templates.TemplateResponse("errors/400.html", {"request": request}, status_code=400) # type: ignore
    else:
        return templates.TemplateResponse("errors/500.html", {"request": request}, status_code=500) # type: ignore

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors (500)"""
    import traceback
    logging.error(f"Unhandled exception: {traceback.format_exc()}")
    return templates.TemplateResponse("errors/500.html", {"request": request}, status_code=500) # type: ignore

@app.get("/error-test/{code}")
async def error_test(code: int):
    """Test error pages (development only)"""
    if code == 400:
        raise HTTPException(status_code=400, detail="Bad Request")
    elif code == 403:
        raise HTTPException(status_code=403, detail="Forbidden")
    elif code == 404:
        raise HTTPException(status_code=404, detail="Not Found")
    elif code == 500:
        raise HTTPException(status_code=500, detail="Server Error")

# Add this endpoint before the @app.get("/admin/create-admin-page") route

@app.get("/api/students/approved")
async def get_approved_students(current_admin: Admin = Depends(get_current_admin)): # type: ignore
    """Get all approved students with their gender field"""
    try:
        with Session(engine) as session:
            # FIX: Use case-insensitive comparison
            students = session.exec(
                select(Student).where(
                    Student.status.ilike("approved")  # Case-insensitive match # type: ignore
                )
            ).all()
            
            print(f"DEBUG: Found {len(students)} approved students")  # Add debug logging
            
            return {
                "students": [
                    {
                        "id": s.id,
                        "name": s.name,
                        "email": s.email,
                        "reg_number": s.reg_number,
                        "department": s.department,
                        "series_id": s.series_id,
                        "series_code": s.series_id,  
                        "gender": s.gender or "Other",
                        "phone": s.phone,
                    }
                    for s in students
                ]
            } # type: ignore
    except Exception as e:
        print(f"ERROR in get_approved_students: {str(e)}")  # Debug
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/series-list")
async def get_series_list(current_admin: Admin = Depends(get_current_admin)) -> dict: # type: ignore
    """Get list of all series"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super admins can access this")
    
    with Session(engine) as session:
        series = session.exec(select(Series).where(Series.is_active == True)).all()
        return {
            "series": [
                {
                    "id": s.id,
                    "series_code": s.series_code,
                    "name": s.name
                }
                for s in series
            ]
        } # type: ignore

@app.get("/api/departments-list")
async def get_departments_list(current_admin: Admin = Depends(get_current_admin)) -> dict: # type: ignore
    """Get unique list of departments"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super admins can access this")
    
    departments = [
        "Software Engineering",
        "Information Systems",
        "Computer Science",
        "Cyber Security",
        "Data Science"
    ]
    
    return {"departments": departments} # type: ignore

# Add this after the @app.get("/admin/create-admin-page") route

@app.post("/admin/create-from-student")
async def create_admin_from_student(
    request: Request,
    student_id: int = Form(...),
    role: str = Form(...),
    department: Optional[str] = Form(None),
    series_id: Optional[int] = Form(None),
    password: str = Form(...),
    current_admin: Admin = Depends(get_current_admin)
):
    """Create admin account from an existing student"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super admins can create admins")
    
    # Generate passcode for the new admin
    passcode = generate_passcode()
    
    with Session(engine) as session:
        # Get student
        student = session.get(Student, student_id)
        if not student:
            return templates.TemplateResponse("admin/create_admin_from_student.html", {  # type: ignore
                "request": request,
                "admin": current_admin,
                "error": "Student not found"
            })
        
        # Check if email is already used as admin
        existing_admin = session.exec(
            select(Admin).where(Admin.email == student.email)
        ).first()
        
        if existing_admin:
            return templates.TemplateResponse("admin/create_admin_from_student.html", {  # type: ignore
                "request": request,
                "admin": current_admin,
                "error": f"Email {student.email} is already in use as an admin account"
            })
        
        # Create new admin
        new_admin = Admin(
            name=student.name,
            email=student.email,
            phone=student.phone, # type: ignore
            password_hash=hash_password(password),
            passcode_hash=hash_password(passcode),  # Hash it
            passcode="",  # Clear plaintext
            role=role,
            department=department if role == "admin" else None,
            series_id=series_id if role == "super_admin" else None,
            is_active=True
        )
        
        session.add(new_admin)
        session.flush()  # Generate ID without committing
        
        # Create audit log
        audit = AuditLog(
            admin_id=current_admin.id,  # type: ignore
            action="create_admin",
            target_type="admin",  # type: ignore
            target_id=new_admin.id,  # type: ignore
            details=f"Created admin from student: {student.name} ({student.reg_number}) - Role: {role}",
            created_at=datetime.utcnow() # type: ignore
        )
        session.add(audit)
        session.commit()
        
        # SEND ADMIN CREATION EMAIL
        print(f"📧 Sending admin creation email to {new_admin.email}...")
        email_sent = await admin_email_service.send_admin_created_email(
            admin_email=new_admin.email,
            admin_name=new_admin.name,
            admin_role=role,
            admin_password=password,
            admin_passcode=passcode,
            department=department # type: ignore
        )
        
        if email_sent:
            print(f"✅ Admin creation email sent to {new_admin.email}")
        else:
            print(f"⚠️ Failed to send admin creation email to {new_admin.email}")
        
        return templates.TemplateResponse("admin/create_admin_from_student.html", {  # type: ignore
            "request": request,
            "admin": current_admin,
            "success": True,
            "admin_name": new_admin.name,
            "admin_email": new_admin.email,
            "admin_role": role,
            "admin_department": department or "N/A",
            "admin_passcode": passcode,
            "admin_password": password,
            "email_sent": email_sent,
            "message": f"Admin account created successfully for {student.name}!",
            "message_type": "success"
        })
@app.get("/admin/view-admin/{admin_id}")
async def view_admin(request: Request, admin_id: int, current_admin: Admin = Depends(get_current_admin)):
    """View admin details (super admin only)"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super admins can access this page")

    with Session(engine) as session:
        admin = session.get(Admin, admin_id)
        if not admin:
            raise HTTPException(status_code=404, detail="Admin not found")

    return templates.TemplateResponse("admin/admin_detail.html", { # type: ignore
        "request": request,
        "admin": admin,
        "current_admin": current_admin
    })

@app.post("/admin/regenerate-admin-passcode/{admin_id}")
async def regenerate_admin_passcode( # type: ignore
    admin_id: int,
    current_admin: Admin = Depends(get_current_admin)
):
    """Regenerate admin passcode"""
    if current_admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    new_passcode = generate_passcode()

    with Session(engine) as session:
        admin = session.get(Admin, admin_id)
        if not admin:
            return {"success": False, "message": "Admin not found"} # type: ignore

        # Hash the passcode before storing
        admin.passcode_hash = hash_password(new_passcode)
        admin.passcode = ""  # Clear plaintext
        session.add(admin)
        session.commit()

    return {"success": True, "passcode": new_passcode} # type: ignore


# Add this BEFORE other routes (after your imports and app initialization)

@app.post("/admin/setup")
async def setup_create_admin(password: str = Form(...)): # type: ignore
    """One-time admin creation endpoint - DELETE AFTER USE"""
    
    # Verify env vars are loaded
    email = settings.super_admin_email
    name = settings.super_admin_name
    
    if not email or not name:
        return {
            "success": False,
            "error": f"Missing config: email={email}, name={name}"
        } # type: ignore
    
    with Session(engine) as session:
        # Check if any admin exists
        existing_admin = session.exec(select(Admin)).first()
        if existing_admin:
            return {
                "success": False,
                "error": "Admin already exists"
            } # type: ignore
        
        try:
            admin = Admin(
                email=email,
                name=name,
                password_hash=hash_password(password),
                role="super_admin",
                is_active=True
            )
            session.add(admin)
            session.commit()
            session.refresh(admin)
            
            return {
                "success": True,
                "message": "Super admin created successfully!",
                "admin_id": admin.id,
                "email": email,
                "name": name
            } # type: ignore
        except Exception as e:
            return {"success": False, "error": str(e)} # type: ignore

app.include_router(voting_router)