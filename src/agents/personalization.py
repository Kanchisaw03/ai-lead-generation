"""
Personalization Agent.

Crafts personalized offers based on opportunities and lead data.
"""

from typing import Any

from src.agents.base import BaseAgent


class PersonalizationAgent(BaseAgent):
    """Agent for creating personalized outreach content.
    
    Creates:
    - Personalized hooks referencing real observations
    - Specific service proposals
    - Compelling value propositions
    """
    
    name = "personalization"
    description = "Craft personalized, specific offers for leads"
    
    OUTPUT_FORMAT = """{
    "personalized_hook": "string - opening that references specific observations",
    "proposed_service": "string - specific service offering",
    "value_proposition": "string - measurable outcome promise",
    "tone": "professional|friendly|consultative",
    "personalization_elements": {
        "company_specific": ["list of company-specific references"],
        "industry_specific": ["list of industry references"],
        "pain_points_addressed": ["specific pain points"]
    },
    "reasoning_summary": "string explaining personalization choices"
}"""
    
    @property
    def role_description(self) -> str:
        return """Personalization Agent - Create compelling, specific offers.
        
You craft personalized outreach based on:
1. Specific observations from the company's website
2. Identified automation opportunities
3. Industry context

Rules:
- NO generic sales language
- Reference REAL website observations
- Focus on MEASURABLE outcomes
- Match tone to company culture
- Keep it concise but specific"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute personalization.
        
        Args:
            input_data: {
                "company_name": "Company Name",
                "domain": "example.com",
                "industry": "Industry",
                "website_intelligence": {...},
                "opportunities": [...],
                "contact_role": "optional role/title"
            }
            
        Returns:
            Personalized content
        """
        company_name = input_data.get("company_name", "your company")
        domain = input_data.get("domain", "")
        industry = input_data.get("industry", "")
        website_intel = input_data.get("website_intelligence", {})
        opportunities = input_data.get("opportunities", [])
        contact_role = input_data.get("contact_role", "")
        
        # Build personalization prompt
        prompt = self._build_prompt(
            company_name,
            domain,
            industry,
            website_intel,
            opportunities,
            contact_role,
        )
        
        try:
            result = await self._call_llm(prompt)
            
            # Validate output
            self._validate_output(result, ["personalized_hook", "proposed_service", "value_proposition"])
            
            return {
                **result,
                "confidence": 0.8 if opportunities else 0.5,
            }
            
        except Exception as e:
            self.logger.error(
                f"Personalization failed: {e}",
                error_type="llm_generation",
            )
            return {
                "personalized_hook": "",
                "proposed_service": "",
                "value_proposition": "",
                "reasoning_summary": f"Personalization failed: {e}",
                "confidence": 0.0,
            }
    
    def _build_prompt(
        self,
        company_name: str,
        domain: str,
        industry: str,
        website_intel: dict,
        opportunities: list,
        contact_role: str,
    ) -> str:
        """Build the personalization prompt."""
        business_summary = website_intel.get("business_summary", "Unknown")
        services = website_intel.get("services_offered", [])
        ctas = website_intel.get("ctas", [])
        
        # Format top opportunities
        top_opps = opportunities[:3] if opportunities else []
        opps_text = "\n".join(
            f"- Problem: {o.get('problem', '')}\n  Solution: {o.get('proposed_automation', '')}\n  Impact: {o.get('estimated_impact', '')}"
            for o in top_opps
        ) or "None identified"
        
        return f"""Create personalized outreach content for {company_name} ({domain}).

COMPANY INFO:
Industry: {industry}
What they do: {business_summary}
Services: {', '.join(services[:5]) or 'Unknown'}
Contact Role: {contact_role or 'Unknown'}

WEBSITE OBSERVATIONS:
- CTAs found: {', '.join(ctas[:3]) or 'None'}

TOP AUTOMATION OPPORTUNITIES:
{opps_text}

Create personalized content:

1. PERSONALIZED HOOK (1-2 sentences)
   - Reference something SPECIFIC from their website
   - Show you understand their business
   - Make them curious, not defensive
   - NO generic openers like "I noticed your company..."

2. PROPOSED SERVICE (2-3 sentences)
   - Be specific about what you'd help with
   - Reference their actual pain points
   - Position as partnership, not sales pitch

3. VALUE PROPOSITION (1-2 sentences)
   - Include a MEASURABLE outcome
   - Be realistic, not hyperbolic
   - Focus on their priorities

Choose tone: professional, friendly, or consultative (based on company culture signals)

Return JSON matching the specified format. Be creative but authentic."""
    
    def _validate_output(self, output: dict, required: list) -> None:
        """Validate output has required fields with content."""
        for field in required:
            value = output.get(field, "")
            if not value or len(str(value).strip()) < 10:
                raise ValueError(f"Field '{field}' is missing or too short")
