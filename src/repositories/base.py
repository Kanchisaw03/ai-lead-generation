"""
Base Repository and Database Session.

Provides the repository pattern abstraction for data access.
"""

from contextlib import asynccontextmanager
from typing import Any, Generic, TypeVar

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload

from src.config import settings
from src.models.base import Base

# Type variable for model classes
ModelT = TypeVar("ModelT", bound=Base)


# Create async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)

# Session factory
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Close database connections."""
    await engine.dispose()


@asynccontextmanager
async def get_db_session():
    """Get an async database session context manager.
    
    Usage:
        async with get_db_session() as session:
            repo = CompanyRepository(session)
            company = await repo.get_by_id("123")
    """
    session = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


class BaseRepository(Generic[ModelT]):
    """Base repository with common CRUD operations.
    
    All repositories inherit from this class for consistent data access.
    """
    
    model: type[ModelT]
    
    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.
        
        Args:
            session: SQLAlchemy async session
        """
        self.session = session
    
    async def get_by_id(
        self,
        id: str,
        *,
        load_relations: list[str] | None = None,
    ) -> ModelT | None:
        """Get a record by ID.
        
        Args:
            id: Record ID
            load_relations: Optional list of relationship names to eagerly load
            
        Returns:
            Model instance or None
        """
        query = select(self.model).where(self.model.id == id)
        
        if load_relations:
            for relation in load_relations:
                query = query.options(selectinload(getattr(self.model, relation)))
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        load_relations: list[str] | None = None,
    ) -> list[ModelT]:
        """Get all records with pagination.
        
        Args:
            limit: Maximum records to return
            offset: Number of records to skip
            load_relations: Optional list of relationship names to eagerly load
            
        Returns:
            List of model instances
        """
        query = select(self.model).limit(limit).offset(offset)
        
        if load_relations:
            for relation in load_relations:
                query = query.options(selectinload(getattr(self.model, relation)))
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def create(self, **data: Any) -> ModelT:
        """Create a new record.
        
        Args:
            **data: Field values for the new record
            
        Returns:
            Created model instance
        """
        instance = self.model(**data)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance
    
    async def update(self, id: str, **data: Any) -> ModelT | None:
        """Update a record by ID.
        
        Args:
            id: Record ID
            **data: Fields to update
            
        Returns:
            Updated model instance or None
        """
        stmt = (
            update(self.model)
            .where(self.model.id == id)
            .values(**data)
            .returning(self.model)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.scalar_one_or_none()
    
    async def delete(self, id: str) -> bool:
        """Delete a record by ID.
        
        Args:
            id: Record ID
            
        Returns:
            True if deleted, False if not found
        """
        stmt = delete(self.model).where(self.model.id == id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0
    
    async def count(self) -> int:
        """Count total records.
        
        Returns:
            Total count
        """
        from sqlalchemy import func
        query = select(func.count()).select_from(self.model)
        result = await self.session.execute(query)
        return result.scalar_one()
    
    async def exists(self, id: str) -> bool:
        """Check if a record exists.
        
        Args:
            id: Record ID
            
        Returns:
            True if exists
        """
        from sqlalchemy import exists as sql_exists
        query = select(sql_exists().where(self.model.id == id))
        result = await self.session.execute(query)
        return result.scalar_one()
