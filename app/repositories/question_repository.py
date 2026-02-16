from app.repositories.base import BaseRepository
from app.db.models import Question
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from typing import Optional, List
import uuid


class QuestionRepository(BaseRepository[Question]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Question)
    
    async def get_by_test_id(self, test_id: uuid.UUID) -> List[Question]:
        """Get all questions for a test ordered by order_index"""
        statement = (
            select(self.model)
            .where(self.model.test_id == test_id)
            .order_by(self.model.order_index)
        )
        result = await self.session.exec(statement)
        return result.all()
    
    async def get_test_questions_secure(self, test_id: uuid.UUID) -> List[Question]:
        """Get questions without correct answers (for test takers)"""
        statement = (
            select(self.model)
            .where(self.model.test_id == test_id)
            .order_by(self.model.order_index)
        )
        result = await self.session.exec(statement)
        questions = result.all()
        
        # Remove correct answers for security
        for question in questions:
            question.correct_answer = None
        
        return questions
    
    async def get_question_with_answer(self, question_id: uuid.UUID) -> Optional[Question]:
        """Get question with correct answer (for validation)"""
        return await self.get(question_id)
    
    async def reorder_questions(self, test_id: uuid.UUID, question_orders: List[tuple[uuid.UUID, int]]):
        """Reorder questions by updating order_index"""
        for question_id, order_index in question_orders:
            await self.session.execute(
                update(Question)
                .where(Question.id == question_id, Question.test_id == test_id)
                .values(order_index=order_index)
            )
        await self.session.commit()
    
    async def get_next_order_index(self, test_id: uuid.UUID) -> int:
        """Get next order index for new question"""
        statement = (
            select(func.coalesce(func.max(Question.order_index), 0) + 1)
            .where(Question.test_id == test_id)
        )
        result = await self.session.exec(statement)
        return result.one()
    
    async def count_by_test_id(self, test_id: uuid.UUID) -> int:
        """Count questions in a test"""
        statement = (
            select(func.count())
            .select_from(Question)
            .where(Question.test_id == test_id)
        )
        result = await self.session.exec(statement)
        return result.one()