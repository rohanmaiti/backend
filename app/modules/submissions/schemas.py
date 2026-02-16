from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


class SubmissionResponse(BaseModel):
    id: str
    score: int  # percentage
    submitted_at: str
    session_id: str
    
    class Config:
        from_attributes = True


class DetailedResultsResponse(BaseModel):
    submission_id: str
    score: int
    submitted_at: str
    correct_count: int
    total_questions: int
    questions: List[Dict[str, Any]]


class SubmissionListResponse(BaseModel):
    submissions: List[SubmissionResponse]
    total: int
    skip: int
    limit: int


class QuestionResult(BaseModel):
    question_id: str
    question: str
    type: str
    options: Optional[Dict[str, Any]]
    user_answer: str
    is_correct: bool
    correct_answer: Optional[str] = None  # Only for creators