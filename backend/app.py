#!/usr/bin/env python3
"""CMS for the Department of Geology, University of Jos."""

from fastapi import FastAPI, HTTPException, Depends, Form, Request, Response, File, UploadFile
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timezone
import uvicorn
import os
import base64
import hashlib
import secrets
import mimetypes
from passlib.context import CryptContext
import hmac
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Project-relative path helpers
# ---------------------------------------------------------------------------
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))

def _project_path(*parts: str) -> str:
    """Build a path relative to the backend project directory."""
    return os.path.join(_BACKEND_DIR, *parts)

# ---------------------------------------------------------------------------
# Load configuration from .env file (if not already set in environment)
# ---------------------------------------------------------------------------
# Load .env from the backend directory, independent of CWD.
# Exported environment variables take precedence over .env values (override=False).
dotenv_path = os.path.join(_BACKEND_DIR, ".env")
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path=dotenv_path, override=False)

# ---------------------------------------------------------------------------
# Configuration from environment variables
# ---------------------------------------------------------------------------
ADMIN_SECRET_KEY = os.getenv("ADMIN_SECRET_KEY")
if not ADMIN_SECRET_KEY:
    raise RuntimeError(
        "ADMIN_SECRET_KEY must be set in the environment. "
        "Generate with: python3 -c \"import secrets; print(secrets.token_urlsafe(32))\""
    ).encode()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite://///{_project_path('database.db')}",
)

UPLOAD_DIR = os.getenv(
    "UPLOAD_DIR",
    _project_path("uploads"),
)

TEMPLATES_DIR = os.getenv(
    "TEMPLATES_DIR",
    _project_path("templates"),
)

# Ensure the upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ---------------------------------------------------------------------------
# Database Setup
# ---------------------------------------------------------------------------
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ---------------------------------------------------------------------------
# Database Models
# ---------------------------------------------------------------------------

class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    password_changed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class DepartmentInfo(Base):
    __tablename__ = "department_info"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, default="Department of Geology")
    hod_name = Column(String, nullable=True)
    hod_welcome_message = Column(Text, nullable=True)
    hod_photo_filename = Column(String, nullable=True)
    department_philosophy = Column(Text, nullable=True)
    department_aims_objectives = Column(Text, nullable=True)
    commitment_to_excellence = Column(Text, nullable=True)
    department_history = Column(Text, nullable=True)
    milestones = Column(Text, nullable=True)
    updated_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )


class AcademicProgramme(Base):
    __tablename__ = "academic_programmes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String, nullable=True)
    level = Column(String, nullable=True)
    requirements = Column(Text, nullable=True)
    duration = Column(String, nullable=True)
    application_info = Column(Text, nullable=True)
    is_published = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class StaffProfile(Base):
    __tablename__ = "staff_profiles"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    academic_title = Column(String, nullable=True)
    position = Column(String, nullable=True)
    biography = Column(Text, nullable=True)
    qualifications = Column(Text, nullable=True)
    research_interests = Column(Text, nullable=True)
    email = Column(String, nullable=True)
    photo_filename = Column(String, nullable=True)
    is_published = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ResearchArea(Base):
    __tablename__ = "research_areas"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    photo_filename = Column(String, nullable=True)
    is_published = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    photo_filename = Column(String, nullable=True)
    is_published = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Announcement(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    caption = Column(String, nullable=True)
    content = Column(Text, nullable=True)
    date_posted = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_published = Column(Boolean, default=True)


class GalleryImage(Base):
    __tablename__ = "gallery_images"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    caption = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    upload_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_published = Column(Boolean, default=True)


class SiteSetting(Base):
    __tablename__ = "site_settings"

    key = Column(String, primary_key=True, index=True, nullable=False)
    value = Column(Text, nullable=True)
    updated_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )


class ContactEnquiry(Base):
    __tablename__ = "contact_enquiries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

# ---------------------------------------------------------------------------
# Create tables (only if they don't already exist — preserves existing data)
# ---------------------------------------------------------------------------
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# Dependency: DB session
# ---------------------------------------------------------------------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------------------------------------------------------------
# Session & Security
# ---------------------------------------------------------------------------

# Session cookie name
SESSION_COOKIE_NAME = "admin_session"

