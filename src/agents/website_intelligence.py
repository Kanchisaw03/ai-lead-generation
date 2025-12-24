"""
Website Intelligence Agent.

Analyzes public website data to understand business operations.
"""

from typing import Any

from src.agents.base import BaseAgent
from src.tools.web_scraper import WebScraperTool


class WebsiteIntelligenceAgent(BaseAgent):
    """Agent for extracting business intelligence from websites.
    
    Crawls allowed pages to extract:
    - Business summary
    - Services offered
    - Tech stack signals
    - Manual workflow indicators
    - Automation gaps
    """
    
    name = "website_intelligence"
    description = "Extract business intelligence from company websites"
    
    OUTPUT_FORMAT = """{
    "business_summary": "string describing what the business does",
    "tech_stack_signals": {
        "frameworks": ["detected frameworks"],
        "platforms": ["detected platforms"],
        "tools": ["detected tools"]
    },
    "automation_gaps": [
        {
            "area": "string",
            "indicator": "what suggests manual process",
            "confidence": 0.0-1.0
        }
    ],
    "services_offered": ["list of services"],
    "website_maturity_score": 0.0-1.0,
    "reasoning_summary": "string explaining analysis"
}"""
    
    def __init__(self) -> None:
        """Initialize Website Intelligence Agent."""
        super().__init__()
        self.scraper = WebScraperTool()
    
    @property
    def role_description(self) -> str:
        return """Website Intelligence Agent - Analyze public web presence.
        
You analyze websites to understand:
1. What the business does (services, products)
2. Technology signals (CRM, e-commerce, marketing tools)
3. Manual process indicators (contact forms, phone-only booking)
4. Automation opportunities (repetitive tasks, manual workflows)

Rules:
- Only analyze publicly accessible pages
- Respect robots.txt (compliance is automatic)
- Never attempt to access login-protected content
- Summarize findings in business language"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute website analysis.
        
        Args:
            input_data: {
                "domain": "company domain to analyze"
            }
            
        Returns:
            Website intelligence data
        """
        domain = input_data.get("domain", "")
        if not domain:
            return {
                "success": False,
                "error": "Domain is required",
                "reasoning_summary": "No domain provided for analysis",
            }
        
        # Ensure domain has protocol
        url = domain if domain.startswith("http") else f"https://{domain}"
        
        # Scrape the main page
        scrape_result = await self.scraper.run(url=url)
        
        if not scrape_result.success:
            return {
                "business_summary": None,
                "tech_stack_signals": {},
                "automation_gaps": [],
                "services_offered": [],
                "website_maturity_score": 0.0,
                "crawl_error": scrape_result.error,
                "reasoning_summary": f"Failed to access website: {scrape_result.error}",
                "confidence": 0.0,
            }
        
        page_data = scrape_result.data
        
        # Use LLM to analyze the content
        analysis = await self._analyze_with_llm(page_data, domain)
        
        # Merge scraped tech signals
        tech_signals = page_data.get("tech_signals", {})
        analysis_tech = analysis.get("tech_stack_signals", {})
        merged_tech = {
            "frameworks": list(set(tech_signals.get("tools", []) + analysis_tech.get("frameworks", []))),
            "platforms": analysis_tech.get("platforms", []),
            "tools": analysis_tech.get("tools", []),
            "has_forms": tech_signals.get("has_forms", False),
            "has_chat": tech_signals.get("has_chat", False),
        }
        
        return {
            "business_summary": analysis.get("business_summary", ""),
            "tech_stack_signals": merged_tech,
            "automation_gaps": analysis.get("automation_gaps", []),
            "services_offered": analysis.get("services_offered", []),
            "website_maturity_score": analysis.get("website_maturity_score", 0.5),
            "contact_info": page_data.get("contact_info", {}),
            "ctas": page_data.get("ctas", []),
            "pages_analyzed": 1,
            "reasoning_summary": analysis.get("reasoning_summary", ""),
            "confidence": analysis.get("confidence", 0.5),
        }
    
    async def _analyze_with_llm(
        self,
        page_data: dict[str, Any],
        domain: str,
    ) -> dict[str, Any]:
        """Use LLM to analyze website content."""
        title = page_data.get("title", "Unknown")
        description = page_data.get("meta_description", "")
        text_content = page_data.get("text_content", "")[:3000]  # Limit tokens
        ctas = page_data.get("ctas", [])
        tech = page_data.get("tech_signals", {}).get("tools", [])
        
        prompt = f"""Analyze this website for {domain}:

Title: {title}
Description: {description}

Page Content (excerpt):
{text_content}

CTAs Found: {', '.join(ctas[:5])}
Tech Detected: {', '.join(tech[:10])}

Analyze and return JSON:
{{
    "business_summary": "2-3 sentence description of what this business does",
    "services_offered": ["list", "of", "services"],
    "tech_stack_signals": {{
        "frameworks": [],
        "platforms": [],
        "tools": []
    }},
    "automation_gaps": [
        {{
            "area": "customer intake",
            "indicator": "contact form requires manual follow-up",
            "confidence": 0.7
        }}
    ],
    "website_maturity_score": 0.0-1.0,
    "reasoning_summary": "Brief explanation of analysis"
}}

Focus on:
1. What services/products they offer
2. Signs of manual processes (phone-only booking, contact forms, etc.)
3. Technology sophistication level
4. Automation opportunities"""

        try:
            return await self._call_llm(prompt)
        except Exception as e:
            self.logger.error(
                f"LLM analysis failed: {e}",
                error_type="llm_analysis",
            )
            return {
                "business_summary": f"Website for {domain}",
                "services_offered": [],
                "automation_gaps": [],
                "website_maturity_score": 0.5,
                "reasoning_summary": f"LLM analysis failed: {e}",
            }
