from app.repositories.base import BaseRepository
from app.db.models import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import uuid


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, User)
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        statement = select(self.model).where(self.model.email == email)
        result = await self.session.exec(statement)
        return result.first()
    
    async def email_exists(self, email: str) -> bool:
        """Check if email exists"""
        user = await self.get_by_email(email)
        return user is not None
    
    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID (string or UUID)"""
        try:
            if isinstance(user_id, str):
                user_id = uuid.UUID(user_id)
            return await super().get(user_id)
        except ValueError:
            return None