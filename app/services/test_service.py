from app.services.base import BaseService
from app.repositories.test_repository import TestRepository
from app.db.models import Test
from app.utils.common import generate_slug
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid


class TestService(BaseService[Test]):
    def __init__(self, test_repository: TestRepository):
        super().__init__(test_repository)
        self.repository = test_repository
    
    async def create_test(
        self,
        creator_id: uuid.UUID,
        name: str,
        description: Optional[str] = None,
        duration_minutes: int = 60,
        start_window: Optional[datetime] = None,
        end_window: Optional[datetime] = None,
        requires_login: bool = False
    ) -> Test:
        """Create a new test with unique slug"""
        
        # Generate unique slug
        slug = await self._generate_unique_slug()
        
        test_data = {
            "creator_id": creator_id,
            "name": name,
            "description": description,
            "duration_minutes": duration_minutes,
            "start_window": start_window,
            "end_window": end_window,
            "requires_login": requires_login,
            "slug": slug
        }
        
        return await self.repository.create(test_data)
    
    async def get_by_slug(self, slug: str, include_questions: bool = False) -> Optional[Test]:
        """Get test by slug"""
        return await self.repository.get_by_slug(slug)
    
    async def get_user_tests(
        self, 
        creator_id: uuid.UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Test]:
        """Get tests created by user"""
        return await self.repository.get_by_creator_id(creator_id, skip, limit)
    
    async def publish_test(self, test_id: uuid.UUID, creator_id: uuid.UUID) -> Optional[Test]:
        """Publish a test (only owner can publish)"""
        test = await self.repository.get(test_id)
        
        if not test or test.creator_id != creator_id:
            return None
        
        return await self.repository.update(test_id, {"is_published": True})
    
    async def unpublish_test(self, test_id: uuid.UUID, creator_id: uuid.UUID) -> Optional[Test]:
        """Unpublish a test (only owner can unpublish)"""
        test = await self.repository.get(test_id)
        
        if not test or test.creator_id != creator_id:
            return None
        
        return await self.repository.update(test_id, {"is_published": False})
    
    async def update_test(
        self,
        test_id: uuid.UUID,
        creator_id: uuid.UUID,
        update_data: Dict[str, Any]
    ) -> Optional[Test]:
        """Update test (only owner can update)"""
        test = await self.repository.get(test_id)
        
        if not test or test.creator_id != creator_id:
            return None
        
        # Don't allow updating slug directly
        update_data.pop("slug", None)
        update_data.pop("creator_id", None)
        
        return await self.repository.update(test_id, update_data)
    
    async def delete_test(self, test_id: uuid.UUID, creator_id: uuid.UUID) -> bool:
        """Delete test (only owner can delete)"""
        test = await self.repository.get(test_id)
        
        if not test or test.creator_id != creator_id:
            return False
        
        return await self.repository.delete(test_id)
    
    async def get_public_test_info(self, slug: str) -> Optional[Dict[str, Any]]:
        """Get public test information (for test takers)"""
        test = await self.repository.get_by_slug(slug)
        
        if not test or not test.is_published:
            return None
        
        # Check if test is within time window
        now = datetime.utcnow()
        if test.start_window and now < test.start_window:
            return None
        if test.end_window and now > test.end_window:
            return None
        
        return {
            "id": str(test.id),
            "name": test.name,
            "description": test.description,
            "duration_minutes": test.duration_minutes,
            "total_questions": test.total_questions,
            "requires_login": test.requires_login,
            "slug": test.slug
        }
    
    async def _generate_unique_slug(self, max_attempts: int = 10) -> str:
        """Generate a unique slug"""
        for _ in range(max_attempts):
            slug = generate_slug()
            if not await self.repository.slug_exists(slug):
                return slug
        
        # Fallback with timestamp
        import time
        return generate_slug() + str(int(time.time()))[-4:]