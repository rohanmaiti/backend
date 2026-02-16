from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, Any
from datetime import datetime


class StartSessionRequest(BaseModel):
    test_slug: str = Field(..., description="Test slug to start session for")
    guest_email: Optional[EmailStr] = Field(None, description="Guest email if not logged in")


class SessionResponse(BaseModel):
    session_id: str
    test_name: str
    duration_minutes: int
    remaining_seconds: int
    status: str
    started_at: str
    questions: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class SessionStatusResponse(BaseModel):
    session_id: str
    status: str  # active, paused, ended, submitted
    remaining_seconds: int
    started_at: str
    expires_at: str


class AutosaveRequest(BaseModel):
    answers: Dict[str, Any] = Field(..., description="Question answers as {question_id: answer}")


class SubmitSessionRequest(BaseModel):
    final_answers: Optional[Dict[str, Any]] = None


class SessionControlRequest(BaseModel):
    action: str = Field(..., regex="^(pause|resume|force_end)$")


class AddExtraTimeRequest(BaseModel):
    minutes: int = Field(..., gt=0, le=60, description="Extra minutes to add (max 60)")


class SessionListResponse(BaseModel):
    sessions: list[Dict[str, Any]]
    active_count: int
    total_count: int