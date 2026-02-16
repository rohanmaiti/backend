from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List


class CreateQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1)
    type: str = Field(default="mcq", regex="^(mcq|text)$")
    options_json: Optional[Dict[str, Any]] = None
    correct_answer: str = Field(..., min_length=1)
    difficulty: Optional[str] = Field(default="medium", regex="^(easy|medium|hard)$")


class UpdateQuestionRequest(BaseModel):
    question: Optional[str] = Field(None, min_length=1)
    type: Optional[str] = Field(None, regex="^(mcq|text)$")
    options_json: Optional[Dict[str, Any]] = None
    correct_answer: Optional[str] = Field(None, min_length=1)
    difficulty: Optional[str] = Field(None, regex="^(easy|medium|hard)$")


class QuestionResponse(BaseModel):
    id: str
    question: str
    type: str
    options_json: Optional[Dict[str, Any]]
    difficulty: Optional[str]
    order_index: int
    correct_answer: Optional[str] = None  # Only included for test owners
    
    class Config:
        from_attributes = True


class QuestionSecureResponse(BaseModel):
    id: str
    question: str
    type: str
    options_json: Optional[Dict[str, Any]]
    difficulty: Optional[str]
    order_index: int
    
    class Config:
        from_attributes = True


class ReorderQuestionsRequest(BaseModel):
    questions: List[Dict[str, Any]] = Field(
        ..., 
        description="List of {id: question_id, order: new_order} objects"
    )


class QuestionListResponse(BaseModel):
    questions: List[QuestionResponse]
    total: int