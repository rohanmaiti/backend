"""
Enhanced session router with complete submission flow
"""

from fastapi import APIRouter, HTTPException, status, Depends, Request, Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.dependency import get_database_session
from app.modules.sessions.schemas import *
from app.services.session_service import SessionService
from app.services.submission_service import SubmissionService
from app.services.session_submission_service import submit_session_complete
from app.repositories.session_repository import SessionRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.question_repository import QuestionRepository
from app.core.auth_middleware import get_current_user, get_optional_current_user
import uuid

enhanced_router = APIRouter(prefix="/sessions", tags=["Enhanced Sessions"])


@enhanced_router.post("/{session_id}/submit-complete")
async def submit_session_complete_endpoint(
    session_id: str = Path(..., description="Session ID"),
    submit_data: SubmitSessionRequest = None,
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Complete session submission with scoring and notifications"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        # Initialize repositories and services
        session_repo = SessionRepository(session)
        submission_repo = SubmissionRepository(session)
        question_repo = QuestionRepository(session)
        
        # Initialize services
        session_service = SessionService(session_repo, None)  # TODO: Add test_repo
        submission_service = SubmissionService(submission_repo, question_repo, session_repo)
        
        # Submit with complete flow
        result = await submit_session_complete(
            session_id=session_uuid,
            final_answers=submit_data.final_answers if submit_data else None,
            session_service=session_service,
            submission_service=submission_service
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Session submitted successfully"
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to submit session"
        )