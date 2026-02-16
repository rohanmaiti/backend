from app.services.base import BaseService
from app.repositories.question_repository import QuestionRepository
from app.repositories.test_repository import TestRepository
from app.db.models import Question
from typing import Optional, List, Dict, Any
import uuid


class QuestionService(BaseService[Question]):
    def __init__(
        self, 
        question_repository: QuestionRepository,
        test_repository: TestRepository
    ):
        super().__init__(question_repository)
        self.repository = question_repository
        self.test_repository = test_repository
    
    async def create_question(
        self,
        test_id: uuid.UUID,
        creator_id: uuid.UUID,
        question_text: str,
        question_type: str = "mcq",
        options: Optional[Dict[str, Any]] = None,
        correct_answer: str = "",
        difficulty: Optional[str] = "medium"
    ) -> Optional[Question]:
        """Create a new question for a test"""
        
        # Verify test ownership
        test = await self.test_repository.get(test_id)
        if not test or test.creator_id != creator_id:
            return None
        
        # Get next order index
        order_index = await self.repository.get_next_order_index(test_id)
        
        question_data = {
            "test_id": test_id,
            "type": question_type,
            "question": question_text,
            "options_json": options,
            "correct_answer": correct_answer,
            "difficulty": difficulty,
            "order_index": order_index
        }
        
        question = await self.repository.create(question_data)
        
        # Update test question count
        await self.test_repository.update_question_count(test_id)
        
        return question
    
    async def get_test_questions(
        self, 
        test_id: uuid.UUID, 
        creator_id: Optional[uuid.UUID] = None,
        include_answers: bool = False
    ) -> List[Question]:
        """Get questions for a test"""
        
        if include_answers and creator_id:
            # Verify test ownership for answers
            test = await self.test_repository.get(test_id)
            if not test or test.creator_id != creator_id:
                include_answers = False
        
        if include_answers:
            return await self.repository.get_by_test_id(test_id)
        else:
            return await self.repository.get_test_questions_secure(test_id)
    
    async def update_question(
        self,
        question_id: uuid.UUID,
        creator_id: uuid.UUID,
        update_data: Dict[str, Any]
    ) -> Optional[Question]:
        """Update a question (only test owner can update)"""
        
        question = await self.repository.get(question_id)
        if not question:
            return None
        
        # Verify test ownership
        test = await self.test_repository.get(question.test_id)
        if not test or test.creator_id != creator_id:
            return None
        
        return await self.repository.update(question_id, update_data)
    
    async def delete_question(
        self,
        question_id: uuid.UUID,
        creator_id: uuid.UUID
    ) -> bool:
        """Delete a question (only test owner can delete)"""
        
        question = await self.repository.get(question_id)
        if not question:
            return False
        
        # Verify test ownership
        test = await self.test_repository.get(question.test_id)
        if not test or test.creator_id != creator_id:
            return False
        
        # Delete question
        success = await self.repository.delete(question_id)
        
        if success:
            # Update test question count
            await self.test_repository.update_question_count(question.test_id)
        
        return success
    
    async def reorder_questions(
        self,
        test_id: uuid.UUID,
        creator_id: uuid.UUID,
        question_orders: List[Dict[str, Any]]
    ) -> bool:
        """Reorder questions in a test"""
        
        # Verify test ownership
        test = await self.test_repository.get(test_id)
        if not test or test.creator_id != creator_id:
            return False
        
        # Convert to tuples for repository method
        order_tuples = [
            (uuid.UUID(item["id"]), item["order"])
            for item in question_orders
        ]
        
        await self.repository.reorder_questions(test_id, order_tuples)
        return True
    
    async def get_question_for_validation(self, question_id: uuid.UUID) -> Optional[Question]:
        """Get question with correct answer for validation during submission"""
        return await self.repository.get_question_with_answer(question_id)