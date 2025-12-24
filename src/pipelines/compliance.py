"""Compliance Pipeline."""
from typing import Any
from src.agents.compliance_risk import ComplianceRiskAgent
from src.agents.email_generation import EmailGenerationAgent
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.lead_repo import LeadRepository
from src.repositories.campaign_repo import CampaignRepository
from src.models.email import EmailStatus


class CompliancePipeline(BasePipeline[dict, dict]):
    """Pipeline for email generation and compliance checking."""
    
    name = "compliance"
    
    def __init__(self) -> None:
        super().__init__()
        self.email_agent = EmailGenerationAgent()
        self.compliance_agent = ComplianceRiskAgent()
    
    async def _execute(self, input_data: dict[str, Any], execution_id: str) -> dict[str, Any]:
        lead_ids = input_data.get("lead_ids", [])
        sender_name = input_data.get("sender_name", "[Your Name]")
        sender_company = input_data.get("sender_company", "[Your Company]")
        results = []
        
        async with get_db_session() as session:
            lead_repo = LeadRepository(session)
            campaign_repo = CampaignRepository(session)
            
            for lead_id in lead_ids:
                lead = await lead_repo.get_with_company_and_emails(lead_id)
                if not lead or not lead.personalized_hook:
                    continue
                
                # Generate email
                email_result = await self.email_agent.run({
                    "company_name": lead.company.company_name if lead.company else "",
                    "contact_email": lead.contact_email,
                    "personalized_hook": lead.personalized_hook,
                    "proposed_service": lead.proposed_service,
                    "value_proposition": lead.value_proposition,
                    "sender_name": sender_name,
                    "sender_company": sender_company,
                })
                
                if not email_result.success:
                    continue
                
                email_data = email_result.data
                
                # Run compliance check
                compliance_result = await self.compliance_agent.run({
                    "email": email_data,
                    "lead": {"contact_email": lead.contact_email},
                    "data_sources": ["api_enrichment"],
                })
                
                # Save email with compliance status
                new_email = await campaign_repo.create(
                    lead_id=lead_id,
                    subject=email_data.get("subject", ""),
                    body=email_data.get("email_body", ""),
                    tone=email_data.get("tone"),
                    personalization_elements=email_data.get("personalization_elements"),
                    compliance_approved=compliance_result.data.get("approved", False),
                    compliance_notes=compliance_result.data.get("rejection_reason"),
                    status=EmailStatus.PENDING_REVIEW.value if compliance_result.data.get("approved") else EmailStatus.REJECTED.value,
                )
                
                results.append({
                    "lead_id": lead_id,
                    "email_id": new_email.id,
                    "compliance_approved": compliance_result.data.get("approved", False),
                    "risk_level": compliance_result.data.get("risk_level"),
                })
        
        return {"processed_count": len(results), "results": results}
