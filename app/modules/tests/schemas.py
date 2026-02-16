from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CreateTestRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    duration_minutes: int = Field(..., gt=0, le=1440)  # Max 24 hours
    start_window: Optional[datetime] = None
    end_window: Optional[datetime] = None
    requires_login: bool = False


class UpdateTestRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    duration_minutes: Optional[int] = Field(None, gt=0, le=1440)
    start_window: Optional[datetime] = None
    end_window: Optional[datetime] = None
    requires_login: Optional[bool] = None


class TestResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    duration_minutes: int
    total_questions: int
    start_window: Optional[str] = None
    end_window: Optional[str] = None
    requires_login: bool
    slug: str
    is_published: bool
    created_at: str
    
    class Config:
        from_attributes = True


class PublicTestResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    duration_minutes: int
    total_questions: int
    requires_login: bool
    slug: str


class TestListResponse(BaseModel):
    tests: List[TestResponse]
    total: int
    skip: int
    limit: int