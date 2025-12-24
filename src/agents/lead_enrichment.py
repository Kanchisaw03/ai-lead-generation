"""
Lead Enrichment Agent.

Adds contact and firmographic data to leads.
"""

from typing import Any

from src.agents.base import BaseAgent
from src.tools.enrichment import EnrichmentTool


class LeadEnrichmentAgent(BaseAgent):
    """Agent for enriching lead data with contact information.
    
    Uses enrichment APIs to find:
    - Role-based emails (info@, contact@, sales@)
    - Phone numbers
    - Company metadata
    - LinkedIn URLs
    """
    
    name = "lead_enrichment"
    description = "Enrich leads with contact and company data"
    
    OUTPUT_FORMAT = """{
    "company_size": "string (e.g., '10-50 employees')",
    "public_emails": [
        {
            "email": "info@example.com",
            "type": "generic",
            "confidence": 0.9
        }
    ],
    "phone_numbers": ["phone1", "phone2"],
    "linkedin_company_url": "string or null",
    "industry": "string",
    "enrichment_confidence": 0.0-1.0,
    "reasoning_summary": "string explaining enrichment process"
}"""
    
    def __init__(self) -> None:
        """Initialize Lead Enrichment Agent."""
        super().__init__()
        self.enrichment_tool = EnrichmentTool()
    
    @property
    def role_description(self) -> str:
        return """Lead Enrichment Agent - Add verified contact data to leads.
        
You enrich leads with:
1. Role-based email addresses (NEVER personal emails)
2. Company phone numbers
3. Employee count / company size
4. LinkedIn company URL
5. Industry classification

Rules:
- Only use role-based emails (info@, contact@, sales@, support@)
- Never include personal email addresses (firstname.lastname@)
- Verify email deliverability when possible
- Be conservative with confidence scores"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute lead enrichment.
        
        Args:
            input_data: {
                "domain": "company domain",
                "company_name": "optional company name"
            }
            
        Returns:
            Enriched lead data
        """
        domain = input_data.get("domain", "")
        if not domain:
            return {
                "enrichment_confidence": 0.0,
                "error": "Domain is required",
                "reasoning_summary": "No domain provided for enrichment",
            }
        
        # Run enrichment
        enrich_result = await self.enrichment_tool.run(
            domain=domain,
            find_emails=True,
            company_data=True,
        )
        
        if not enrich_result.success:
            return {
                "enrichment_confidence": 0.0,
                "error": enrich_result.error,
                "reasoning_summary": f"Enrichment failed: {enrich_result.error}",
                "confidence": 0.0,
            }
        
        data = enrich_result.data
        
        # Filter to role-based emails only and format
        public_emails = []
        for email_data in data.get("emails", []):
            if isinstance(email_data, dict):
                email = email_data.get("email", "")
                if self._is_role_based(email):
                    public_emails.append({
                        "email": email,
                        "type": email_data.get("type", "generic"),
                        "confidence": email_data.get("confidence", 50) / 100,
                    })
            elif isinstance(email_data, str):
                if self._is_role_based(email_data):
                    public_emails.append({
                        "email": email_data,
                        "type": "generic",
                        "confidence": 0.5,
                    })
        
        # Format employee count
        emp_count = data.get("employee_count")
        if emp_count:
            company_size = self._format_company_size(emp_count)
        else:
            company_size = "Unknown"
        
        # Calculate overall confidence
        enrichment_confidence = self._calculate_confidence(
            has_emails=len(public_emails) > 0,
            has_phone=bool(data.get("phone_numbers")),
            has_linkedin=bool(data.get("linkedin_url")),
            source_confidence=enrich_result.confidence,
        )
        
        return {
            "company_size": company_size,
            "public_emails": public_emails,
            "phone_numbers": data.get("phone_numbers", []),
            "linkedin_company_url": data.get("linkedin_url"),
            "industry": data.get("industry"),
            "company_name": data.get("company_name"),
            "enrichment_source": enrich_result.source,
            "enrichment_confidence": enrichment_confidence,
            "reasoning_summary": self._generate_reasoning(
                domain, public_emails, company_size, enrich_result.source
            ),
            "confidence": enrichment_confidence,
        }
    
    def _is_role_based(self, email: str) -> bool:
        """Check if email is role-based (not personal)."""
        role_prefixes = {
            "info", "contact", "hello", "support", "sales", "admin",
            "office", "team", "help", "inquiries", "business", "press",
            "media", "partnerships", "careers", "jobs", "hr", "marketing",
        }
        if not email or "@" not in email:
            return False
        prefix = email.split("@")[0].lower()
        return prefix in role_prefixes
    
    def _format_company_size(self, count: int | str) -> str:
        """Format employee count to size category."""
        try:
            count = int(count)
        except (ValueError, TypeError):
            return "Unknown"
        
        if count < 10:
            return "1-10 employees"
        elif count < 50:
            return "10-50 employees"
        elif count < 200:
            return "50-200 employees"
        elif count < 500:
            return "200-500 employees"
        elif count < 1000:
            return "500-1000 employees"
        else:
            return "1000+ employees"
    
    def _calculate_confidence(
        self,
        has_emails: bool,
        has_phone: bool,
        has_linkedin: bool,
        source_confidence: float,
    ) -> float:
        """Calculate overall enrichment confidence."""
        score = source_confidence * 0.4
        
        if has_emails:
            score += 0.3
        if has_phone:
            score += 0.15
        if has_linkedin:
            score += 0.15
        
        return min(score, 1.0)
    
    def _generate_reasoning(
        self,
        domain: str,
        emails: list,
        size: str,
        source: str,
    ) -> str:
        """Generate reasoning summary."""
        return (
            f"Enriched {domain} via {source}. "
            f"Found {len(emails)} role-based email(s). "
            f"Company size: {size}. "
            f"Only public/role-based contact data included."
        )
