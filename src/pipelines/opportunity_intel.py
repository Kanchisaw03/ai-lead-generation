"""Opportunity Intelligence Pipeline."""
from typing import Any
from src.agents.opportunity_intel import OpportunityIntelligenceAgent
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.company_repo import CompanyRepository
from src.models.opportunity import Opportunity


class OpportunityIntelPipeline(BasePipeline[dict, dict]):
    """Pipeline for identifying automation opportunities."""
    
    name = "opportunity_intelligence"
    
    def __init__(self) -> None:
        super().__init__()
        self.agent = OpportunityIntelligenceAgent()
    
    async def _execute(self, input_data: dict[str, Any], execution_id: str) -> dict[str, Any]:
        company_ids = input_data.get("company_ids", [])
        results = []
        
        async with get_db_session() as session:
            repo = CompanyRepository(session)
            
            for company_id in company_ids:
                company = await repo.get_with_full_data(company_id)
                if not company or not company.website_intelligence:
                    continue
                
                agent_result = await self.agent.run({
                    "company_name": company.company_name,
                    "industry": company.industry,
                    "website_intelligence": company.website_intelligence.to_dict() if company.website_intelligence else {},
                })
                
                if agent_result.success:
                    for opp in agent_result.data.get("opportunities", []):
                        new_opp = Opportunity(
                            company_id=company_id,
                            problem=opp["problem"],
                            proposed_automation=opp["proposed_automation"],
                            estimated_impact=opp.get("estimated_impact"),
                            confidence=opp.get("confidence", 0.5),
                            category=opp.get("category"),
                            priority_rank=opp.get("priority"),
                        )
                        session.add(new_opp)
                    
                    results.append({"company_id": company_id, "opportunities_found": len(agent_result.data.get("opportunities", []))})
        
        return {"processed_count": len(results), "results": results}
