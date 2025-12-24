"""Personalization Pipeline."""
from typing import Any
from src.agents.personalization import PersonalizationAgent
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.lead_repo import LeadRepository
from src.repositories.company_repo import CompanyRepository


class PersonalizationPipeline(BasePipeline[dict, dict]):
    """Pipeline for creating personalized content for leads."""
    
    name = "personalization"
    
    def __init__(self) -> None:
        super().__init__()
        self.agent = PersonalizationAgent()
    
    async def _execute(self, input_data: dict[str, Any], execution_id: str) -> dict[str, Any]:
        lead_ids = input_data.get("lead_ids", [])
        results = []
        
        async with get_db_session() as session:
            lead_repo = LeadRepository(session)
            company_repo = CompanyRepository(session)
            
            for lead_id in lead_ids:
                lead = await lead_repo.get_with_company_and_emails(lead_id)
                if not lead:
                    continue
                
                company = await company_repo.get_with_full_data(lead.company_id)
                opportunities = [o.to_dict() for o in company.opportunities] if company else []
                
                agent_result = await self.agent.run({
                    "company_name": company.company_name if company else "",
                    "domain": company.domain if company else "",
                    "industry": company.industry if company else "",
                    "website_intelligence": company.website_intelligence.to_dict() if company and company.website_intelligence else {},
                    "opportunities": opportunities,
                    "contact_role": lead.contact_role,
                })
                
                if agent_result.success:
                    data = agent_result.data
                    await lead_repo.set_personalization(
                        lead_id,
                        personalized_hook=data.get("personalized_hook", ""),
                        proposed_service=data.get("proposed_service", ""),
                        value_proposition=data.get("value_proposition", ""),
                    )
                    results.append({"lead_id": lead_id, "success": True})
        
        return {"personalized_count": len(results), "results": results}
