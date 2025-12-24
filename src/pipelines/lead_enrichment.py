"""Lead Enrichment Pipeline."""
from typing import Any
from src.agents.lead_enrichment import LeadEnrichmentAgent
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.company_repo import CompanyRepository
from src.repositories.lead_repo import LeadRepository


class LeadEnrichmentPipeline(BasePipeline[dict, dict]):
    """Pipeline for enriching leads with contact data."""
    
    name = "lead_enrichment"
    
    def __init__(self) -> None:
        super().__init__()
        self.agent = LeadEnrichmentAgent()
    
    async def _execute(self, input_data: dict[str, Any], execution_id: str) -> dict[str, Any]:
        company_ids = input_data.get("company_ids", [])
        results = []
        
        async with get_db_session() as session:
            company_repo = CompanyRepository(session)
            lead_repo = LeadRepository(session)
            
            for company_id in company_ids:
                company = await company_repo.get_by_id(company_id)
                if not company:
                    continue
                
                agent_result = await self.agent.run({"domain": company.domain})
                
                if agent_result.success:
                    data = agent_result.data
                    # Create leads from enriched data
                    for email_data in data.get("public_emails", []):
                        await lead_repo.create(
                            company_id=company_id,
                            contact_email=email_data["email"],
                            contact_role=email_data.get("type", "general"),
                            enrichment_source=data.get("enrichment_source", "api"),
                            enrichment_confidence=email_data.get("confidence", 0.5),
                            status="enriched",
                        )
                    
                    results.append({"company_id": company_id, "emails_found": len(data.get("public_emails", []))})
        
        return {"enriched_count": len(results), "results": results}
