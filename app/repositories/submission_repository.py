from app.repositories.base import BaseRepository
from app.db.models import Submission
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
import uuid


class SubmissionRepository(BaseRepository[Submission]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Submission)
    
    async def get_by_session_id(self, session_id: uuid.UUID) -> Optional[Submission]:
        """Get submission by session ID"""
        statement = select(self.model).where(self.model.session_id == session_id)
        result = await self.session.exec(statement)
        return result.first()
    
    async def get_test_submissions(self, test_id: uuid.UUID) -> List[Submission]:
        """Get all submissions for a test"""
        from app.db.models import ExamSession
        
        statement = (
            select(self.model)
            .join(ExamSession, self.model.session_id == ExamSession.id)
            .where(ExamSession.test_id == test_id)
            .order_by(self.model.submitted_at.desc())
        )
        result = await self.session.exec(statement)
        return result.all()
    
    async def get_user_submissions(
        self, 
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Submission]:
        """Get submissions by user"""
        from app.db.models import ExamSession
        
        statement = (
            select(self.model)
            .join(ExamSession, self.model.session_id == ExamSession.id)
            .where(ExamSession.user_id == user_id)
            .order_by(self.model.submitted_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.exec(statement)
        return result.all()