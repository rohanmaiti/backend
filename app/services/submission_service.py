from app.services.base import BaseService
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.session_repository import SessionRepository
from app.services.session_service import SessionService
from app.db.models import Submission, Question
from typing import Optional, Dict, Any, List, Tuple
import uuid
import json
import re


class SubmissionService(BaseService[Submission]):
    def __init__(
        self,
        submission_repository: SubmissionRepository,
        question_repository: QuestionRepository,
        session_repository: SessionRepository
    ):
        super().__init__(submission_repository)
        self.repository = submission_repository
        self.question_repository = question_repository
        self.session_repository = session_repository
    
    async def create_submission(
        self,
        session_id: uuid.UUID,
        answers: Dict[str, Any]
    ) -> Optional[Submission]:
        """Create submission and calculate score"""
        
        # Get session
        session = await self.session_repository.get_session_by_id(session_id)
        if not session:
            return None
        
        # Check if already submitted
        existing = await self.repository.get_by_session_id(session_id)
        if existing:
            return existing
        
        # Get all test questions with correct answers
        questions = await self.question_repository.get_by_test_id(session.test_id)
        
        # Calculate score
        score, max_score = await self._calculate_score(questions, answers)
        
        # Calculate percentage
        percentage = (score / max_score * 100) if max_score > 0 else 0
        
        submission_data = {
            "session_id": session_id,
            "answers_json": answers,
            "score": int(percentage)  # Store as percentage
        }
        
        return await self.repository.create(submission_data)
    
    async def get_submission_by_session(self, session_id: uuid.UUID) -> Optional[Submission]:
        """Get submission by session ID"""
        return await self.repository.get_by_session_id(session_id)
    
    async def get_test_submissions(
        self,
        test_id: uuid.UUID,
        creator_id: uuid.UUID
    ) -> List[Submission]:
        """Get all submissions for a test (only for test creator)"""
        
        # TODO: Verify test ownership
        return await self.repository.get_test_submissions(test_id)
    
    async def get_user_submissions(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Submission]:
        """Get user's submissions"""
        return await self.repository.get_user_submissions(user_id, skip, limit)
    
    async def get_detailed_results(
        self,
        submission_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None,
        creator_id: Optional[uuid.UUID] = None
    ) -> Optional[Dict[str, Any]]:
        """Get detailed submission results with question-by-question breakdown"""
        
        submission = await self.repository.get(submission_id)
        if not submission:
            return None
        
        # Get session details
        session = await self.session_repository.get_session_by_id(submission.session_id)
        if not session:
            return None
        
        # Authorization check
        if user_id and session.user_id != user_id:
            return None
        
        # Get questions with answers
        questions = await self.question_repository.get_by_test_id(session.test_id)
        
        # Analyze answers
        results = []
        correct_count = 0
        total_questions = len(questions)
        
        for question in questions:
            question_id = str(question.id)
            user_answer = submission.answers_json.get(question_id, "")
            correct_answer = question.correct_answer
            
            is_correct = await self._check_answer(question, user_answer, correct_answer)
            if is_correct:
                correct_count += 1
            
            question_result = {
                "question_id": question_id,
                "question": question.question,
                "type": question.type,
                "options": question.options_json,
                "user_answer": user_answer,
                "is_correct": is_correct,
                "order_index": question.order_index
            }
            
            # Include correct answer only for creator
            if creator_id:
                question_result["correct_answer"] = correct_answer
            
            results.append(question_result)
        
        # Sort by order_index
        results.sort(key=lambda x: x["order_index"])
        
        return {
            "submission_id": str(submission.id),
            "score": submission.score,
            "submitted_at": submission.submitted_at.isoformat(),
            "correct_count": correct_count,
            "total_questions": total_questions,
            "questions": results
        }
    
    async def _calculate_score(
        self,
        questions: List[Question],
        answers: Dict[str, Any]
    ) -> Tuple[int, int]:
        """Calculate score based on correct answers"""
        
        correct_count = 0
        total_questions = len(questions)
        
        for question in questions:
            question_id = str(question.id)
            user_answer = answers.get(question_id, "")
            correct_answer = question.correct_answer
            
            if await self._check_answer(question, user_answer, correct_answer):
                correct_count += 1
        
        return correct_count, total_questions
    
    async def _check_answer(
        self,
        question: Question,
        user_answer: str,
        correct_answer: str
    ) -> bool:
        """Check if user answer is correct"""
        
        if not user_answer or not correct_answer:
            return False
        
        # Normalize answers
        user_answer = str(user_answer).strip()
        correct_answer = str(correct_answer).strip()
        
        if question.type == "mcq":
            # Exact match for multiple choice
            return user_answer.lower() == correct_answer.lower()
        elif question.type == "text":
            # Text comparison with some tolerance
            return await self._compare_text_answers(user_answer, correct_answer)
        
        return False
    
    async def _compare_text_answers(self, user_answer: str, correct_answer: str) -> bool:
        """Compare text answers with some tolerance for variations"""
        
        # Normalize
        user_clean = re.sub(r'[^\w\s]', '', user_answer.lower().strip())
        correct_clean = re.sub(r'[^\w\s]', '', correct_answer.lower().strip())
        
        # Exact match
        if user_clean == correct_clean:
            return True
        
        # Check if all words match (different order allowed)
        user_words = set(user_clean.split())
        correct_words = set(correct_clean.split())
        
        if user_words == correct_words:
            return True
        
        # Check for substring match (more lenient)
        if len(correct_clean) > 3 and correct_clean in user_clean:
            return True
        
        return False