"""
Lead Repository.

Data access layer for Lead entities.
"""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.models.lead import Lead
from src.models.email import Email, EmailStatus
from src.repositories.base import BaseRepository


class LeadRepository(BaseRepository[Lead]):
    """Repository for Lead entities."""
    
    model = Lead
    
    async def get_by_email(self, email: str) -> Lead | None:
        """Get a lead by email address.
        
        Args:
            email: Contact email
            
        Returns:
            Lead instance or None
        """
        query = select(Lead).where(Lead.contact_email == email.lower())
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_company(self, company_id: str) -> list[Lead]:
        """Get all leads for a company.
        
        Args:
            company_id: Company ID
            
        Returns:
            List of leads
        """
        query = (
            select(Lead)
            .where(Lead.company_id == company_id)
            .order_by(Lead.created_at.desc())
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def search(
        self,
        *,
        status: str | None = None,
        company_id: str | None = None,
        min_qualification_score: float | None = None,
        has_email: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Lead]:
        """Search leads with filters.
        
        Args:
            status: Filter by status
            company_id: Filter by company
            min_qualification_score: Minimum qualification score
            has_email: Filter by email presence
            limit: Maximum results
            offset: Results offset
            
        Returns:
            List of matching leads
        """
        query = select(Lead)
        
        if status:
            query = query.where(Lead.status == status)
        
        if company_id:
            query = query.where(Lead.company_id == company_id)
        
        if min_qualification_score is not None:
            query = query.where(Lead.qualification_score >= min_qualification_score)
        
        if has_email is True:
            query = query.where(Lead.contact_email.isnot(None))
        elif has_email is False:
            query = query.where(Lead.contact_email.is_(None))
        
        query = query.order_by(Lead.created_at.desc()).limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_with_company_and_emails(self, id: str) -> Lead | None:
        """Get a lead with company and emails loaded.
        
        Args:
            id: Lead ID
            
        Returns:
            Lead with relations loaded
        """
        query = (
            select(Lead)
            .where(Lead.id == id)
            .options(
                selectinload(Lead.company),
                selectinload(Lead.emails),
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_pending_enrichment(self, limit: int = 50) -> list[Lead]:
        """Get leads pending enrichment.
        
        Args:
            limit: Maximum results
            
        Returns:
            Leads with low enrichment confidence
        """
        query = (
            select(Lead)
            .where(Lead.enrichment_confidence < 0.5)
            .where(Lead.status.in_(["new", "qualified"]))
            .order_by(Lead.created_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_ready_for_outreach(self, limit: int = 50) -> list[Lead]:
        """Get leads ready for outreach.
        
        Args:
            limit: Maximum results
            
        Returns:
            Leads with personalization and no pending emails
        """
        # Get leads with personalization data
        query = (
            select(Lead)
            .where(Lead.personalized_hook.isnot(None))
            .where(Lead.value_proposition.isnot(None))
            .where(Lead.contact_email.isnot(None))
            .where(Lead.status == "qualified")
            .order_by(Lead.qualification_score.desc().nulls_last())
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def update_status(self, id: str, status: str) -> bool:
        """Update lead status.
        
        Args:
            id: Lead ID
            status: New status
            
        Returns:
            True if updated
        """
        result = await self.update(id, status=status)
        return result is not None
    
    async def set_personalization(
        self,
        id: str,
        *,
        personalized_hook: str,
        proposed_service: str,
        value_proposition: str,
    ) -> Lead | None:
        """Set personalization data for a lead.
        
        Args:
            id: Lead ID
            personalized_hook: Personalized opening
            proposed_service: Proposed service
            value_proposition: Value proposition
            
        Returns:
            Updated lead
        """
        return await self.update(
            id,
            personalized_hook=personalized_hook,
            proposed_service=proposed_service,
            value_proposition=value_proposition,
        )
