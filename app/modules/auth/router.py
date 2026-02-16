from fastapi import APIRouter, HTTPException, status, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.dependency import get_database_session
from app.modules.auth.schemas import LoginRequest, RegisterRequest, TokenResponse, RefreshTokenRequest, UserResponse
from app.services.user_service import UserService
from app.repositories.user_repository import UserRepository
from app.core.security import (
    create_access_token, 
    create_refresh_token, 
    store_refresh_token,
    verify_refresh_token,
    revoke_refresh_token,
    blacklist_token
)
from app.core.auth_middleware import get_current_user, rate_limit
from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES
from datetime import timedelta

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse)
async def register(
    request: Request,
    user_data: RegisterRequest,
    session: AsyncSession = Depends(get_database_session)
):
    """Register a new user"""
    
    # Rate limiting
    await rate_limit(request, "register", max_attempts=5, window_minutes=1)
    
    try:
        user_repo = UserRepository(session)
        user_service = UserService(user_repo)
        
        # Create user
        user = await user_service.create_user(
            name=user_data.name,
            email=user_data.email,
            password=user_data.password
        )
        
        # Create tokens
        access_token = create_access_token(data={"sub": str(user.id)})
        refresh_token = create_refresh_token(user.id)
        
        # Store refresh token
        await store_refresh_token(user.id, refresh_token)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    login_data: LoginRequest,
    session: AsyncSession = Depends(get_database_session)
):
    """Authenticate user and return tokens"""
    
    # Rate limiting
    await rate_limit(request, "login", max_attempts=5, window_minutes=1)
    
    try:
        user_repo = UserRepository(session)
        user_service = UserService(user_repo)
        
        # Authenticate user
        user = await user_service.authenticate_user(
            email=login_data.email,
            password=login_data.password
        )
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Create tokens
        access_token = create_access_token(data={"sub": str(user.id)})
        refresh_token = create_refresh_token(user.id)
        
        # Store refresh token
        await store_refresh_token(user.id, refresh_token)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    session: AsyncSession = Depends(get_database_session)
):
    """Refresh access token using refresh token"""
    
    try:
        # Verify refresh token
        user_id = await verify_refresh_token(refresh_data.refresh_token)
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Create new tokens
        access_token = create_access_token(data={"sub": str(user_id)})
        new_refresh_token = create_refresh_token(user_id)
        
        # Store new refresh token (this invalidates the old one)
        await store_refresh_token(user_id, new_refresh_token)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.post("/logout")
async def logout(
    refresh_data: RefreshTokenRequest,
    current_user = Depends(get_current_user)
):
    """Logout user and invalidate tokens"""
    
    try:
        # Revoke refresh token
        await revoke_refresh_token(current_user.id)
        
        return {"message": "Successfully logged out"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user = Depends(get_current_user)
):
    """Get current user profile"""
    
    return UserResponse(
        id=str(current_user.id),
        name=current_user.name,
        email=current_user.email,
        created_at=current_user.created_at.isoformat()
    )