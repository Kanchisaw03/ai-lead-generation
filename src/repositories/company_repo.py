"""
Company Repository.

Data access layer for Company entities.
"""

from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload

from src.models.company import Company
from src.repositories.base import BaseRepository


class CompanyRepository(BaseRepository[Company]):
    """Repository for Company entities."""
    
    model = Company
    
    async def get_by_domain(self, domain: str) -> Company | None:
        """Get a company by domain.
        
        Args:
            domain: Company domain (e.g., example.com)
            
        Returns:
            Company instance or None
        """
        query = select(Company).where(Company.domain == domain.lower())
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def search(
        self,
        *,
        industry: str | None = None,
        location: str | None = None,
        status: str | None = None,
        min_confidence: float | None = None,
        search_term: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Company]:
        """Search companies with filters.
        
        Args:
            industry: Filter by industry
            location: Filter by location
            status: Filter by status
            min_confidence: Minimum confidence score
            search_term: Search in name/domain
            limit: Maximum results
            offset: Results offset
            
        Returns:
            List of matching companies
        """
        query = select(Company)
        
        if industry:
            query = query.where(Company.industry.ilike(f"%{industry}%"))
        
        if location:
            query = query.where(Company.location.ilike(f"%{location}%"))
        
        if status:
            query = query.where(Company.status == status)
        
        if min_confidence is not None:
            query = query.where(Company.confidence_score >= min_confidence)
        
        if search_term:
            query = query.where(
                or_(
                    Company.company_name.ilike(f"%{search_term}%"),
                    Company.domain.ilike(f"%{search_term}%"),
                )
            )
        
        query = query.order_by(Company.created_at.desc()).limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_with_full_data(self, id: str) -> Company | None:
        """Get a company with all related data loaded.
        
        Args:
            id: Company ID
            
        Returns:
            Company with leads, website intel, and opportunities loaded
        """
        query = (
            select(Company)
            .where(Company.id == id)
            .options(
                selectinload(Company.leads),
                selectinload(Company.website_intelligence),
                selectinload(Company.opportunities),
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_pending_analysis(self, limit: int = 50) -> list[Company]:
        """Get companies pending website analysis.
        
        Args:
            limit: Maximum results
            
        Returns:
            Companies without website intelligence
        """
        from src.models.website_intel import WebsiteIntelligence
        
        subquery = select(WebsiteIntelligence.company_id)
        query = (
            select(Company)
            .where(Company.id.notin_(subquery))
            .where(Company.status == "discovered")
            .order_by(Company.confidence_score.desc())
            .limit(limit)
        )
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def update_status(self, id: str, status: str) -> bool:
        """Update company status.
        
        Args:
            id: Company ID
            status: New status
            
        Returns:
            True if updated
        """
        result = await self.update(id, status=status)
        return result is not None
