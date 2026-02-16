from app.services.base import BaseService
from app.repositories.user_repository import UserRepository
from app.db.models import User
from app.core.security import hash_password, verify_password
from typing import Optional, Dict, Any
import uuid


class UserService(BaseService[User]):
    def __init__(self, user_repository: UserRepository):
        super().__init__(user_repository)
        self.repository = user_repository
    
    async def create_user(self, name: str, email: str, password: str) -> User:
        """Create a new user with hashed password"""
        
        # Check if email already exists
        if await self.repository.email_exists(email):
            raise ValueError("Email already registered")
        
        # Hash password
        password_hash = hash_password(password)
        
        user_data = {
            "name": name,
            "email": email,
            "password_hash": password_hash
        }
        
        return await self.repository.create(user_data)
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        user = await self.repository.get_by_email(email)
        
        if not user:
            return None
        
        if not verify_password(password, user.password_hash):
            return None
        
        return user
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return await self.repository.get_by_email(email)
    
    async def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Get user by ID"""
        return await self.repository.get(user_id)
    
    async def update_password(self, user_id: uuid.UUID, new_password: str) -> bool:
        """Update user password"""
        password_hash = hash_password(new_password)
        
        updated_user = await self.repository.update(user_id, {"password_hash": password_hash})
        return updated_user is not None