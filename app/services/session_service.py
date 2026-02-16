from app.services.base import BaseService
from app.repositories.session_repository import SessionRepository
from app.repositories.test_repository import TestRepository
from app.db.models import ExamSession, User
from app.utils.redis import redis_client
from app.utils.common import calculate_expiry, parse_user_agent
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import uuid
import json
import logging

logger = logging.getLogger(__name__)


class SessionService(BaseService[ExamSession]):
    def __init__(
        self, 
        session_repository: SessionRepository,
        test_repository: TestRepository
    ):
        super().__init__(session_repository)
        self.repository = session_repository
        self.test_repository = test_repository
    
    async def start_session(
        self,
        test_id: uuid.UUID,
        user: Optional[User] = None,
        guest_email: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Optional[ExamSession]:
        """Start a new exam session"""
        
        # Get test details
        test = await self.test_repository.get(test_id)
        if not test or not test.is_published:
            return None
        
        # Check time window
        now = datetime.utcnow()
        if test.start_window and now < test.start_window:
            return None
        if test.end_window and now > test.end_window:
            return None
        
        # Check if user already has a session
        existing_session = None
        if user:
            existing_session = await self.repository.get_user_session(user.id, test_id)
        elif guest_email:
            existing_session = await self.repository.get_guest_session(guest_email, test_id)
        
        if existing_session and existing_session.status in ["active", "paused"]:
            return existing_session
        
        # Calculate expiry time
        expires_at = calculate_expiry(test.duration_minutes)
        
        # Create session
        session_data = {
            "test_id": test_id,
            "user_id": user.id if user else None,
            "guest_email": guest_email if not user else None,
            "expires_at": expires_at,
            "ip_address": ip_address,
            "device_info": parse_user_agent(user_agent) if user_agent else None
        }
        
        session = await self.repository.create(session_data)
        
        # Initialize session cache
        await self._init_session_cache(session)
        
        return session
    
    async def get_session_status(self, session_id: uuid.UUID) -> Optional[Dict[str, Any]]:
        """Get session status and remaining time"""
        
        # Try cache first
        cached_session = await redis_client.get(f"session:{session_id}")
        if cached_session:
            return cached_session
        
        # Fallback to database
        session = await self.repository.get_session_by_id(session_id)
        if not session:
            return None
        
        # Calculate remaining time
        now = datetime.utcnow()
        total_duration = session.expires_at - session.started_at
        elapsed = now - session.started_at
        remaining = max(timedelta(0), total_duration - elapsed + timedelta(minutes=session.extra_time))
        
        status_data = {
            "session_id": str(session.id),
            "status": session.status,
            "remaining_seconds": int(remaining.total_seconds()),
            "started_at": session.started_at.isoformat(),
            "expires_at": session.expires_at.isoformat()
        }
        
        # Update cache
        await redis_client.set(f"session:{session_id}", status_data, ttl=60)
        
        return status_data
    
    async def autosave_answers(
        self,
        session_id: uuid.UUID,
        answers: Dict[str, Any]
    ) -> bool:
        """Autosave answers to Redis cache"""
        
        # Verify session is active
        session = await self.repository.get_session_by_id(session_id)
        if not session or session.status != "active":
            return False
        
        # Check if session has expired
        if datetime.utcnow() > session.expires_at:
            await self.repository.update_session_status(session_id, "ended")
            return False
        
        # Update cache
        cache_key = f"answers:{session_id}"
        success = await redis_client.set(cache_key, answers, ttl=3600)  # 1 hour TTL
        
        return success
    
    async def get_saved_answers(self, session_id: uuid.UUID) -> Optional[Dict[str, Any]]:
        """Get saved answers from cache"""
        cache_key = f"answers:{session_id}"
        return await redis_client.get(cache_key)
    
    async def submit_session(
        self,
        session_id: uuid.UUID,
        final_answers: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Submit session and mark as completed"""
        
        session = await self.repository.get_session_by_id(session_id)
        if not session or session.status not in ["active", "paused"]:
            return False
        
        # Update session status
        await self.repository.update_session_status(session_id, "submitted")
        
        # Get final answers from cache if not provided
        if not final_answers:
            final_answers = await self.get_saved_answers(session_id)
        
        # Clean up cache
        await self._cleanup_session_cache(session_id)
        
        return True
    
    async def pause_session(self, session_id: uuid.UUID) -> bool:
        """Pause an active session"""
        session = await self.repository.get_session_by_id(session_id)
        if not session or session.status != "active":
            return False
        
        await self.repository.update_session_status(session_id, "paused")
        
        # Update cache
        await self._update_session_cache(session_id, {"status": "paused"})
        
        return True
    
    async def resume_session(self, session_id: uuid.UUID) -> bool:
        """Resume a paused session"""
        session = await self.repository.get_session_by_id(session_id)
        if not session or session.status != "paused":
            return False
        
        # Check if session has expired
        if datetime.utcnow() > session.expires_at:
            await self.repository.update_session_status(session_id, "ended")
            return False
        
        await self.repository.update_session_status(session_id, "active")
        
        # Update cache
        await self._update_session_cache(session_id, {"status": "active"})
        
        return True
    
    async def add_extra_time(
        self,
        session_id: uuid.UUID,
        extra_minutes: int,
        admin_user_id: uuid.UUID
    ) -> bool:
        """Add extra time to a session"""
        
        updated_session = await self.repository.add_extra_time(session_id, extra_minutes)
        if not updated_session:
            return False
        
        # Update cache
        await self._update_session_cache(session_id, {"extra_time": updated_session.extra_time})
        
        logger.info(f"Admin {admin_user_id} added {extra_minutes} minutes to session {session_id}")
        
        return True
    
    async def force_end_session(
        self,
        session_id: uuid.UUID,
        admin_user_id: uuid.UUID
    ) -> bool:
        """Force end a session"""
        
        session = await self.repository.update_session_status(session_id, "ended")
        if not session:
            return False
        
        # Clean up cache
        await self._cleanup_session_cache(session_id)
        
        logger.info(f"Admin {admin_user_id} force ended session {session_id}")
        
        return True
    
    async def get_test_sessions(
        self,
        test_id: uuid.UUID,
        creator_id: uuid.UUID
    ) -> List[ExamSession]:
        """Get all sessions for a test (only for test creator)"""
        
        # Verify test ownership
        test = await self.test_repository.get(test_id)
        if not test or test.creator_id != creator_id:
            return []
        
        return await self.repository.get_active_sessions(test_id)
    
    async def cleanup_expired_sessions(self) -> int:
        """Cleanup expired sessions - should be run as background task"""
        
        expired_sessions = await self.repository.get_expired_sessions()
        if not expired_sessions:
            return 0
        
        session_ids = [session.id for session in expired_sessions]
        
        # Mark as expired in database
        success = await self.repository.mark_sessions_expired(session_ids)
        
        if success:
            # Clean up Redis cache
            for session_id in session_ids:
                await self._cleanup_session_cache(session_id)
        
        return len(session_ids)
    
    async def _init_session_cache(self, session: ExamSession) -> None:
        """Initialize session in Redis cache"""
        cache_data = {
            "session_id": str(session.id),
            "status": session.status,
            "started_at": session.started_at.isoformat(),
            "expires_at": session.expires_at.isoformat(),
            "extra_time": session.extra_time
        }
        
        await redis_client.set(
            f"session:{session.id}",
            cache_data,
            ttl=int((session.expires_at - session.started_at).total_seconds()) + 3600
        )
    
    async def _update_session_cache(
        self,
        session_id: uuid.UUID,
        update_data: Dict[str, Any]
    ) -> None:
        """Update session cache"""
        cached_session = await redis_client.get(f"session:{session_id}")
        if cached_session:
            cached_session.update(update_data)
            await redis_client.set(f"session:{session_id}", cached_session)
    
    async def _cleanup_session_cache(self, session_id: uuid.UUID) -> None:
        """Clean up session cache"""
        await redis_client.delete(f"session:{session_id}")
        await redis_client.delete(f"answers:{session_id}")