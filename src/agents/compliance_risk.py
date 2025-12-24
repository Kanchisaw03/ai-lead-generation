"""
Compliance & Risk Agent.

The internal lawyer - validates all compliance requirements.
"""

from typing import Any

from src.agents.base import BaseAgent
from src.services.compliance_engine import get_compliance_engine


class ComplianceRiskAgent(BaseAgent):
    """Agent for compliance and risk assessment.
    
    Checks:
    - Email legality (CAN-SPAM, GDPR indicators)
    - Data source legitimacy
    - Spam risk indicators
    - Overall risk level
    """
    
    name = "compliance_risk"
    description = "Validate compliance and assess risk"
    
    OUTPUT_FORMAT = """{
    "approved": true|false,
    "risk_level": "low|medium|high|critical",
    "checks_performed": [
        {
            "check": "string",
            "passed": true|false,
            "notes": "string"
        }
    ],
    "rejection_reason": "string or null",
    "recommendations": ["list of recommendations"],
    "reasoning_summary": "string explaining decision"
}"""
    
    def __init__(self) -> None:
        """Initialize Compliance Risk Agent."""
        super().__init__()
        self.compliance_engine = get_compliance_engine()
    
    @property
    def role_description(self) -> str:
        return """Compliance & Risk Agent - The internal lawyer you need.

You validate:
1. Email content compliance (CAN-SPAM, GDPR)
2. Data source legitimacy
3. Spam risk indicators
4. Contact appropriateness

You MUST reject if:
- Email lacks opt-out mechanism
- Uses deceptive practices
- Targets personal emails
- Data sourced unethically
- High spam risk detected

Be conservative - when in doubt, reject."""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute compliance check.
        
        Args:
            input_data: {
                "email": {...email content...},
                "lead": {...lead data...},
                "data_sources": ["list of data sources used"]
            }
            
        Returns:
            Compliance assessment
        """
        email_data = input_data.get("email", {})
        lead_data = input_data.get("lead", {})
        data_sources = input_data.get("data_sources", [])
        
        checks = []
        all_passed = True
        risk_factors = []
        
        # Check 1: Email content compliance
        if email_data:
            email_check = self._check_email_compliance(email_data)
            checks.append(email_check)
            if not email_check["passed"]:
                all_passed = False
                risk_factors.append("email_compliance")
        
        # Check 2: Contact type (role-based only)
        if lead_data:
            contact_check = self._check_contact_type(lead_data)
            checks.append(contact_check)
            if not contact_check["passed"]:
                all_passed = False
                risk_factors.append("personal_email")
        
        # Check 3: Data sources
        for source in data_sources:
            source_check = self._check_data_source(source)
            checks.append(source_check)
            if not source_check["passed"]:
                all_passed = False
                risk_factors.append(f"data_source_{source}")
        
        # Check 4: Spam indicators
        if email_data:
            spam_check = self._check_spam_indicators(email_data)
            checks.append(spam_check)
            if not spam_check["passed"]:
                all_passed = False
                risk_factors.append("spam_risk")
        
        # Determine risk level
        if not all_passed:
            if "personal_email" in risk_factors or "email_compliance" in risk_factors:
                risk_level = "critical"
            elif len(risk_factors) > 2:
                risk_level = "high"
            else:
                risk_level = "medium"
        else:
            risk_level = "low"
        
        # Generate rejection reason if applicable
        rejection_reason = None
        if not all_passed:
            failed_checks = [c for c in checks if not c["passed"]]
            rejection_reason = "; ".join(c["notes"] for c in failed_checks)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(checks, risk_factors)
        
        return {
            "approved": all_passed and risk_level in ["low", "medium"],
            "risk_level": risk_level,
            "checks_performed": checks,
            "rejection_reason": rejection_reason,
            "recommendations": recommendations,
            "reasoning_summary": self._generate_reasoning(checks, risk_level, all_passed),
            "confidence": 0.95,  # High confidence in compliance checks
        }
    
    def _check_email_compliance(self, email_data: dict) -> dict:
        """Check email content compliance."""
        body = email_data.get("email_body", "").lower()
        
        # Use compliance engine
        result = self.compliance_engine.check_email_compliance(
            body,
            has_opt_out=email_data.get("compliance_checklist", {}).get("has_opt_out", False),
            sender_identified=bool(email_data.get("sender_name")),
        )
        
        return {
            "check": "email_content_compliance",
            "passed": result["approved"],
            "notes": result.get("rejection_reason") or "Email content is compliant",
        }
    
    def _check_contact_type(self, lead_data: dict) -> dict:
        """Check that contact is role-based, not personal."""
        email = lead_data.get("contact_email", "")
        
        if not email:
            return {
                "check": "contact_type",
                "passed": False,
                "notes": "No contact email provided",
            }
        
        # Check for personal email patterns
        role_prefixes = {
            "info", "contact", "hello", "support", "sales", "admin",
            "office", "team", "help", "inquiries", "business", "press",
            "media", "partnerships", "careers", "jobs", "hr", "marketing",
        }
        
        prefix = email.split("@")[0].lower()
        is_role_based = prefix in role_prefixes or any(
            prefix.startswith(r) for r in role_prefixes
        )
        
        return {
            "check": "contact_type",
            "passed": is_role_based,
            "notes": "Role-based email (allowed)" if is_role_based else "Personal email detected (not allowed)",
        }
    
    def _check_data_source(self, source: str) -> dict:
        """Check data source legitimacy."""
        blocked_sources = {
            "scraping_login_required",
            "captcha_bypass",
            "purchased_list",
            "data_broker",
        }
        
        if source.lower() in blocked_sources:
            return {
                "check": f"data_source_{source}",
                "passed": False,
                "notes": f"Data source '{source}' is not allowed",
            }
        
        return {
            "check": f"data_source_{source}",
            "passed": True,
            "notes": f"Data source '{source}' is acceptable",
        }
    
    def _check_spam_indicators(self, email_data: dict) -> dict:
        """Check for spam indicators."""
        body = email_data.get("email_body", "").lower()
        subject = email_data.get("subject", "").lower()
        
        spam_indicators = []
        
        # Check subject line
        subject_spam = ["free", "winner", "congratulations", "urgent", "act now"]
        for word in subject_spam:
            if word in subject:
                spam_indicators.append(f"Subject contains '{word}'")
        
        # Check body
        body_spam = ["click here", "limited time offer", "100% free", "no strings attached"]
        for phrase in body_spam:
            if phrase in body:
                spam_indicators.append(f"Body contains '{phrase}'")
        
        passed = len(spam_indicators) == 0
        
        return {
            "check": "spam_indicators",
            "passed": passed,
            "notes": "No spam indicators" if passed else f"Spam indicators: {', '.join(spam_indicators)}",
        }
    
    def _generate_recommendations(
        self,
        checks: list,
        risk_factors: list,
    ) -> list[str]:
        """Generate recommendations based on checks."""
        recommendations = []
        
        if "email_compliance" in risk_factors:
            recommendations.append("Revise email to include opt-out mechanism")
        
        if "personal_email" in risk_factors:
            recommendations.append("Use role-based email addresses only")
        
        if "spam_risk" in risk_factors:
            recommendations.append("Remove spam-like language from email")
        
        if not recommendations:
            recommendations.append("Proceed with outreach - all checks passed")
        
        return recommendations
    
    def _generate_reasoning(
        self,
        checks: list,
        risk_level: str,
        all_passed: bool,
    ) -> str:
        """Generate reasoning summary."""
        passed_count = sum(1 for c in checks if c["passed"])
        total = len(checks)
        
        if all_passed:
            return f"All {total} compliance checks passed. Risk level: {risk_level}. Approved for outreach."
        else:
            failed = [c["check"] for c in checks if not c["passed"]]
            return f"{passed_count}/{total} checks passed. Failed: {', '.join(failed)}. Risk level: {risk_level}. NOT approved."