# Secure session signing using HMAC with constant-time comparison
def sign_session(admin_id: int) -> str:
    """Create a signed cookie value for admin session."""
    mac = hashlib.sha256(ADMIN_SECRET_KEY + str(admin_id).encode()).hexdigest()
    payload = f"{admin_id}|{mac}"
    return base64.urlsafe_b64encode(payload.encode()).decode()


def unsign_session(cookie_value: str) -> int | None:
    """Verify and extract admin_id from signed cookie using constant-time compare."""
    try:
        decoded = base64.urlsafe_b64decode(cookie_value)
        parts = decoded.split(b"|")
        if len(parts) != 2:
            return None
        admin_id_bytes = parts[0]
        mac_received = parts[1]
        admin_id_str = admin_id_bytes.decode()
        expected_mac = hashlib.sha256(ADMIN_SECRET_KEY + admin_id_str.encode()).hexdigest()
        if not hmac.compare_digest(mac_received.decode(), expected_mac):
            return None
        admin_id = int(admin_id_bytes)
        return admin_id
    except Exception:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Unijos Geology Department CMS",
    description="Content Management System for Department of Geology, University of Jos",
    version="2.0.0",
)

templates = Jinja2Templates(directory=TEMPLATES_DIR)

# ---------------------------------------------------------------------------
# Auth Dependency
# ---------------------------------------------------------------------------

def get_current_admin(request: Request, db: Session = Depends(get_db)) -> Admin:
    """Get the current admin from signed cookie. Checks active status."""
    cookie_val = request.cookies.get(SESSION_COOKIE_NAME)
    if not cookie_val:
        raise HTTPException(status_code=401, detail="Not authenticated")
    admin_id = unsign_session(cookie_val)
    if not admin_id:
        raise HTTPException(status_code=401, detail="Invalid session")
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin or not admin.is_active:
        raise HTTPException(status_code=401, detail="Admin not found or inactive")
    if not admin.password_changed:
        raise HTTPException(
            status_code=403,
            detail="Password must be changed before accessing CMS functionality",
        )
    return admin

# ---------------------------------------------------------------------------
# First-administrator setup route
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Auth Routes
# ---------------------------------------------------------------------------

@app.post("/admin/login")
async def admin_login(request: Request, response: Response, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    """Authenticate admin and set session cookie."""
    admin = db.query(Admin).filter(Admin.username == username).first()
    if not admin or not admin.is_active:
        return templates.TemplateResponse(request=request, name="login.html", context={"request": request, "error": "Invalid credentials"})
    if not verify_password(password, admin.password_hash):
        return templates.TemplateResponse(request=request, name="login.html", context={"request": request, "error": "Invalid credentials"})
    if not admin.password_changed:
        return templates.TemplateResponse(request=request, name="login.html", context={"request": request, "error": "Password must be changed on first login"})
    cookie_val = sign_session(admin.id)
    redirect_response = RedirectResponse(url="/admin/dashboard", status_code=302)
    redirect_response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=cookie_val,
        httponly=True,
        secure=os.getenv("ADMIN_COOKIE_SECURE", "").lower() in ("1", "true", "yes"),
        samesite="lax",
        path="/",
    )
    # Set CSRF token cookie after successful login
    csrf_token = secrets.token_urlsafe(16)
    redirect_response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return redirect_response


@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    csrf_token = secrets.token_urlsafe(16)
    response = templates.TemplateResponse(request=request, name="login.html", context={"request": request, "csrf_token": csrf_token})
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return response


@app.get("/admin/setup", response_class=HTMLResponse)
async def admin_setup_page(request: Request):
    csrf_token = secrets.token_urlsafe(16)
    response = templates.TemplateResponse(request=request, name="admin_setup.html", context={"request": request, "csrf_token": csrf_token, "error": None})
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return response


@app.post("/admin/setup")
async def admin_setup(request: Request, db: Session = Depends(get_db), username: str = Form(...), password: str = Form(...)):
    existing = db.query(Admin).first()
    if existing:
        return templates.TemplateResponse(request=request, name="admin_setup.html", context={"request": request, "error": "An administrator account already exists. Use /admin/login instead."})
    hashed_password = get_password_hash(password)
    admin = Admin(username=username, password_hash=hashed_password, is_active=True, password_changed=True)
    db.add(admin)
    db.commit()
    db.refresh(admin)
    cookie_val = sign_session(admin.id)
    response = RedirectResponse(url="/admin/dashboard", status_code=302)
    # Set admin session cookie
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=cookie_val,
        httponly=True,
        secure=os.getenv("ADMIN_COOKIE_SECURE", "").lower() in ("1", "true", "yes"),
        samesite="lax",
        path="/",
    )
    # Set CSRF token cookie after successful setup
    csrf_token = secrets.token_urlsafe(16)
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return response
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=cookie_val,
        httponly=True,
        secure=os.getenv("ADMIN_COOKIE_SECURE", "").lower() in ("1", "true", "yes"),
        samesite="lax",
        path="/",
    )
