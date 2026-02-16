from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.db.dependency import get_database_session
from app.modules.tests.schemas import (
    CreateTestRequest, 
    UpdateTestRequest, 
    TestResponse, 
    PublicTestResponse,
    TestListResponse
)
from app.services.test_service import TestService
from app.repositories.test_repository import TestRepository
from app.core.auth_middleware import get_current_user, get_optional_current_user
import uuid

router = APIRouter(prefix="/tests", tags=["Tests"])


@router.post("/", response_model=TestResponse)
async def create_test(
    test_data: CreateTestRequest,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Create a new test"""
    
    try:
        test_repo = TestRepository(session)
        test_service = TestService(test_repo)
        
        test = await test_service.create_test(
            creator_id=current_user.id,
            name=test_data.name,
            description=test_data.description,
            duration_minutes=test_data.duration_minutes,
            start_window=test_data.start_window,
            end_window=test_data.end_window,
            requires_login=test_data.requires_login
        )
        
        return TestResponse(
            id=str(test.id),
            name=test.name,
            description=test.description,
            duration_minutes=test.duration_minutes,
            total_questions=test.total_questions,
            start_window=test.start_window.isoformat() if test.start_window else None,
            end_window=test.end_window.isoformat() if test.end_window else None,
            requires_login=test.requires_login,
            slug=test.slug,
            is_published=test.is_published,
            created_at=test.created_at.isoformat()
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create test"
        )


@router.get("/my", response_model=TestListResponse)
async def get_my_tests(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get current user's tests"""
    
    try:
        test_repo = TestRepository(session)
        test_service = TestService(test_repo)
        
        tests = await test_service.get_user_tests(
            creator_id=current_user.id,
            skip=skip,
            limit=limit
        )
        
        test_responses = [
            TestResponse(
                id=str(test.id),
                name=test.name,
                description=test.description,
                duration_minutes=test.duration_minutes,
                total_questions=test.total_questions,
                start_window=test.start_window.isoformat() if test.start_window else None,
                end_window=test.end_window.isoformat() if test.end_window else None,
                requires_login=test.requires_login,
                slug=test.slug,
                is_published=test.is_published,
                created_at=test.created_at.isoformat()
            )
            for test in tests
        ]
        
        return TestListResponse(
            tests=test_responses,
            total=len(tests),  # TODO: Add proper count query
            skip=skip,
            limit=limit
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get tests"
        )


@router.get("/public/{slug}", response_model=PublicTestResponse)
async def get_public_test(
    slug: str,
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get public test information by slug"""
    
    try:
        test_repo = TestRepository(session)
        test_service = TestService(test_repo)
        
        test_info = await test_service.get_public_test_info(slug)
        
        if not test_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or not available"
            )
        
        # Check if login is required
        if test_info["requires_login"] and not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Login required for this test"
            )
        
        return PublicTestResponse(**test_info)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get test information"
        )


@router.put("/{test_id}", response_model=TestResponse)
async def update_test(
    test_id: str,
    test_data: UpdateTestRequest,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Update a test"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        test_repo = TestRepository(session)
        test_service = TestService(test_repo)
        
        # Filter out None values
        update_data = {k: v for k, v in test_data.dict().items() if v is not None}
        
        updated_test = await test_service.update_test(
            test_id=test_uuid,
            creator_id=current_user.id,
            update_data=update_data
        )
        
        if not updated_test:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or permission denied"
            )
        
        return TestResponse(
            id=str(updated_test.id),
            name=updated_test.name,
            description=updated_test.description,
            duration_minutes=updated_test.duration_minutes,
            total_questions=updated_test.total_questions,
            start_window=updated_test.start_window.isoformat() if updated_test.start_window else None,
            end_window=updated_test.end_window.isoformat() if updated_test.end_window else None,
            requires_login=updated_test.requires_login,
            slug=updated_test.slug,
            is_published=updated_test.is_published,
            created_at=updated_test.created_at.isoformat()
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
            detail="Failed to update test"
        )


@router.post("/{test_id}/publish")
async def publish_test(
    test_id: str,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Publish a test"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        test_repo = TestRepository(session)
        test_service = TestService(test_repo)
        
        updated_test = await test_service.publish_test(
            test_id=test_uuid,
            creator_id=current_user.id
        )
        
        if not updated_test:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or permission denied"
            )
        
        return {"message": "Test published successfully"}
        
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
            detail="Failed to publish test"
        )


@router.delete("/{test_id}")
async def delete_test(
    test_id: str,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Delete a test"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        test_repo = TestRepository(session)
        test_service = TestService(test_repo)
        
        deleted = await test_service.delete_test(
            test_id=test_uuid,
            creator_id=current_user.id
        )
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or permission denied"
            )
        
        return {"message": "Test deleted successfully"}
        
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
            detail="Failed to delete test"
        )