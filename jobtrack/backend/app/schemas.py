from datetime import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict

Stage = Literal["wishlist", "applied", "screening", "interview", "offer", "rejected"]

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str = ""

class ApplicationIn(BaseModel):
    company: str
    role: str
    status: Stage = "wishlist"
    job_url: str = ""
    job_description: str = ""
    notes: str = ""
    interview_at: datetime | None = None

class ApplicationPatch(BaseModel):
    company: str | None = None
    role: str | None = None
    status: Stage | None = None
    job_url: str | None = None
    job_description: str | None = None
    notes: str | None = None
    interview_at: datetime | None = None

class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resume_id: int
    match_score: int
    result: dict
    created_at: datetime

class ApplicationOut(ApplicationIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    analyses: list[AnalysisOut] = []

class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    created_at: datetime
