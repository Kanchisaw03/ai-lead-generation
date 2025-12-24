"""
Opportunity Intelligence Agent.

Identifies automation opportunities from website and lead data.
"""

from typing import Any

from src.agents.base import BaseAgent


class OpportunityIntelligenceAgent(BaseAgent):
    """Agent for identifying automation opportunities.
    
    Analyzes website intelligence and lead profiles to:
    - Detect workflow inefficiencies
    - Estimate business impact
    - Rank opportunities by ROI potential
    """
    
    name = "opportunity_intelligence"
    description = "Identify monetizable automation opportunities"
    
    OUTPUT_FORMAT = """{
    "opportunities": [
        {
            "problem": "string describing the inefficiency",
            "proposed_automation": "string describing solution",
            "estimated_impact": "string (e.g., 'Save 10 hours/week')",
            "confidence": 0.0-1.0,
            "category": "string (e.g., 'customer_intake', 'scheduling')",
            "priority": 1-5
        }
    ],
    "overall_opportunity_score": 0.0-1.0,
    "reasoning_summary": "string explaining analysis"
}"""
    
    @property
    def role_description(self) -> str:
        return """Opportunity Intelligence Agent - Find automation opportunities.
        
You analyze website intelligence and lead data to identify:
1. Manual processes that could be automated
2. Time-wasting workflows
3. Customer friction points
4. Integration opportunities

For each opportunity:
- Describe the problem clearly
- Propose a specific automation solution
- Estimate the business impact
- Rate confidence (be conservative)

Categories: customer_intake, scheduling, invoicing, reporting, 
communication, data_entry, inventory, marketing, sales, support"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute opportunity analysis.
        
        Args:
            input_data: {
                "website_intelligence": {...website analysis...},
                "lead_profile": {...enriched lead data...},
                "company_name": "Company Name",
                "industry": "Industry"
            }
            
        Returns:
            Identified opportunities
        """
        website_intel = input_data.get("website_intelligence", {})
        lead_profile = input_data.get("lead_profile", {})
        company_name = input_data.get("company_name", "the company")
        industry = input_data.get("industry", "unknown")
        
        # Build context for LLM
        prompt = self._build_analysis_prompt(
            website_intel,
            lead_profile,
            company_name,
            industry,
        )
        
        try:
            analysis = await self._call_llm(prompt)
            
            # Validate and clean opportunities
            opportunities = self._validate_opportunities(
                analysis.get("opportunities", [])
            )
            
            # Calculate overall score
            if opportunities:
                avg_confidence = sum(o["confidence"] for o in opportunities) / len(opportunities)
                overall_score = min(avg_confidence * (len(opportunities) / 5), 1.0)
            else:
                overall_score = 0.0
            
            return {
                "opportunities": opportunities,
                "overall_opportunity_score": overall_score,
                "reasoning_summary": analysis.get("reasoning_summary", ""),
                "confidence": overall_score,
            }
            
        except Exception as e:
            self.logger.error(
                f"Opportunity analysis failed: {e}",
                error_type="llm_analysis",
            )
            return {
                "opportunities": [],
                "overall_opportunity_score": 0.0,
                "reasoning_summary": f"Analysis failed: {e}",
                "confidence": 0.0,
            }
    
    def _build_analysis_prompt(
        self,
        website_intel: dict,
        lead_profile: dict,
        company_name: str,
        industry: str,
    ) -> str:
        """Build the analysis prompt."""
        # Extract key signals
        business_summary = website_intel.get("business_summary", "Unknown")
        automation_gaps = website_intel.get("automation_gaps", [])
        tech_signals = website_intel.get("tech_stack_signals", {})
        services = website_intel.get("services_offered", [])
        ctas = website_intel.get("ctas", [])
        maturity = website_intel.get("website_maturity_score", 0.5)
        
        company_size = lead_profile.get("company_size", "unknown")
        
        gaps_text = "\n".join(
            f"- {g.get('area', 'Unknown')}: {g.get('indicator', '')}"
            for g in automation_gaps[:5]
        ) or "None detected"
        
        return f"""Analyze automation opportunities for {company_name} ({industry}).

BUSINESS OVERVIEW:
{business_summary}

SERVICES OFFERED:
{', '.join(services[:10]) or 'Unknown'}

COMPANY SIZE: {company_size}
WEBSITE MATURITY: {maturity:.1f}/1.0

TECHNOLOGY SIGNALS:
- Tools: {', '.join(tech_signals.get('tools', [])[:10]) or 'None detected'}
- Has Forms: {tech_signals.get('has_forms', 'Unknown')}
- Has Chat: {tech_signals.get('has_chat', 'Unknown')}

IDENTIFIED GAPS:
{gaps_text}

CALLS-TO-ACTION FOUND:
{', '.join(ctas[:5]) or 'None'}

Based on this analysis, identify 2-5 specific automation opportunities.

For each opportunity:
1. Describe the specific problem (not generic)
2. Propose a concrete automation solution
3. Estimate realistic impact (time saved, cost reduced, revenue increased)
4. Assign confidence (0.0-1.0) - be conservative
5. Categorize (customer_intake, scheduling, invoicing, reporting, communication, data_entry, marketing, sales, support)
6. Priority (1=highest to 5=lowest)

Return JSON matching the specified format. Focus on opportunities relevant to {industry} businesses."""
    
    def _validate_opportunities(self, opportunities: list) -> list[dict]:
        """Validate and clean opportunity data."""
        valid_categories = {
            "customer_intake", "scheduling", "invoicing", "reporting",
            "communication", "data_entry", "inventory", "marketing",
            "sales", "support", "other",
        }
        
        validated = []
        for opp in opportunities[:5]:  # Max 5 opportunities
            if not isinstance(opp, dict):
                continue
            
            validated.append({
                "problem": str(opp.get("problem", ""))[:500],
                "proposed_automation": str(opp.get("proposed_automation", ""))[:500],
                "estimated_impact": str(opp.get("estimated_impact", ""))[:200],
                "confidence": max(0.0, min(1.0, float(opp.get("confidence", 0.5)))),
                "category": opp.get("category", "other") if opp.get("category") in valid_categories else "other",
                "priority": max(1, min(5, int(opp.get("priority", 3)))),
            })
        
        # Sort by priority
        validated.sort(key=lambda x: (x["priority"], -x["confidence"]))
        
        return validated
