"""
Market Discovery Agent.

Discovers companies likely to benefit from automation services
based on industry, region, and search criteria.
"""

from typing import Any

from src.agents.base import BaseAgent
from src.tools.search import SearchTool
from src.tools.validators import ValidatorTool


class MarketDiscoveryAgent(BaseAgent):
    """Agent for discovering potential lead companies.
    
    Uses search APIs to find companies based on:
    - Industry/vertical
    - Region/location
    - Company size preferences
    - Search intent keywords
    """
    
    name = "market_discovery"
    description = "Discover companies likely to benefit from automation services"
    
    OUTPUT_FORMAT = """{
    "companies": [
        {
            "company_name": "string",
            "domain": "string",
            "industry": "string",
            "location": "string",
            "discovery_source": "string",
            "confidence_score": 0.0-1.0
        }
    ],
    "total_found": number,
    "search_queries_used": ["query1", "query2"],
    "reasoning_summary": "string explaining discovery process"
}"""
    
    def __init__(self) -> None:
        """Initialize Market Discovery Agent."""
        super().__init__()
        self.search_tool = SearchTool()
        self.validator_tool = ValidatorTool()
    
    @property
    def role_description(self) -> str:
        return """Market Discovery Agent - Find companies that could benefit from automation.
        
You search for businesses based on:
- Industry/vertical (e.g., "real estate agencies", "dental clinics")
- Region (e.g., "Austin, TX", "California")
- Size preferences (small, medium, large)
- Keywords indicating manual processes

For each company found:
1. Validate the domain is accessible
2. Remove duplicates
3. Assign a discovery confidence score (0.0-1.0)
4. Only include companies with working websites"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute market discovery.
        
        Args:
            input_data: {
                "industry": "Industry to target",
                "region": "Geographic region",
                "company_size": "small|medium|large|any",
                "keywords": ["additional", "search", "terms"],
                "max_results": 50
            }
            
        Returns:
            Discovery results with companies
        """
        industry = input_data.get("industry", "")
        region = input_data.get("region", "")
        company_size = input_data.get("company_size", "any")
        keywords = input_data.get("keywords", [])
        max_results = min(input_data.get("max_results", 50), 100)
        
        # Build search queries
        queries = self._build_search_queries(industry, region, company_size, keywords)
        
        # Execute searches
        all_results = []
        for query in queries[:3]:  # Limit to 3 queries
            result = await self.search_tool.run(query=query, num_results=20)
            if result.success and result.data:
                all_results.extend(result.data)
        
        # Process and deduplicate
        companies = await self._process_results(all_results, industry, region)
        
        # Use LLM to analyze and score
        if companies:
            companies = await self._analyze_with_llm(companies, industry, input_data)
        
        return {
            "companies": companies[:max_results],
            "total_found": len(companies),
            "search_queries_used": queries[:3],
            "reasoning_summary": self._generate_reasoning(
                len(companies), queries, industry, region
            ),
            "confidence": 0.7 if companies else 0.0,
        }
    
    def _build_search_queries(
        self,
        industry: str,
        region: str,
        company_size: str,
        keywords: list[str],
    ) -> list[str]:
        """Build search queries from input parameters."""
        queries = []
        
        # Main industry + region query
        if industry and region:
            queries.append(f"{industry} companies in {region}")
            queries.append(f"{industry} businesses {region}")
        elif industry:
            queries.append(f"{industry} companies")
        
        # Add size modifiers
        size_terms = {
            "small": ["small business", "local"],
            "medium": ["growing", "mid-size"],
            "large": ["enterprise", "leading"],
        }
        if company_size in size_terms:
            for term in size_terms[company_size]:
                if industry:
                    queries.append(f"{term} {industry} {region}".strip())
        
        # Add keyword-based queries
        for keyword in keywords[:3]:
            queries.append(f"{keyword} {industry} {region}".strip())
        
        return list(dict.fromkeys(queries))  # Remove duplicates, preserve order
    
    async def _process_results(
        self,
        results: list[dict],
        industry: str,
        region: str,
    ) -> list[dict[str, Any]]:
        """Process and deduplicate search results."""
        seen_domains = set()
        companies = []
        
        for item in results:
            domain = item.get("domain", "")
            if not domain or domain in seen_domains:
                continue
            
            # Validate domain
            validation = await self.validator_tool.run(
                validation_type="domain",
                value=domain,
            )
            
            if not validation.success or not validation.data.get("valid"):
                continue
            
            seen_domains.add(domain)
            
            companies.append({
                "company_name": item.get("title", "").split(" - ")[0].split(" | ")[0].strip(),
                "domain": domain,
                "industry": industry,
                "location": region,
                "discovery_source": "search",
                "snippet": item.get("snippet", ""),
                "confidence_score": 0.5,  # Base score, will be refined
            })
        
        return companies
    
    async def _analyze_with_llm(
        self,
        companies: list[dict],
        industry: str,
        input_data: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Use LLM to analyze and score companies."""
        # Prepare company summaries for LLM
        company_summaries = [
            f"- {c['company_name']} ({c['domain']}): {c.get('snippet', '')[:100]}"
            for c in companies[:20]  # Limit for token efficiency
        ]
        
        prompt = f"""Analyze these companies found for industry "{industry}":

{chr(10).join(company_summaries)}

For each company, assess:
1. Relevance to {industry} (0.0-1.0)
2. Likelihood they need automation services
3. Any red flags (e.g., already tech-heavy, too small)

Return JSON array with company analysis:
{{
    "analyses": [
        {{
            "domain": "example.com",
            "relevance_score": 0.8,
            "automation_opportunity": "high|medium|low",
            "notes": "brief notes"
        }}
    ]
}}"""
        
        try:
            analysis = await self._call_llm(prompt)
            
            # Merge analysis back into companies
            analysis_map = {
                a["domain"]: a
                for a in analysis.get("analyses", [])
            }
            
            for company in companies:
                if company["domain"] in analysis_map:
                    a = analysis_map[company["domain"]]
                    company["confidence_score"] = a.get("relevance_score", 0.5)
                    company["automation_opportunity"] = a.get("automation_opportunity", "medium")
                    company["analysis_notes"] = a.get("notes", "")
            
        except Exception as e:
            self.logger.error(
                f"LLM analysis failed: {e}",
                error_type="llm_analysis",
            )
        
        # Sort by confidence score
        companies.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
        
        return companies
    
    def _generate_reasoning(
        self,
        count: int,
        queries: list[str],
        industry: str,
        region: str,
    ) -> str:
        """Generate reasoning summary for audit log."""
        return (
            f"Discovered {count} companies in {industry} industry "
            f"in {region or 'all regions'}. "
            f"Used {len(queries)} search queries. "
            f"Results deduplicated and validated for accessible domains."
        )
