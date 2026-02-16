from abc import ABC
from typing import TypeVar, Generic

T = TypeVar("T")


class BaseService(Generic[T], ABC):
    """
    Base service class that provides common service functionality.
    All specific services should inherit from this class.
    """
    
    def __init__(self, repository):
        self.repository = repository
    
    async def create(self, data: dict) -> T:
        """Create a new entity"""
        return await self.repository.create(data)
    
    async def get_by_id(self, id: str) -> T:
        """Get entity by ID"""
        return await self.repository.get(id)
    
    async def update(self, id: str, data: dict) -> T:
        """Update entity by ID"""
        return await self.repository.update(id, data)
    
    async def delete(self, id: str) -> bool:
        """Delete entity by ID"""
        return await self.repository.delete(id)
    
    async def get_all(self, skip: int = 0, limit: int = 100) -> list[T]:
        """Get all entities with pagination"""
        return await self.repository.get_all(skip=skip, limit=limit)