"""
Website Intelligence Pipeline.

Analyzes company websites using the Website Intelligence Agent.
"""

from typing import Any

from src.agents.website_intelligence import WebsiteIntelligenceAgent
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.company_repo import CompanyRepository
from src.models.website_intel import WebsiteIntelligence


class WebsiteIntelPipeline(BasePipeline[dict, dict]):
    """Pipeline for website analysis."""
    
    name = "website_intelligence"
    
    def __init__(self) -> None:
        """Initialize pipeline with agent."""
        super().__init__()
        self.agent = WebsiteIntelligenceAgent()
    
    async def _execute(
        self,
        input_data: dict[str, Any],
        execution_id: str,
    ) -> dict[str, Any]:
        """Execute website intelligence gathering.
        
        Args:
            input_data: {
                "company_ids": ["list of company IDs"]
            } OR {
                "domain": "single domain"
            }
        """
        results = []
        errors = []
        
        # Handle single domain or batch
        if "domain" in input_data:
            domains = [{"domain": input_data["domain"], "company_id": None}]
        else:
            company_ids = input_data.get("company_ids", [])
            async with get_db_session() as session:
                repo = CompanyRepository(session)
                domains = []
                for cid in company_ids:
                    company = await repo.get_by_id(cid)
                    if company:
                        domains.append({"domain": company.domain, "company_id": cid})
        
        # Process each domain
        for item in domains:
            domain = item["domain"]
            company_id = item["company_id"]
            
            try:
                agent_result = await self.agent.run({"domain": domain})
                
                if agent_result.success:
                    # Save to database if we have company_id
                    if company_id:
                        await self._save_intel(company_id, agent_result.data)
                    
                    results.append({
                        "domain": domain,
                        "company_id": company_id,
                        **agent_result.data,
                    })
                else:
                    errors.append({
                        "domain": domain,
                        "error": agent_result.error,
                    })
                    
            except Exception as e:
                errors.append({
                    "domain": domain,
                    "error": str(e),
                })
        
        return {
            "analyzed_count": len(results),
            "error_count": len(errors),
            "results": results,
            "errors": errors,
        }
    
    async def _save_intel(self, company_id: str, data: dict) -> None:
        """Save website intelligence to database."""
        async with get_db_session() as session:
            # Create or update website intelligence
            intel = WebsiteIntelligence(
                company_id=company_id,
                business_summary=data.get("business_summary"),
                tech_stack_signals=data.get("tech_stack_signals", {}),
                automation_gaps=data.get("automation_gaps", []),
                services_offered=data.get("services_offered", []),
                ctas_found=data.get("ctas", []),
                website_maturity_score=data.get("website_maturity_score"),
                pages_crawled=data.get("pages_analyzed", 1),
                crawl_status="completed",
            )
            session.add(intel)