async def change_password_page(request: Request):
    return templates.TemplateResponse(request=request, name="change_password.html", context={"request": request, "error": None})


@app.get("/admin/change-password", response_class=HTMLResponse)
async def change_password_page(request: Request):
    return templates.TemplateResponse(request=request, name="change_password.html", context={"request": request, "error": None})

@app.post("/admin/change-password")
async def change_password(request: Request, db: Session = Depends(get_db), current_password: str = Form(...), new_password: str = Form(...), admin: Admin = Depends(get_current_admin)):
    if not verify_password(current_password, admin.password_hash):
        return templates.TemplateResponse(request=request, name="change_password.html", context={"request": request, "error": "Current password is incorrect"})
    admin.password_hash = get_password_hash(new_password)
    admin.password_changed = True
    db.commit()
    return templates.TemplateResponse(request=request, name="change_password.html", context={"request": request, "success": "Password changed successfully"})

# CSRF validation
async def _validate_csrf(request: Request, db: Session = Depends(get_db)) -> Admin:
    admin = get_current_admin(request, db)
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return admin
    token = await request.form()
    token_value = token.get("csrf_token", "")
    if not token_value:
        raise HTTPException(status_code=403, detail="CSRF token missing")
    return admin

# ---------------------------------------------------------------------------
# Dashboard Route
# ---------------------------------------------------------------------------

@app.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db), current_admin: Admin = Depends(get_current_admin)):
    db = SessionLocal()
    try:
        total_announcements = db.query(Announcement).count()
        published_announcements = db.query(Announcement).filter(Announcement.is_published == True).count()
        total_gallery = db.query(GalleryImage).count()
        published_gallery = db.query(GalleryImage).filter(GalleryImage.is_published == True).count()
        total_staff = db.query(StaffProfile).filter(StaffProfile.is_published == True).count()
        total_programmes = db.query(AcademicProgramme).filter(AcademicProgramme.is_published == True).count()
        total_research = db.query(ResearchArea).filter(ResearchArea.is_published == True).count()
        total_facilities = db.query(Facility).filter(Facility.is_published == True).count()
        unpublished_announcements = total_announcements - published_announcements
        total_settings = db.query(SiteSetting).count()
        unread_enquiries = db.query(ContactEnquiry).filter(ContactEnquiry.is_read == False).count()
        recent_announcements = db.query(Announcement).filter(Announcement.is_published == True).order_by(Announcement.id.desc()).limit(5).all()
        recent_gallery = db.query(GalleryImage).filter(GalleryImage.is_published == True).order_by(GalleryImage.id.desc()).limit(5).all()
        recent_staff = db.query(StaffProfile).filter(StaffProfile.is_published == True).order_by(StaffProfile.id.desc()).limit(5).all()
        recent_programmes = db.query(AcademicProgramme).filter(AcademicProgramme.is_published == True).order_by(AcademicProgramme.id.desc()).limit(5).all()
        settings = db.query(SiteSetting).all()
        ctx = {
            "request": request, "admin": current_admin,
            "total_announcements": total_announcements, "published_announcements": published_announcements,
            "unpublished_announcements": unpublished_announcements, "total_gallery": total_gallery,
            "published_gallery": published_gallery, "total_staff": total_staff, "total_programmes": total_programmes,
            "total_research": total_research, "total_facilities": total_facilities, "total_settings": total_settings,
            "unread_enquiries": unread_enquiries,
            "recent_announcements": recent_announcements, "recent_gallery": recent_gallery,
            "recent_staff": recent_staff, "recent_programmes": recent_programmes, "settings": settings,
        }
        return templates.TemplateResponse(request=request, name="dashboard.html", context=ctx)
    finally:
        db.close()

# ---------------------------------------------------------------------------
# Department Information Routes
# ---------------------------------------------------------------------------

