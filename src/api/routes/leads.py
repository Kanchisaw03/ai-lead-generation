"""Lead and Company Management Endpoints."""
from typing import Optional
from fastapi import APIRouter, HTTPException

from src.repositories.base import get_db_session
from src.repositories.lead_repo import LeadRepository
from src.repositories.company_repo import CompanyRepository

router = APIRouter(prefix="/leads", tags=["Leads"])


# ============================================================================
# COMPANIES (must be before /{lead_id} to avoid route conflicts)
# ============================================================================

@router.get("/companies")
async def list_companies(
    industry: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
):
    """List companies with filtering."""
    async with get_db_session() as session:
        repo = CompanyRepository(session)
        companies = await repo.search(industry=industry, status=status, limit=limit, offset=offset)
        return {"companies": [c.to_dict() for c in companies], "count": len(companies)}


@router.get("/companies/{company_id}")
async def get_company(company_id: str):
    """Get company with all related data."""
    async with get_db_session() as session:
        repo = CompanyRepository(session)
        company = await repo.get_with_full_data(company_id)
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")
        
        return {
            "company": company.to_dict(),
            "leads": [l.to_dict() for l in company.leads],
            "website_intelligence": company.website_intelligence.to_dict() if company.website_intelligence else None,
            "opportunities": [o.to_dict() for o in company.opportunities],
        }


# ============================================================================
# LEADS
# ============================================================================

@router.get("")
async def list_leads(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
):
    """List leads with filtering."""
    async with get_db_session() as session:
        repo = LeadRepository(session)
        leads = await repo.search(status=status, limit=limit, offset=offset)
        return {"leads": [l.to_dict() for l in leads], "count": len(leads)}


@router.get("/{lead_id}")
async def get_lead(lead_id: str):
    """Get lead by ID with company and emails."""
    async with get_db_session() as session:
        repo = LeadRepository(session)
        lead = await repo.get_with_company_and_emails(lead_id)
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        
        return {
            "lead": lead.to_dict(),
            "company": lead.company.to_dict() if lead.company else None,
            "emails": [e.to_dict() for e in lead.emails],
        }


@router.get("/{lead_id}/email-preview")
async def get_email_preview(lead_id: str):
    """Get generated email preview for a lead."""
    async with get_db_session() as session:
        repo = LeadRepository(session)
        lead = await repo.get_with_company_and_emails(lead_id)
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        
        emails = lead.emails
        if not emails:
            return {"message": "No emails generated yet", "lead_id": lead_id}
        
        latest = emails[0]
        return {
            "lead_id": lead_id,
            "email": {
                "id": latest.id,
                "subject": latest.subject,
                "body": latest.body,
                "tone": latest.tone,
                "status": latest.status,
                "compliance_approved": latest.compliance_approved,
            },
        }
