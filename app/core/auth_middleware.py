from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from app.core.security import decode_access_token, is_token_blacklisted
from app.db.dependency import get_database_session
from app.repositories.user_repository import UserRepository
from app.utils.redis import redis_client
from sqlalchemy.ext.asyncio import AsyncSession
import time


security = HTTPBearer()


async def rate_limit(
    request: Request,
    key_prefix: str,
    max_attempts: int = 5,
    window_minutes: int = 1
) -> bool:
    """Rate limiting implementation"""
    client_ip = request.client.host
    key = f"{key_prefix}:{client_ip}"
    
    current_attempts = await redis_client.get(key) or 0
    
    if int(current_attempts) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Try again in {window_minutes} minute(s)."
        )
    
    # Increment attempts
    await redis_client.incr(key)
    await redis_client.expire(key, window_minutes * 60)
    return True


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_database_session)
):
    """Get current authenticated user from JWT token"""
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Check if token is blacklisted
        if await is_token_blacklisted(credentials.credentials):
            raise credentials_exception
        
        # Decode token
        payload = decode_access_token(credentials.credentials)
        if payload is None:
            raise credentials_exception
        
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        
        # Get user from database
        user_repo = UserRepository(session)
        user = await user_repo.get_by_id(user_id)
        
        if user is None:
            raise credentials_exception
            
        return user
        
    except Exception:
        raise credentials_exception


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    session: AsyncSession = Depends(get_database_session)
):
    """Get current user if token is provided, otherwise return None"""
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials, session)
    except HTTPException:
        return None