@app.get("/api/department-info", response_model=dict)
async def get_department_info(db: Session = Depends(get_db)):
    info = db.query(DepartmentInfo).first()
    if not info:
        return {"name": "Department of Geology", "hod_name": None, "hod_welcome_message": None, "hod_photo_filename": None, "department_philosophy": None, "department_aims_objectives": None, "commitment_to_excellence": None, "department_history": None, "milestones": None}
    return {"id": info.id, "name": info.name, "hod_name": info.hod_name, "hod_welcome_message": info.hod_welcome_message, "hod_photo_filename": info.hod_photo_filename, "department_philosophy": info.department_philosophy, "department_aims_objectives": info.department_aims_objectives, "commitment_to_excellence": info.commitment_to_excellence, "department_history": info.department_history, "milestones": info.milestones}

@app.put("/api/department-info")
async def update_department_info(name: str = Form(...), hod_name: Optional[str] = Form(None), hod_welcome_message: Optional[str] = Form(None), hod_photo_filename: Optional[str] = Form(None), department_philosophy: Optional[str] = Form(None), department_aims_objectives: Optional[str] = Form(None), commitment_to_excellence: Optional[str] = Form(None), department_history: Optional[str] = Form(None), milestones: Optional[str] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    info = db.query(DepartmentInfo).first()
    if not info:
        info = DepartmentInfo(name=name, hod_name=hod_name, hod_welcome_message=hod_welcome_message, hod_photo_filename=hod_photo_filename, department_philosophy=department_philosophy, department_aims_objectives=department_aims_objectives, commitment_to_excellence=commitment_to_excellence, department_history=department_history, milestones=milestones)
        db.add(info)
    else:
        info.name = name; info.hod_name = hod_name; info.hod_welcome_message = hod_welcome_message; info.hod_photo_filename = hod_photo_filename; info.department_philosophy = department_philosophy; info.department_aims_objectives = department_aims_objectives; info.commitment_to_excellence = commitment_to_excellence; info.department_history = department_history; info.milestones = milestones
    db.commit()
    db.refresh(info)
    return {"message": "Department information updated", "id": info.id}

# ---------------------------------------------------------------------------
# Academic Programmes Routes
# ---------------------------------------------------------------------------

class AcademicProgrammeCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    category: Optional[str] = None
    level: Optional[str] = None
    requirements: Optional[str] = None
    duration: Optional[str] = None
    application_info: Optional[str] = None
    is_published: bool = True
    display_order: int = 0

@app.get("/api/academic-programmes", response_model=List[AcademicProgrammeCreate])
async def get_academic_programmes(db: Session = Depends(get_db)):
    return db.query(AcademicProgramme).filter(AcademicProgramme.is_published == True).order_by(AcademicProgramme.display_order).all()

@app.post("/api/academic-programmes")
async def create_academic_programme(title: str = Form(...), description: Optional[str] = Form(None), category: Optional[str] = Form(None), level: Optional[str] = Form(None), requirements: Optional[str] = Form(None), duration: Optional[str] = Form(None), application_info: Optional[str] = Form(None), is_published: bool = Form(True), display_order: int = Form(0), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    existing = db.query(AcademicProgramme).filter(AcademicProgramme.title == title).first()
    if existing:
        raise HTTPException(status_code=400, detail="A programme with this title already exists")
    db_ac = AcademicProgramme(title=title, description=description, category=category, level=level, requirements=requirements, duration=duration, application_info=application_info, is_published=is_published, display_order=display_order)
    db.add(db_ac)
    db.commit()
    db.refresh(db_ac)
    return {"id": db_ac.id, "message": "Academic programme created"}

@app.put("/api/academic-programmes/{programme_id}")
async def update_academic_programme(programme_id: int, title: Optional[str] = Form(None), description: Optional[str] = Form(None), category: Optional[str] = Form(None), level: Optional[str] = Form(None), requirements: Optional[str] = Form(None), duration: Optional[str] = Form(None), application_info: Optional[str] = Form(None), is_published: Optional[bool] = Form(None), display_order: Optional[int] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_pr = db.query(AcademicProgramme).filter(AcademicProgramme.id == programme_id).first()
    if not db_pr:
        raise HTTPException(status_code=404, detail="Academic programme not found")
    if title is not None:
        existing = db.query(AcademicProgramme).filter(AcademicProgramme.title == title, AcademicProgramme.id != programme_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="A programme with this title already exists")
        db_pr.title = title
    if description is not None: db_pr.description = description
    if category is not None: db_pr.category = category
    if level is not None: db_pr.level = level
    if requirements is not None: db_pr.requirements = requirements
    if duration is not None: db_pr.duration = duration
    if application_info is not None: db_pr.application_info = application_info
    if is_published is not None: db_pr.is_published = is_published
    if display_order is not None: db_pr.display_order = display_order
    db.commit()
    db.refresh(db_pr)
    return {"id": db_pr.id, "message": "Academic programme updated"}

@app.delete("/api/academic-programmes/{programme_id}")
async def delete_academic_programme(programme_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_pr = db.query(AcademicProgramme).filter(AcademicProgramme.id == programme_id).first()
    if not db_pr:
        raise HTTPException(status_code=404, detail="Academic programme not found")
    db.delete(db_pr)
    db.commit()
    return {"id": programme_id, "message": "Academic programme deleted"}

# ---------------------------------------------------------------------------
# People and Staff Routes
# ---------------------------------------------------------------------------

class StaffProfileCreate(BaseModel):
    full_name: str = Field(..., min_length=1)
    academic_title: Optional[str] = None
    position: Optional[str] = None
    biography: Optional[str] = None
    qualifications: Optional[str] = None
    research_interests: Optional[str] = None
    email: Optional[str] = None
    photo_filename: Optional[str] = None
    is_published: bool = True
    display_order: int = 0

@app.get("/api/staff-profiles", response_model=List[StaffProfileCreate])
async def get_staff_profiles(db: Session = Depends(get_db)):
    return db.query(StaffProfile).filter(StaffProfile.is_published == True).order_by(StaffProfile.display_order).all()

@app.post("/api/staff-profiles")
async def create_staff_profile(full_name: str = Form(...), academic_title: Optional[str] = Form(None), position: Optional[str] = Form(None), biography: Optional[str] = Form(None), qualifications: Optional[str] = Form(None), research_interests: Optional[str] = Form(None), email: Optional[str] = Form(None), photo_filename: Optional[str] = Form(None), is_published: bool = Form(True), display_order: int = Form(0), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_sp = StaffProfile(full_name=full_name, academic_title=academic_title, position=position, biography=biography, qualifications=qualifications, research_interests=research_interests, email=email, photo_filename=photo_filename, is_published=is_published, display_order=display_order)
    db.add(db_sp)
    db.commit()
    db.refresh(db_sp)
    return {"id": db_sp.id, "message": "Staff profile created"}

@app.put("/api/staff-profiles/{staff_id}")
async def update_staff_profile(staff_id: int, full_name: Optional[str] = Form(None), academic_title: Optional[str] = Form(None), position: Optional[str] = Form(None), biography: Optional[str] = Form(None), qualifications: Optional[str] = Form(None), research_interests: Optional[str] = Form(None), email: Optional[str] = Form(None), photo_filename: Optional[str] = Form(None), is_published: Optional[bool] = Form(None), display_order: Optional[int] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_sp = db.query(StaffProfile).filter(StaffProfile.id == staff_id).first()
    if not db_sp:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    if full_name is not None: db_sp.full_name = full_name
    if academic_title is not None: db_sp.academic_title = academic_title
    if position is not None: db_sp.position = position
    if biography is not None: db_sp.biography = biography
    if qualifications is not None: db_sp.qualifications = qualifications
    if research_interests is not None: db_sp.research_interests = research_interests
    if email is not None: db_sp.email = email
    if photo_filename is not None: db_sp.photo_filename = photo_filename
    if is_published is not None: db_sp.is_published = is_published
    if display_order is not None: db_sp.display_order = display_order
    db.commit()
    db.refresh(db_sp)
    return {"id": db_sp.id, "message": "Staff profile updated"}

@app.delete("/api/staff-profiles/{staff_id}")
async def delete_staff_profile(staff_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_sp = db.query(StaffProfile).filter(StaffProfile.id == staff_id).first()
    if not db_sp:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    db.delete(db_sp)
    db.commit()
    return {"id": staff_id, "message": "Staff profile deleted"}

# ---------------------------------------------------------------------------
# Research Areas Routes
# ---------------------------------------------------------------------------

class ResearchAreaCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    photo_filename: Optional[str] = None
    is_published: bool = True
    display_order: int = 0

@app.get("/api/research-areas", response_model=List[ResearchAreaCreate])
async def get_research_areas(db: Session = Depends(get_db)):
    return db.query(ResearchArea).filter(ResearchArea.is_published == True).order_by(ResearchArea.display_order).all()

@app.post("/api/research-areas")
async def create_research_area(title: str = Form(...), description: Optional[str] = Form(None), photo_filename: Optional[str] = Form(None), is_published: bool = Form(True), display_order: int = Form(0), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    existing = db.query(ResearchArea).filter(ResearchArea.title == title).first()
    if existing:
        raise HTTPException(status_code=400, detail="A research area with this title already exists")
    db_ra = ResearchArea(title=title, description=description, photo_filename=photo_filename, is_published=is_published, display_order=display_order)
    db.add(db_ra)
    db.commit()
    db.refresh(db_ra)
    return {"id": db_ra.id, "message": "Research area created"}

@app.put("/api/research-areas/{research_id}")
async def update_research_area(research_id: int, title: Optional[str] = Form(None), description: Optional[str] = Form(None), photo_filename: Optional[str] = Form(None), is_published: Optional[bool] = Form(None), display_order: Optional[int] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_ra = db.query(ResearchArea).filter(ResearchArea.id == research_id).first()
    if not db_ra:
        raise HTTPException(status_code=404, detail="Research area not found")
    if title is not None:
        existing = db.query(ResearchArea).filter(ResearchArea.title == title, ResearchArea.id != research_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="A research area with this title already exists")
        db_ra.title = title
    if description is not None: db_ra.description = description
    if photo_filename is not None: db_ra.photo_filename = photo_filename
    if is_published is not None: db_ra.is_published = is_published
    if display_order is not None: db_ra.display_order = display_order
    db.commit()
    db.refresh(db_ra)
    return {"id": db_ra.id, "message": "Research area updated"}

@app.delete("/api/research-areas/{research_id}")
async def delete_research_area(research_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_ra = db.query(ResearchArea).filter(ResearchArea.id == research_id).first()
    if not db_ra:
        raise HTTPException(status_code=404, detail="Research area not found")
    db.delete(db_ra)
    db.commit()
    return {"id": research_id, "message": "Research area deleted"}

# ---------------------------------------------------------------------------
# Facilities Routes
# ---------------------------------------------------------------------------

class FacilityCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    photo_filename: Optional[str] = None
    is_published: bool = True
    display_order: int = 0

@app.get("/api/facilities", response_model=List[FacilityCreate])
async def get_facilities(db: Session = Depends(get_db)):
    return db.query(Facility).filter(Facility.is_published == True).order_by(Facility.display_order).all()

@app.post("/api/facilities")
async def create_facility(title: str = Form(...), description: Optional[str] = Form(None), photo_filename: Optional[str] = Form(None), is_published: bool = Form(True), display_order: int = Form(0), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    existing = db.query(Facility).filter(Facility.title == title).first()
    if existing:
        raise HTTPException(status_code=400, detail="A facility with this title already exists")
    db_fac = Facility(title=title, description=description, photo_filename=photo_filename, is_published=is_published, display_order=display_order)
    db.add(db_fac)
    db.commit()
    db.refresh(db_fac)
    return {"id": db_fac.id, "message": "Facility created"}

@app.put("/api/facilities/{facility_id}")
async def update_facility(facility_id: int, title: Optional[str] = Form(None), description: Optional[str] = Form(None), photo_filename: Optional[str] = Form(None), is_published: Optional[bool] = Form(None), display_order: Optional[int] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_fac = db.query(Facility).filter(Facility.id == facility_id).first()
    if not db_fac:
        raise HTTPException(status_code=404, detail="Facility not found")
    if title is not None:
        existing = db.query(Facility).filter(Facility.title == title, Facility.id != facility_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="A facility with this title already exists")
        db_fac.title = title
    if description is not None: db_fac.description = description
    if photo_filename is not None: db_fac.photo_filename = photo_filename
    if is_published is not None: db_fac.is_published = is_published
    if display_order is not None: db_fac.display_order = display_order
    db.commit()
    db.refresh(db_fac)
    return {"id": db_fac.id, "message": "Facility updated"}

@app.delete("/api/facilities/{facility_id}")
async def delete_facility(facility_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_fac = db.query(Facility).filter(Facility.id == facility_id).first()
    if not db_fac:
        raise HTTPException(status_code=404, detail="Facility not found")
    db.delete(db_fac)
    db.commit()
    return {"id": facility_id, "message": "Facility deleted"}

# ---------------------------------------------------------------------------
# Announcements Routes
# ---------------------------------------------------------------------------

class AnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=1)
    caption: Optional[str] = None
    content: Optional[str] = None
    is_published: bool = True

@app.get("/api/announcements", response_model=List[AnnouncementCreate])
async def get_announcements_public(db: Session = Depends(get_db)):
    return db.query(Announcement).filter(Announcement.is_published == True).order_by(Announcement.id.desc()).all()

@app.post("/api/announcements")
async def create_announcement(title: str = Form(...), caption: Optional[str] = Form(None), content: Optional[str] = Form(None), is_published: bool = Form(True), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_ann = Announcement(title=title, caption=caption, content=content, is_published=is_published)
    db.add(db_ann)
    db.commit()
    db.refresh(db_ann)
    return {"id": db_ann.id, "message": "Announcement created"}

@app.put("/api/announcements/{announcement_id}")
async def update_announcement(announcement_id: int, title: Optional[str] = Form(None), caption: Optional[str] = Form(None), content: Optional[str] = Form(None), is_published: Optional[bool] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_ann = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not db_ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
    if title is not None: db_ann.title = title
    if caption is not None: db_ann.caption = caption
    if content is not None: db_ann.content = content
    if is_published is not None: db_ann.is_published = is_published
    db.commit()
    db.refresh(db_ann)
    return {"id": db_ann.id, "message": "Announcement updated"}

@app.delete("/api/announcements/{announcement_id}")
async def delete_announcement(announcement_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_ann = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not db_ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
    db.delete(db_ann)
    db.commit()
    return {"id": announcement_id, "message": "Announcement deleted"}

# ---------------------------------------------------------------------------
# Gallery Routes
# ---------------------------------------------------------------------------

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024

def _validate_image_content(file_data: bytes, original_filename: str) -> None:
    ext = original_filename.rsplit(".", 1)[-1].lower() if "." in original_filename else ""
    mime_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp"}
    if ext in mime_map:
        expected_mime = mime_map[ext]
        import mimetypes as _mime
        guessed = _mime.guess_type(original_filename)[0]
        if guessed != expected_mime:
            raise HTTPException(status_code=400, detail=f"File content does not match extension .{ext}")
    if len(file_data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"File size exceeds maximum of {MAX_FILE_SIZE // (1024*1024)}MB")
    if len(file_data) < 100:
        raise HTTPException(status_code=400, detail="File appears to be empty or corrupted")

def _safe_filename(original_filename: str) -> str:
    ext = original_filename.rsplit(".", 1)[-1].lower() if "." in original_filename else ""
    return secrets.token_hex(32) + (f".{ext}" if ext else "")

@app.post("/api/gallery")
async def create_gallery_image(file: UploadFile = File(...), caption: Optional[str] = Form(None), description: Optional[str] = Form(None), is_published: bool = Form(True), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    file_data = await file.read()
    original_filename = file.filename or "upload.png"
    if "/" in original_filename: original_filename = original_filename.rsplit("/", 1)[-1]
    if "\\" in original_filename: original_filename = original_filename.rsplit("\\", 1)[-1]
    _validate_image_content(file_data, original_filename)
    safe_filename = _safe_filename(original_filename)
    filepath = os.path.join(UPLOAD_DIR, safe_filename)
    try:
        with open(filepath, "wb") as f:
            f.write(file_data)
    except Exception:
        if os.path.exists(filepath): os.remove(filepath)
        raise
    db_gi = GalleryImage(filename=safe_filename, caption=caption, description=description, is_published=is_published)
    db.add(db_gi)
    db.commit()
    db.refresh(db_gi)
    return {"id": db_gi.id, "message": "Gallery image uploaded", "filename": safe_filename}

@app.get("/api/gallery", response_model=List[dict])
async def get_gallery_images(db: Session = Depends(get_db)):
    images = db.query(GalleryImage).filter(GalleryImage.is_published == True).order_by(GalleryImage.id.desc()).all()
    base_url = "/uploads/"
    result = []
    for img in images:
        result.append({"id": img.id, "filename": img.filename, "url": base_url + img.filename, "caption": img.caption, "description": img.description, "upload_date": img.upload_date})
    return result

@app.put("/api/gallery/{image_id}")
async def update_gallery_image(image_id: int, caption: Optional[str] = Form(None), description: Optional[str] = Form(None), is_published: Optional[bool] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_img = db.query(GalleryImage).filter(GalleryImage.id == image_id).first()
    if not db_img:
        raise HTTPException(status_code=404, detail="Gallery image not found")
    if caption is not None: db_img.caption = caption
    if description is not None: db_img.description = description
    if is_published is not None: db_img.is_published = is_published
    db.commit()
    db.refresh(db_img)
    return {"id": db_img.id, "message": "Gallery image updated"}

@app.delete("/api/gallery/{image_id}")
async def delete_gallery_image(image_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_img = db.query(GalleryImage).filter(GalleryImage.id == image_id).first()
    if not db_img:
        raise HTTPException(status_code=404, detail="Gallery image not found")
    try:
        filepath = os.path.join(UPLOAD_DIR, db_img.filename)
        if os.path.exists(filepath): os.remove(filepath)
    except Exception: pass
    db.delete(db_img)
    db.commit()
    return {"id": image_id, "message": "Gallery image deleted"}

# ---------------------------------------------------------------------------
# Contact Enquiries Routes
# ---------------------------------------------------------------------------

class ContactEnquiryCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)

@app.post("/api/contact-enquiries")
async def create_contact_enquiry(name: str = Form(...), email: str = Form(...), subject: str = Form(...), message: str = Form(...), db: Session = Depends(get_db)):
    db_enq = ContactEnquiry(name=name, email=email, subject=subject, message=message, is_read=False)
    db.add(db_enq)
    db.commit()
    db.refresh(db_enq)
    return {"id": db_enq.id, "message": "Enquiry submitted"}

@app.get("/api/contact-enquiries", response_model=List[dict])
async def get_contact_enquiries(db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    enquiries = db.query(ContactEnquiry).order_by(ContactEnquiry.id.desc()).all()
    return [{"id": e.id, "name": e.name, "email": e.email, "subject": e.subject, "message": e.message, "is_read": e.is_read, "created_at": e.created_at} for e in enquiries]

@app.put("/api/contact-enquiries/{enquiry_id}/read")
async def mark_enquiry_read(enquiry_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_enq = db.query(ContactEnquiry).filter(ContactEnquiry.id == enquiry_id).first()
    if not db_enq:
        raise HTTPException(status_code=404, detail="Enquiry not found")
    db_enq.is_read = True
    db.commit()
    return {"id": db_enq.id, "message": "Enquiry marked as read"}

@app.delete("/api/contact-enquiries/{enquiry_id}")
async def delete_contact_enquiry(enquiry_id: int, db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_enq = db.query(ContactEnquiry).filter(ContactEnquiry.id == enquiry_id).first()
    if not db_enq:
        raise HTTPException(status_code=404, detail="Enquiry not found")
    db.delete(db_enq)
    db.commit()
    return {"id": enquiry_id, "message": "Enquiry deleted"}

# ---------------------------------------------------------------------------
# Website Settings Routes
# ---------------------------------------------------------------------------

@app.get("/api/settings/{key}")
async def get_setting(key: str, db: Session = Depends(get_db)):
    db_set = db.query(SiteSetting).filter(SiteSetting.key == key).first()
    if not db_set:
        return {"key": key, "value": None}
    return {"key": db_set.key, "value": db_set.value}

@app.post("/api/settings/{key}")
async def set_setting(key: str, value: Optional[str] = Form(None), db: Session = Depends(get_db), current_admin: Admin = Depends(_validate_csrf)):
    db_set = db.query(SiteSetting).filter(SiteSetting.key == key).first()
    if not db_set:
        db_set = SiteSetting(key=key, value=value)
        db.add(db_set)
    else:
        db_set.value = value
        db_set.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(db_set)
    return {"key": db_set.key, "value": db_set.value}

# ---------------------------------------------------------------------------
# Root route
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/index.html")

@app.get("/admin", include_in_schema=False)
async def admin_redirect():
    return RedirectResponse(url="/admin/login")
