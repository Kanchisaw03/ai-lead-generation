"""
Lead Qualification Pipeline.

Filters and qualifies discovered leads.
"""

from typing import Any

from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.company_repo import CompanyRepository


class LeadQualificationPipeline(BasePipeline[dict, dict]):
    """Pipeline for qualifying leads based on criteria."""
    
    name = "lead_qualification"
    
    async def _execute(
        self,
        input_data: dict[str, Any],
        execution_id: str,
    ) -> dict[str, Any]:
        """Execute lead qualification.
        
        Args:
            input_data: {
                "company_ids": ["list of company IDs to qualify"],
                "min_confidence": 0.5,
                "exclude_industries": ["list to exclude"],
                "require_domain_accessible": true
            }
            
        Returns:
            Qualified leads
        """
        company_ids = input_data.get("company_ids", [])
        min_confidence = input_data.get("min_confidence", 0.5)
        exclude_industries = set(input_data.get("exclude_industries", []))
        
        qualified = []
        disqualified = []
        
        async with get_db_session() as session:
            repo = CompanyRepository(session)
            
            for company_id in company_ids:
                company = await repo.get_by_id(company_id)
                if not company:
                    continue
                
                # Apply qualification criteria
                reasons = []
                is_qualified = True
                
                # Check confidence score
                if company.confidence_score < min_confidence:
                    is_qualified = False
                    reasons.append(f"Low confidence: {company.confidence_score}")
                
                # Check industry exclusions
                if company.industry and company.industry.lower() in {i.lower() for i in exclude_industries}:
                    is_qualified = False
                    reasons.append(f"Excluded industry: {company.industry}")
                
                # Update status
                if is_qualified:
                    await repo.update_status(company_id, "qualified")
                    qualified.append({
                        "id": company_id,
                        "domain": company.domain,
                        "confidence": company.confidence_score,
                    })
                else:
                    await repo.update_status(company_id, "disqualified")
                    disqualified.append({
                        "id": company_id,
                        "domain": company.domain,
                        "reasons": reasons,
                    })
        
        return {
            "qualified_count": len(qualified),
            "disqualified_count": len(disqualified),
            "qualified_ids": [q["id"] for q in qualified],
            "qualified": qualified,
            "disqualified": disqualified,
        }
