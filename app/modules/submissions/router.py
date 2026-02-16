from fastapi import APIRouter, HTTPException, status, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.dependency import get_database_session
from app.modules.submissions.schemas import (
    SubmissionResponse,
    DetailedResultsResponse,
    SubmissionListResponse
)
from app.services.submission_service import SubmissionService
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.session_repository import SessionRepository
from app.core.auth_middleware import get_current_user
import uuid

router = APIRouter(prefix="/submissions", tags=["Submissions"])


@router.get("/my", response_model=SubmissionListResponse)
async def get_my_submissions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get current user's submissions"""
    
    try:
        submission_repo = SubmissionRepository(session)
        question_repo = QuestionRepository(session)
        session_repo = SessionRepository(session)
        
        submission_service = SubmissionService(submission_repo, question_repo, session_repo)
        
        submissions = await submission_service.get_user_submissions(
            user_id=current_user.id,
            skip=skip,
            limit=limit
        )
        
        submission_responses = [
            SubmissionResponse(
                id=str(submission.id),
                score=submission.score,
                submitted_at=submission.submitted_at.isoformat(),
                session_id=str(submission.session_id)
            )
            for submission in submissions
        ]
        
        return SubmissionListResponse(
            submissions=submission_responses,
            total=len(submissions),  # TODO: Add proper count
            skip=skip,
            limit=limit
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get submissions"
        )


@router.get("/{submission_id}", response_model=DetailedResultsResponse)
async def get_submission_details(
    submission_id: str = Path(..., description="Submission ID"),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get detailed submission results"""
    
    try:
        submission_uuid = uuid.UUID(submission_id)
        
        submission_repo = SubmissionRepository(session)
        question_repo = QuestionRepository(session)
        session_repo = SessionRepository(session)
        
        submission_service = SubmissionService(submission_repo, question_repo, session_repo)
        
        results = await submission_service.get_detailed_results(
            submission_id=submission_uuid,
            user_id=current_user.id
        )
        
        if not results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Submission not found or access denied"
            )
        
        return DetailedResultsResponse(**results)
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid submission ID"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get submission details"
        )


@router.get("/session/{session_id}", response_model=SubmissionResponse)
async def get_submission_by_session(
    session_id: str = Path(..., description="Session ID"),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get submission by session ID"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        submission_repo = SubmissionRepository(session)
        question_repo = QuestionRepository(session)
        session_repo = SessionRepository(session)
        
        submission_service = SubmissionService(submission_repo, question_repo, session_repo)
        
        submission = await submission_service.get_submission_by_session(session_uuid)
        
        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Submission not found"
            )
        
        return SubmissionResponse(
            id=str(submission.id),
            score=submission.score,
            submitted_at=submission.submitted_at.isoformat(),
            session_id=str(submission.session_id)
        )
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid session ID"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get submission"
        )


@router.get("/test/{test_id}", response_model=SubmissionListResponse)
async def get_test_submissions(
    test_id: str = Path(..., description="Test ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get all submissions for a test (test creator only)"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        
        submission_repo = SubmissionRepository(session)
        question_repo = QuestionRepository(session)
        session_repo = SessionRepository(session)
        
        submission_service = SubmissionService(submission_repo, question_repo, session_repo)
        
        submissions = await submission_service.get_test_submissions(
            test_id=test_uuid,
            creator_id=current_user.id
        )
        
        submission_responses = [
            SubmissionResponse(
                id=str(submission.id),
                score=submission.score,
                submitted_at=submission.submitted_at.isoformat(),
                session_id=str(submission.session_id)
            )
            for submission in submissions[skip:skip+limit]
        ]
        
        return SubmissionListResponse(
            submissions=submission_responses,
            total=len(submissions),
            skip=skip,
            limit=limit
        )
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get test submissions"
        )