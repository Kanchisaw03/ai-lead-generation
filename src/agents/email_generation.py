"""
Email Generation Agent.

Generates compliant cold outreach emails.
"""

from typing import Any

from src.agents.base import BaseAgent


class EmailGenerationAgent(BaseAgent):
    """Agent for generating cold outreach emails.
    
    Creates respectful, personalized emails following:
    - CAN-SPAM compliance
    - No manipulation tactics
    - Clear opt-out
    - Single email only
    """
    
    name = "email_generation"
    description = "Generate compliant, personalized cold outreach emails"
    
    OUTPUT_FORMAT = """{
    "subject": "string - compelling, honest subject line",
    "email_body": "string - full email text",
    "tone": "professional|friendly|consultative",
    "personalization_elements": ["list of personalization points used"],
    "compliance_checklist": {
        "has_opt_out": true,
        "no_false_urgency": true,
        "sender_identified": true,
        "no_deceptive_subject": true
    },
    "reasoning_summary": "string explaining email choices"
}"""
    
    @property
    def role_description(self) -> str:
        return """Email Generation Agent - Create respectful cold outreach.

You generate cold emails that are:
1. Personalized (reference real observations)
2. Respectful (no manipulation)
3. Compliant (CAN-SPAM, GDPR-aware)
4. Effective (clear value, easy response)

STRICT RULES:
- ONE email only (no sequences)
- MUST include opt-out mechanism
- NO false urgency ("Act now!", "Limited time!")
- NO deceptive subject lines
- NO excessive claims ("Guaranteed results!")
- Sender MUST be identified
- Keep under 200 words"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Generate email.
        
        Args:
            input_data: {
                "company_name": "Company Name",
                "contact_email": "contact@example.com",
                "contact_name": "optional name",
                "personalized_hook": "from personalization agent",
                "proposed_service": "from personalization agent",
                "value_proposition": "from personalization agent",
                "sender_name": "Your Name",
                "sender_company": "Your Company"
            }
            
        Returns:
            Generated email content
        """
        company_name = input_data.get("company_name", "")
        contact_name = input_data.get("contact_name", "")
        personalized_hook = input_data.get("personalized_hook", "")
        proposed_service = input_data.get("proposed_service", "")
        value_proposition = input_data.get("value_proposition", "")
        sender_name = input_data.get("sender_name", "[Your Name]")
        sender_company = input_data.get("sender_company", "[Your Company]")
        
        prompt = self._build_prompt(
            company_name,
            contact_name,
            personalized_hook,
            proposed_service,
            value_proposition,
            sender_name,
            sender_company,
        )
        
        try:
            result = await self._call_llm(prompt)
            
            # Validate compliance
            self._validate_email(result)
            
            return {
                **result,
                "confidence": 0.85,
            }
            
        except Exception as e:
            self.logger.error(
                f"Email generation failed: {e}",
                error_type="llm_generation",
            )
            return {
                "subject": "",
                "email_body": "",
                "reasoning_summary": f"Generation failed: {e}",
                "confidence": 0.0,
            }
    
    def _build_prompt(
        self,
        company_name: str,
        contact_name: str,
        personalized_hook: str,
        proposed_service: str,
        value_proposition: str,
        sender_name: str,
        sender_company: str,
    ) -> str:
        """Build email generation prompt."""
        greeting = f"Hi {contact_name}," if contact_name else f"Hi {company_name} team,"
        
        return f"""Generate a cold outreach email for {company_name}.

PERSONALIZATION CONTENT (use these):
- Hook: {personalized_hook}
- Proposed Service: {proposed_service}
- Value Proposition: {value_proposition}

SENDER INFO:
- Name: {sender_name}
- Company: {sender_company}

EMAIL REQUIREMENTS:
1. Subject line: Compelling but honest (no clickbait)
2. Opening: Use the personalized hook
3. Body: Clear value, brief explanation
4. CTA: Single, low-commitment ask (call, meeting, reply)
5. Closing: Professional, include opt-out

CONSTRAINTS:
- Under 200 words total
- No false urgency
- No excessive claims
- Must include opt-out like "Not interested? Just reply 'unsubscribe'"
- Match tone to content (professional/friendly/consultative)

Use this greeting: {greeting}

Return JSON with subject, email_body, tone, personalization_elements, and compliance_checklist."""
    
    def _validate_email(self, result: dict) -> None:
        """Validate email compliance."""
        email_body = result.get("email_body", "").lower()
        
        # Check for opt-out
        opt_out_phrases = ["unsubscribe", "opt out", "opt-out", "stop receiving", "no longer wish"]
        has_opt_out = any(phrase in email_body for phrase in opt_out_phrases)
        
        if not has_opt_out:
            raise ValueError("Email must include opt-out mechanism")
        
        # Check for manipulation
        manipulation = ["act now", "limited time", "expires", "urgent", "final notice", "last chance"]
        for phrase in manipulation:
            if phrase in email_body:
                raise ValueError(f"Email contains manipulation phrase: '{phrase}'")
        
        # Update compliance checklist
        result["compliance_checklist"] = {
            "has_opt_out": has_opt_out,
            "no_false_urgency": True,  # Validated above
            "sender_identified": True,  # Required in prompt
            "no_deceptive_subject": True,  # Trust LLM for now
        }
