from app.repositories.base import BaseRepository
from app.db.models import Test, Question
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
import uuid


class TestRepository(BaseRepository[Test]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Test)
    
    async def get_by_slug(self, slug: str) -> Optional[Test]:
        """Get test by slug"""
        statement = select(self.model).where(self.model.slug == slug)
        result = await self.session.exec(statement)
        return result.first()
    
    async def get_by_creator_id(
        self, 
        creator_id: uuid.UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Test]:
        """Get tests by creator ID"""
        statement = (
            select(self.model)
            .where(self.model.creator_id == creator_id)
            .order_by(self.model.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.exec(statement)
        return result.all()
    
    async def slug_exists(self, slug: str) -> bool:
        """Check if slug exists"""
        test = await self.get_by_slug(slug)
        return test is not None
    
    async def get_published_tests(
        self, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Test]:
        """Get published tests"""
        statement = (
            select(self.model)
            .where(self.model.is_published == True)
            .order_by(self.model.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.exec(statement)
        return result.all()
    
    async def update_question_count(self, test_id: uuid.UUID) -> bool:
        """Update total_questions count for a test"""
        # Count questions for this test
        count_statement = (
            select(func.count())
            .select_from(Question)
            .where(Question.test_id == test_id)
        )
        result = await self.session.exec(count_statement)
        question_count = result.one()
        
        # Update test
        updated_test = await self.update(test_id, {"total_questions": question_count})
        return updated_test is not None