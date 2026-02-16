from fastapi import APIRouter, HTTPException, status, Depends, Request, Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.dependency import get_database_session
from app.modules.sessions.schemas import (
    StartSessionRequest,
    SessionResponse,
    SessionStatusResponse,
    AutosaveRequest,
    SubmitSessionRequest,
    SessionControlRequest,
    AddExtraTimeRequest,
    SessionListResponse
)
from app.services.session_service import SessionService
from app.services.test_service import TestService
from app.services.question_service import QuestionService
from app.repositories.session_repository import SessionRepository
from app.repositories.test_repository import TestRepository
from app.repositories.question_repository import QuestionRepository
from app.core.auth_middleware import get_current_user, get_optional_current_user
from app.utils.common import validate_email
import uuid

router = APIRouter(prefix="/sessions", tags=["Exam Sessions"])


@router.post("/start", response_model=SessionResponse)
async def start_session(
    request: Request,
    session_data: StartSessionRequest,
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Start a new exam session"""
    
    try:
        # Initialize services
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        question_repo = QuestionRepository(session)
        
        session_service = SessionService(session_repo, test_repo)
        test_service = TestService(test_repo)
        question_service = QuestionService(question_repo, test_repo)
        
        # Get test by slug
        test_info = await test_service.get_public_test_info(session_data.test_slug)
        if not test_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or not available"
            )
        
        # Check login requirements
        if test_info["requires_login"] and not current_user:
            if not session_data.guest_email:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Login or email required for this test"
                )
            
            if not validate_email(session_data.guest_email):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Valid email required"
                )
        
        # Get client info
        client_ip = request.client.host
        user_agent = request.headers.get("user-agent")
        
        # Start session
        exam_session = await session_service.start_session(
            test_id=uuid.UUID(test_info["id"]),
            user=current_user,
            guest_email=session_data.guest_email,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        if not exam_session:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot start session for this test"
            )
        
        # Get questions (without answers)
        questions = await question_service.get_test_questions(
            test_id=uuid.UUID(test_info["id"]),
            include_answers=False
        )
        
        # Get session status
        status_info = await session_service.get_session_status(exam_session.id)
        
        return SessionResponse(
            session_id=str(exam_session.id),
            test_name=test_info["name"],
            duration_minutes=test_info["duration_minutes"],
            remaining_seconds=status_info["remaining_seconds"],
            status=status_info["status"],
            started_at=status_info["started_at"],
            questions={
                "questions": [
                    {
                        "id": str(q.id),
                        "question": q.question,
                        "type": q.type,
                        "options": q.options_json,
                        "order_index": q.order_index
                    } for q in questions
                ],
                "total": len(questions)
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start session"
        )


@router.get("/{session_id}/status", response_model=SessionStatusResponse)
async def get_session_status(
    session_id: str = Path(..., description="Session ID"),
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get session status and remaining time"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        session_service = SessionService(session_repo, test_repo)
        
        status_info = await session_service.get_session_status(session_uuid)
        
        if not status_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        return SessionStatusResponse(**status_info)
        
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
            detail="Failed to get session status"
        )


@router.post("/{session_id}/autosave")
async def autosave_answers(
    session_id: str = Path(..., description="Session ID"),
    autosave_data: AutosaveRequest = None,
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Autosave answers during exam"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        session_service = SessionService(session_repo, test_repo)
        
        success = await session_service.autosave_answers(
            session_id=session_uuid,
            answers=autosave_data.answers
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to save answers"
            )
        
        return {"message": "Answers saved successfully"}
        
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
            detail="Failed to save answers"
        )


@router.post("/{session_id}/submit")
async def submit_session(
    session_id: str = Path(..., description="Session ID"),
    submit_data: SubmitSessionRequest = None,
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Submit exam session"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        session_service = SessionService(session_repo, test_repo)
        
        success = await session_service.submit_session(
            session_id=session_uuid,
            final_answers=submit_data.final_answers if submit_data else None
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to submit session"
            )
        
        return {"message": "Session submitted successfully"}
        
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
            detail="Failed to submit session"
        )


@router.post("/{session_id}/control")
async def control_session(
    session_id: str = Path(..., description="Session ID"),
    control_data: SessionControlRequest = None,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Control session (pause/resume/force end) - Admin only"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        session_service = SessionService(session_repo, test_repo)
        
        success = False
        
        if control_data.action == "pause":
            success = await session_service.pause_session(session_uuid)
        elif control_data.action == "resume":
            success = await session_service.resume_session(session_uuid)
        elif control_data.action == "force_end":
            success = await session_service.force_end_session(session_uuid, current_user.id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to {control_data.action} session"
            )
        
        return {"message": f"Session {control_data.action} successful"}
        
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
            detail=f"Failed to {control_data.action} session"
        )


@router.post("/{session_id}/extra-time")
async def add_extra_time(
    session_id: str = Path(..., description="Session ID"),
    time_data: AddExtraTimeRequest = None,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Add extra time to session - Admin only"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        session_service = SessionService(session_repo, test_repo)
        
        success = await session_service.add_extra_time(
            session_id=session_uuid,
            extra_minutes=time_data.minutes,
            admin_user_id=current_user.id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to add extra time"
            )
        
        return {"message": f"Added {time_data.minutes} minutes to session"}
        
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
            detail="Failed to add extra time"
        )


@router.get("/test/{test_id}", response_model=SessionListResponse)
async def get_test_sessions(
    test_id: str = Path(..., description="Test ID"),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get all sessions for a test - Test creator only"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        
        session_repo = SessionRepository(session)
        test_repo = TestRepository(session)
        session_service = SessionService(session_repo, test_repo)
        
        sessions = await session_service.get_test_sessions(
            test_id=test_uuid,
            creator_id=current_user.id
        )
        
        session_data = [
            {
                "id": str(s.id),
                "user_id": str(s.user_id) if s.user_id else None,
                "guest_email": s.guest_email,
                "status": s.status,
                "started_at": s.started_at.isoformat(),
                "expires_at": s.expires_at.isoformat(),
                "extra_time": s.extra_time,
                "ip_address": s.ip_address
            } for s in sessions
        ]
        
        active_count = len([s for s in sessions if s.status == "active"])
        
        return SessionListResponse(
            sessions=session_data,
            active_count=active_count,
            total_count=len(sessions)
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
            detail="Failed to get test sessions"
        )