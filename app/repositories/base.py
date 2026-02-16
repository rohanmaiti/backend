from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List, Optional, Any, Dict
from sqlmodel import SQLModel, Session, select
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

T = TypeVar("T", bound=SQLModel)


class BaseRepository(Generic[T], ABC):
    def __init__(self, session: AsyncSession, model: type[T]):
        self.session = session
        self.model = model
    
    async def create(self, obj_data: Dict[str, Any]) -> T:
        """Create a new record"""
        db_obj = self.model(**obj_data)
        self.session.add(db_obj)
        await self.session.commit()
        await self.session.refresh(db_obj)
        return db_obj
    
    async def get(self, id: uuid.UUID) -> Optional[T]:
        """Get record by ID"""
        statement = select(self.model).where(self.model.id == id)
        result = await self.session.exec(statement)
        return result.first()
    
    async def get_by_field(self, field_name: str, value: Any) -> Optional[T]:
        """Get record by specific field"""
        statement = select(self.model).where(getattr(self.model, field_name) == value)
        result = await self.session.exec(statement)
        return result.first()
    
    async def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[T]:
        """Get all records with pagination and filtering"""
        statement = select(self.model)
        
        if filters:
            for field, value in filters.items():
                if hasattr(self.model, field):
                    statement = statement.where(getattr(self.model, field) == value)
        
        statement = statement.offset(skip).limit(limit)
        result = await self.session.exec(statement)
        return result.all()
    
    async def update(self, id: uuid.UUID, obj_data: Dict[str, Any]) -> Optional[T]:
        """Update record by ID"""
        db_obj = await self.get(id)
        if not db_obj:
            return None
        
        for field, value in obj_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        
        self.session.add(db_obj)
        await self.session.commit()
        await self.session.refresh(db_obj)
        return db_obj
    
    async def delete(self, id: uuid.UUID) -> bool:
        """Delete record by ID"""
        db_obj = await self.get(id)
        if not db_obj:
            return False
        
        await self.session.delete(db_obj)
        await self.session.commit()
        return True
    
    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count records with optional filtering"""
        from sqlalchemy import func
        
        statement = select(func.count()).select_from(self.model)
        
        if filters:
            for field, value in filters.items():
                if hasattr(self.model, field):
                    statement = statement.where(getattr(self.model, field) == value)
        
        result = await self.session.exec(statement)
        return result.one()