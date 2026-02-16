"""
Complete session submission handler
Integrates session management with submission creation and scoring
"""

from app.services.session_service import SessionService
from app.services.submission_service import SubmissionService
from app.repositories.session_repository import SessionRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.question_repository import QuestionRepository
from app.utils.redis import redis_client
from app.workers.tasks import send_result_email, update_test_analytics
from typing import Dict, Any, Optional
import uuid
import logging

logger = logging.getLogger(__name__)


class SessionSubmissionService:
    def __init__(
        self,
        session_service: SessionService,
        submission_service: SubmissionService
    ):
        self.session_service = session_service
        self.submission_service = submission_service
    
    async def submit_and_score_session(
        self,
        session_id: uuid.UUID,
        final_answers: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Complete submission flow:
        1. Get saved answers from cache if not provided
        2. Submit session (marks as completed)
        3. Create submission with scoring
        4. Trigger background tasks (email, analytics)
        5. Clean up session cache
        """
        
        try:
            # 1. Get final answers
            if not final_answers:
                final_answers = await self.session_service.get_saved_answers(session_id)
                
                if not final_answers:
                    raise ValueError("No answers found for submission")
            
            # 2. Submit session
            session_submitted = await self.session_service.submit_session(
                session_id=session_id,
                final_answers=final_answers
            )
            
            if not session_submitted:
                raise ValueError("Failed to submit session")
            
            # 3. Create submission and calculate score
            submission = await self.submission_service.create_submission(
                session_id=session_id,
                answers=final_answers
            )
            
            if not submission:
                raise ValueError("Failed to create submission")
            
            # 4. Get session details for notifications
            session_status = await self.session_service.get_session_status(session_id)
            
            # 5. Trigger background tasks
            await self._trigger_background_tasks(submission, session_status)
            
            return {
                "submission_id": str(submission.id),
                "score": submission.score,
                "submitted_at": submission.submitted_at.isoformat(),
                "status": "success",
                "message": "Session submitted and scored successfully"
            }
            
        except Exception as e:
            logger.error(f"Failed to submit session {session_id}: {e}")
            raise
    
    async def _trigger_background_tasks(self, submission, session_status):
        """Trigger background tasks for email and analytics"""
        
        try:
            # Get session from repository to get test details
            session_repo = SessionRepository(None)  # TODO: Pass session
            session = await session_repo.get_session_by_id(submission.session_id)
            
            if session:
                # Send email if user has email
                user_email = None
                if session.user_id:
                    # TODO: Get user email from user service
                    pass
                elif session.guest_email:
                    user_email = session.guest_email
                
                if user_email:
                    # Trigger email task
                    send_result_email.send(
                        user_email=user_email,
                        test_name="Test",  # TODO: Get actual test name
                        score=submission.score,
                        submission_id=str(submission.id)
                    )
                
                # Trigger analytics update
                update_test_analytics.send(
                    test_id=str(session.test_id),
                    new_score=submission.score
                )
        
        except Exception as e:
            logger.error(f"Failed to trigger background tasks: {e}")
            # Don't fail the submission if background tasks fail


# Utility function for easy access
async def submit_session_complete(
    session_id: uuid.UUID,
    final_answers: Optional[Dict[str, Any]] = None,
    session_service: SessionService = None,
    submission_service: SubmissionService = None
) -> Dict[str, Any]:
    """
    Convenience function for complete session submission
    """
    
    if not session_service or not submission_service:
        raise ValueError("Services must be provided")
    
    submission_handler = SessionSubmissionService(session_service, submission_service)
    return await submission_handler.submit_and_score_session(session_id, final_answers)