"""
Market Discovery Pipeline.

Orchestrates company discovery using the Market Discovery Agent.
"""

from typing import Any

from src.agents.market_discovery import MarketDiscoveryAgent
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.company_repo import CompanyRepository


class MarketDiscoveryPipeline(BasePipeline[dict, dict]):
    """Pipeline for discovering potential lead companies."""
    
    name = "market_discovery"
    
    def __init__(self) -> None:
        """Initialize pipeline with agent."""
        super().__init__()
        self.agent = MarketDiscoveryAgent()
    
    async def _execute(
        self,
        input_data: dict[str, Any],
        execution_id: str,
    ) -> dict[str, Any]:
        """Execute market discovery.
        
        Args:
            input_data: {
                "industry": "Target industry",
                "region": "Geographic region",
                "company_size": "small|medium|large|any",
                "keywords": ["search", "keywords"],
                "max_results": 50
            }
            
        Returns:
            Discovery results with saved company IDs
        """
        # Run the discovery agent
        agent_result = await self.agent.run(input_data)
        
        if not agent_result.success:
            raise Exception(f"Agent failed: {agent_result.error}")
        
        companies = agent_result.data.get("companies", [])
        
        # Save to database
        saved_ids = []
        async with get_db_session() as session:
            repo = CompanyRepository(session)
            
            for company in companies:
                # Check if domain already exists
                existing = await repo.get_by_domain(company["domain"])
                if existing:
                    saved_ids.append(existing.id)
                    continue
                
                # Create new company
                new_company = await repo.create(
                    company_name=company["company_name"],
                    domain=company["domain"],
                    industry=company.get("industry"),
                    location=company.get("location"),
                    discovery_source=company.get("discovery_source", "search"),
                    confidence_score=company.get("confidence_score", 0.5),
                    status="discovered",
                )
                saved_ids.append(new_company.id)
        
        return {
            "companies_discovered": len(companies),
            "companies_saved": len(saved_ids),
            "company_ids": saved_ids,
            "search_queries_used": agent_result.data.get("search_queries_used", []),
            "reasoning_summary": agent_result.reasoning_summary,
        }
