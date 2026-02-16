from app.repositories.base import BaseRepository
from app.db.models import ExamSession
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid


class SessionRepository(BaseRepository[ExamSession]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ExamSession)
    
    async def get_user_session(
        self, 
        user_id: uuid.UUID, 
        test_id: uuid.UUID
    ) -> Optional[ExamSession]:
        """Get user's active session for a test"""
        statement = select(self.model).where(
            self.model.user_id == user_id,
            self.model.test_id == test_id
        )
        result = await self.session.exec(statement)
        return result.first()
    
    async def get_guest_session(
        self, 
        guest_email: str, 
        test_id: uuid.UUID
    ) -> Optional[ExamSession]:
        """Get guest's active session for a test"""
        statement = select(self.model).where(
            self.model.guest_email == guest_email,
            self.model.test_id == test_id
        )
        result = await self.session.exec(statement)
        return result.first()
    
    async def get_active_sessions(self, test_id: uuid.UUID) -> List[ExamSession]:
        """Get all active sessions for a test"""
        statement = select(self.model).where(
            self.model.test_id == test_id,
            self.model.status == "active"
        )
        result = await self.session.exec(statement)
        return result.all()
    
    async def get_session_by_id(self, session_id: uuid.UUID) -> Optional[ExamSession]:
        """Get session by ID"""
        return await self.get(session_id)
    
    async def update_session_status(
        self, 
        session_id: uuid.UUID, 
        status: str
    ) -> Optional[ExamSession]:
        """Update session status"""
        return await self.update(session_id, {"status": status})
    
    async def add_extra_time(
        self, 
        session_id: uuid.UUID, 
        extra_minutes: int
    ) -> Optional[ExamSession]:
        """Add extra time to a session"""
        session_obj = await self.get(session_id)
        if not session_obj:
            return None
        
        new_extra_time = session_obj.extra_time + extra_minutes
        return await self.update(session_id, {"extra_time": new_extra_time})
    
    async def get_expired_sessions(self) -> List[ExamSession]:
        """Get sessions that have expired"""
        now = datetime.utcnow()
        statement = select(self.model).where(
            self.model.expires_at < now,
            self.model.status == "active"
        )
        result = await self.session.exec(statement)
        return result.all()
    
    async def mark_sessions_expired(self, session_ids: List[uuid.UUID]) -> bool:
        """Mark multiple sessions as expired"""
        try:
            await self.session.execute(
                update(ExamSession)
                .where(ExamSession.id.in_(session_ids))
                .values(status="ended")
            )
            await self.session.commit()
            return True
        except Exception:
            await self.session.rollback()
            return False