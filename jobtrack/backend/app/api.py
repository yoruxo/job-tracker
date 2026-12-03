import io
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from pypdf import PdfReader
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from . import ai
from .auth import check_pw, current_user, hash_pw, make_token
from .db import get_db
from .models import STAGES, Analysis, Application, Resume, User
from .schemas import *

router = APIRouter(prefix="/api")

# ---- auth ----
@router.post("/auth/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "An account with this email already exists.")
    u = User(email=body.email.lower(), name=body.name, password_hash=hash_pw(body.password))
    db.add(u); db.commit()
    return {"access_token": make_token(u.id), "token_type": "bearer"}

@router.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == form.username.lower()))
    if not u or not check_pw(form.password, u.password_hash):
        raise HTTPException(401, "Email or password is incorrect.")
    return {"access_token": make_token(u.id), "token_type": "bearer"}

@router.get("/auth/me")
def me(u: User = Depends(current_user)):
    return {"id": u.id, "email": u.email, "name": u.name}

@router.delete("/auth/me", status_code=204)
def delete_account(u: User = Depends(current_user), db: Session = Depends(get_db)):
    for a in db.scalars(select(Application).where(Application.user_id == u.id)).all(): db.delete(a)
    db.query(Resume).filter_by(user_id=u.id).delete()
    db.delete(u); db.commit()

# ---- applications ----
def owned_app(app_id: int, u: User, db: Session) -> Application:
    a = db.get(Application, app_id)
    if not a or a.user_id != u.id: raise HTTPException(404, "Application not found.")
    return a

@router.get("/applications", response_model=list[ApplicationOut])
def list_apps(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Application).where(Application.user_id == u.id).order_by(Application.created_at.desc())).all()

@router.post("/applications", response_model=ApplicationOut, status_code=201)
def create_app(body: ApplicationIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    a = Application(user_id=u.id, **body.model_dump()); db.add(a); db.commit(); return a

@router.patch("/applications/{app_id}", response_model=ApplicationOut)
def update_app(app_id: int, body: ApplicationPatch, u: User = Depends(current_user), db: Session = Depends(get_db)):
    a = owned_app(app_id, u, db)
    for k, v in body.model_dump(exclude_unset=True).items(): setattr(a, k, v)
    if "interview_at" in body.model_fields_set: a.reminder_sent = False
    db.commit(); return a

@router.delete("/applications/{app_id}", status_code=204)
def delete_app(app_id: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned_app(app_id, u, db)); db.commit()

# ---- resumes + AI ----
@router.post("/resumes", response_model=ResumeOut, status_code=201)
async def upload_resume(file: UploadFile = File(...), u: User = Depends(current_user), db: Session = Depends(get_db)):
    raw = await file.read()
    if len(raw) > 5_000_000: raise HTTPException(413, "File is larger than 5 MB.")
    name = file.filename or "resume"
    try:
        text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages) if name.lower().endswith(".pdf") else raw.decode("utf-8")
    except Exception:
        raise HTTPException(422, "Could not read this file. Upload a text-based PDF or .txt file.")
    if len(text.strip()) < 50: raise HTTPException(422, "No readable text found. Scanned PDFs are not supported.")
    r = Resume(user_id=u.id, filename=name, text=text); db.add(r); db.commit(); return r

@router.get("/resumes", response_model=list[ResumeOut])
def list_resumes(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id.desc())).all()

@router.post("/applications/{app_id}/analyze", response_model=AnalysisOut)
def analyze(app_id: int, resume_id: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    a = owned_app(app_id, u, db)
    r = db.get(Resume, resume_id)
    if not r or r.user_id != u.id: raise HTTPException(404, "Resume not found.")
    if len(a.job_description.strip()) < 50: raise HTTPException(422, "Paste the job description into this application first.")
    result = ai.analyze(r.text, a.job_description)
    an = Analysis(application_id=a.id, resume_id=r.id, match_score=result["match_score"], result=result)
    db.add(an); db.commit(); return an

# ---- dashboard ----
@router.get("/stats")
def stats(u: User = Depends(current_user), db: Session = Depends(get_db)):
    by = dict(db.execute(select(Application.status, func.count()).where(Application.user_id == u.id).group_by(Application.status)).all())
    counts = {s: by.get(s, 0) for s in STAGES}
    total = sum(counts.values())
    applied = total - counts["wishlist"]
    advanced = counts["screening"] + counts["interview"] + counts["offer"]
    avg = db.scalar(select(func.avg(Analysis.match_score)).join(Application).where(Application.user_id == u.id))
    return {"total": total, "by_stage": counts,
            "response_rate": round(100 * advanced / applied) if applied else 0,
            "avg_match_score": round(avg) if avg is not None else None}
