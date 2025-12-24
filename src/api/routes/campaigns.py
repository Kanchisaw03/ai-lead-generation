"""Campaign/Email Management Endpoints."""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.repositories.base import get_db_session
from src.repositories.campaign_repo import CampaignRepository

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])


class ApprovalRequest(BaseModel):
    """Email approval request."""
    reviewed_by: str
    review_notes: Optional[str] = None


class RejectionRequest(BaseModel):
    """Email rejection request."""
    reviewed_by: str
    review_notes: str


@router.get("/emails/pending")
async def get_pending_emails(limit: int = 50):
    """Get emails pending human review."""
    async with get_db_session() as session:
        repo = CampaignRepository(session)
        emails = await repo.get_pending_review(limit=limit)
        return {"emails": [e.to_dict() for e in emails], "count": len(emails)}


@router.get("/emails/{email_id}")
async def get_email(email_id: str):
    """Get email details."""
    async with get_db_session() as session:
        repo = CampaignRepository(session)
        email = await repo.get_by_id(email_id)
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        return {"email": email.to_dict()}


@router.post("/emails/{email_id}/approve")
async def approve_email(email_id: str, request: ApprovalRequest):
    """Approve an email for sending."""
    async with get_db_session() as session:
        repo = CampaignRepository(session)
        email = await repo.approve(
            email_id,
            reviewed_by=request.reviewed_by,
            review_notes=request.review_notes,
        )
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        return {"message": "Email approved", "email": email.to_dict()}


@router.post("/emails/{email_id}/reject")
async def reject_email(email_id: str, request: RejectionRequest):
    """Reject an email."""
    async with get_db_session() as session:
        repo = CampaignRepository(session)
        email = await repo.reject(
            email_id,
            reviewed_by=request.reviewed_by,
            review_notes=request.review_notes,
        )
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        return {"message": "Email rejected", "email": email.to_dict()}


@router.get("/stats")
async def get_campaign_stats():
    """Get campaign statistics."""
    async with get_db_session() as session:
        repo = CampaignRepository(session)
        stats = await repo.get_stats()
        return stats
