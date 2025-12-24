"""
Campaign Repository.

Data access layer for Email entities with campaign-like operations.
"""

from datetime import datetime

from sqlalchemy import select, and_

from src.models.email import Email, EmailStatus
from src.repositories.base import BaseRepository


class CampaignRepository(BaseRepository[Email]):
    """Repository for Email/Campaign operations."""
    
    model = Email
    
    async def get_by_lead(self, lead_id: str) -> list[Email]:
        """Get all emails for a lead.
        
        Args:
            lead_id: Lead ID
            
        Returns:
            List of emails
        """
        query = (
            select(Email)
            .where(Email.lead_id == lead_id)
            .order_by(Email.created_at.desc())
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_pending_review(self, limit: int = 50) -> list[Email]:
        """Get emails pending human review.
        
        Args:
            limit: Maximum results
            
        Returns:
            Emails pending review
        """
        query = (
            select(Email)
            .where(Email.status == EmailStatus.PENDING_REVIEW.value)
            .where(Email.compliance_approved == True)
            .order_by(Email.created_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_approved_unsent(self, limit: int = 50) -> list[Email]:
        """Get approved emails that haven't been sent.
        
        Args:
            limit: Maximum results
            
        Returns:
            Approved unsent emails
        """
        query = (
            select(Email)
            .where(Email.status == EmailStatus.APPROVED.value)
            .where(Email.compliance_approved == True)
            .where(Email.sent_at.is_(None))
            .order_by(Email.reviewed_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def approve(
        self,
        id: str,
        *,
        reviewed_by: str,
        review_notes: str | None = None,
    ) -> Email | None:
        """Approve an email for sending.
        
        Args:
            id: Email ID
            reviewed_by: Reviewer identifier
            review_notes: Optional review notes
            
        Returns:
            Updated email
        """
        return await self.update(
            id,
            status=EmailStatus.APPROVED.value,
            reviewed_by=reviewed_by,
            reviewed_at=datetime.utcnow(),
            review_notes=review_notes,
        )
    
    async def reject(
        self,
        id: str,
        *,
        reviewed_by: str,
        review_notes: str,
    ) -> Email | None:
        """Reject an email.
        
        Args:
            id: Email ID
            reviewed_by: Reviewer identifier
            review_notes: Rejection reason
            
        Returns:
            Updated email
        """
        return await self.update(
            id,
            status=EmailStatus.REJECTED.value,
            reviewed_by=reviewed_by,
            reviewed_at=datetime.utcnow(),
            review_notes=review_notes,
        )
    
    async def mark_sent(
        self,
        id: str,
        *,
        sent_at: datetime | None = None,
    ) -> Email | None:
        """Mark an email as sent.
        
        Args:
            id: Email ID
            sent_at: Send timestamp (defaults to now)
            
        Returns:
            Updated email
        """
        return await self.update(
            id,
            status=EmailStatus.SENT.value,
            sent_at=sent_at or datetime.utcnow(),
        )
    
    async def mark_failed(
        self,
        id: str,
        *,
        error: str,
    ) -> Email | None:
        """Mark an email as failed.
        
        Args:
            id: Email ID
            error: Error message
            
        Returns:
            Updated email
        """
        return await self.update(
            id,
            status=EmailStatus.FAILED.value,
            send_error=error,
        )
    
    async def set_compliance_status(
        self,
        id: str,
        *,
        approved: bool,
        notes: str | None = None,
    ) -> Email | None:
        """Set compliance check result.
        
        Args:
            id: Email ID
            approved: Whether compliance passed
            notes: Compliance notes
            
        Returns:
            Updated email
        """
        new_status = (
            EmailStatus.PENDING_REVIEW.value
            if approved
            else EmailStatus.REJECTED.value
        )
        return await self.update(
            id,
            compliance_approved=approved,
            compliance_notes=notes,
            status=new_status,
        )
    
    async def get_stats(self) -> dict:
        """Get campaign statistics.
        
        Returns:
            Statistics dictionary
        """
        from sqlalchemy import func
        
        # Count by status
        query = (
            select(Email.status, func.count(Email.id))
            .group_by(Email.status)
        )
        result = await self.session.execute(query)
        status_counts = dict(result.all())
        
        return {
            "total": sum(status_counts.values()),
            "by_status": status_counts,
            "pending_review": status_counts.get(EmailStatus.PENDING_REVIEW.value, 0),
            "approved": status_counts.get(EmailStatus.APPROVED.value, 0),
            "sent": status_counts.get(EmailStatus.SENT.value, 0),
            "failed": status_counts.get(EmailStatus.FAILED.value, 0),
        }
