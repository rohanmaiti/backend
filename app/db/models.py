from sqlmodel import SQLModel, Field, Column
from sqlalchemy import JSON, Text, Index
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


class User(SQLModel, table=True):
    __tablename__ = "users"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    name: str = Field(max_length=100, nullable=False)
    email: str = Field(max_length=150, unique=True, nullable=False, index=True)
    password_hash: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.now, nullable=False)


class Test(SQLModel, table=True):
    __tablename__ = "tests"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    creator_id: uuid.UUID = Field(foreign_key="users.id", nullable=False, ondelete="CASCADE")
    name: str = Field(max_length=200, nullable=False)
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    total_questions: int = Field(default=0)
    duration_minutes: int = Field(nullable=False)
    start_window: Optional[datetime] = Field(default=None)
    end_window: Optional[datetime] = Field(default=None)
    requires_login: bool = Field(default=False)
    slug: str = Field(max_length=20, unique=True, nullable=False, index=True)
    is_published: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.now, nullable=False)


class PrefilledForm(SQLModel, table=True):
    __tablename__ = "prefilled_forms"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    test_id: uuid.UUID = Field(foreign_key="tests.id", nullable=False, ondelete="CASCADE")
    fields_json: Dict[str, Any] = Field(sa_column=Column(JSON), nullable=False)


class Question(SQLModel, table=True):
    __tablename__ = "questions"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    test_id: uuid.UUID = Field(foreign_key="tests.id", nullable=False, ondelete="CASCADE")
    type: str = Field(max_length=10, default="mcq")  # mcq/text
    question: str = Field(sa_column=Column(Text), nullable=False)
    options_json: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    correct_answer: str = Field(nullable=False)
    difficulty: Optional[str] = Field(default="medium", max_length=10)
    order_index: int = Field(default=0)


class Class(SQLModel, table=True):
    __tablename__ = "classes"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    creator_id: uuid.UUID = Field(foreign_key="users.id", nullable=False, ondelete="CASCADE")
    name: str = Field(max_length=100, nullable=False)


class ExamSession(SQLModel, table=True):
    __tablename__ = "exam_sessions"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    test_id: uuid.UUID = Field(foreign_key="tests.id", nullable=False, ondelete="CASCADE")
    user_id: Optional[uuid.UUID] = Field(
        default=None, 
        foreign_key="users.id", 
        nullable=True,
        ondelete="SET NULL"
    )
    guest_email: Optional[str] = Field(default=None, max_length=150)
    started_at: datetime = Field(default_factory=datetime.now, nullable=False)
    expires_at: datetime = Field(nullable=False)
    extra_time: int = Field(default=0)  # in minutes
    status: str = Field(default="active", max_length=20)  # active/paused/ended/submitted
    ip_address: Optional[str] = Field(default=None, max_length=45)
    device_info: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))


class Submission(SQLModel, table=True):
    __tablename__ = "submissions"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    session_id: uuid.UUID = Field(
        foreign_key="exam_sessions.id", 
        unique=True, 
        nullable=False,
        ondelete="CASCADE"
    )
    answers_json: Dict[str, Any] = Field(sa_column=Column(JSON), nullable=False)
    score: int = Field(default=0)
    submitted_at: datetime = Field(default_factory=datetime.now, nullable=False)


class Analytics(SQLModel, table=True):
    __tablename__ = "analytics"
    
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False
    )
    test_id: uuid.UUID = Field(foreign_key="tests.id", nullable=False, ondelete="CASCADE")
    avg_score: float = Field(default=0.0)
    highest_score: int = Field(default=0)
    attempt_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.now, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.now, nullable=False)
