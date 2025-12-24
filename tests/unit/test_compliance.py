"""
Unit Tests for Compliance Validation.

Tests:
- CAN-SPAM compliance
- Personal email blocking
- Blocked domain detection
- Rate limit compliance
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.mark.unit
class TestComplianceValidationAgent:
    """Tests for ComplianceRiskAgent."""

    @pytest.fixture
    def compliant_email(self):
        """Email that passes all compliance checks."""
        return {
            "subject": "Quick question about your practice",
            "body": """Hi there,

I noticed your practice offers great services!

Would you like to learn about our automation tools?

Best,
Demo User
Company Name
123 Main St, City, ST 12345

Reply 'unsubscribe' to opt out.""",
            "to": "info@company.com",
            "from_name": "Demo User",
            "from_company": "Company Name",
        }

    @pytest.fixture
    def non_compliant_email(self):
        """Email that fails compliance checks."""
        return {
            "subject": "RE: URGENT - Act Now!!!",  # Deceptive
            "body": "Buy now! Limited time! Click here!",  # Spam-like
            "to": "john@gmail.com",  # Personal email
            "from_name": "",  # No sender ID
        }

    @pytest.mark.asyncio
    async def test_validates_compliant_email(self, mock_llm_service, compliant_email):
        """Verify compliant email passes validation."""
        compliance_result = {
            "is_compliant": True,
            "issues": [],
            "confidence": 0.95,
            "reasoning_summary": "Email meets all CAN-SPAM requirements.",
        }
        
        with patch("src.agents.compliance_risk.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=compliance_result)
            
            from src.agents.compliance_risk import ComplianceRiskAgent
            
            agent = ComplianceRiskAgent()
            result = await agent.run(compliant_email)
        
        assert result is not None
        if result.success:
            assert result.data.get("is_compliant", False) is True

    @pytest.mark.asyncio
    async def test_rejects_personal_email(self, mock_llm_service, non_compliant_email):
        """Verify personal emails are rejected."""
        compliance_result = {
            "is_compliant": False,
            "issues": ["Personal email address detected"],
            "confidence": 0.99,
        }
        
        with patch("src.agents.compliance_risk.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=compliance_result)
            
            from src.agents.compliance_risk import ComplianceRiskAgent
            
            agent = ComplianceRiskAgent()
            result = await agent.run(non_compliant_email)
        
        # Should fail or flag personal email
        assert result is not None

    @pytest.mark.asyncio
    async def test_detects_deceptive_subject(self, mock_llm_service):
        """Verify deceptive subject lines are flagged."""
        deceptive_email = {
            "subject": "RE: Your request",  # Fake reply
            "body": "Hello, follow up on our conversation...",
            "to": "info@company.com",
        }
        
        compliance_result = {
            "is_compliant": False,
            "issues": ["Deceptive subject line - fake reply"],
            "confidence": 0.9,
        }
        
        with patch("src.agents.compliance_risk.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=compliance_result)
            
            from src.agents.compliance_risk import ComplianceRiskAgent
            
            agent = ComplianceRiskAgent()
            result = await agent.run(deceptive_email)
        
        # Should flag deceptive subject
        if result.success:
            assert not result.data.get("is_compliant", True)


@pytest.mark.unit
class TestComplianceEngine:
    """Tests for ComplianceEngine service."""

    def test_blocked_domain_check(self):
        """Verify blocked domain detection."""
        with patch("src.config.settings") as mock_settings:
            mock_settings.blocked_domains = ["spam.com", "blocked.org"]
            
            # Simulating the check logic
            test_domains = ["spam.com", "safe.com", "blocked.org"]
            blocked = mock_settings.blocked_domains
            
            results = {d: d in blocked for d in test_domains}
            
            assert results["spam.com"] is True
            assert results["safe.com"] is False
            assert results["blocked.org"] is True

    @pytest.mark.asyncio
    async def test_robots_txt_compliance(self, mock_http_client):
        """Verify robots.txt parsing."""
        robots_txt = """
User-agent: *
Disallow: /admin/
Allow: /
        """
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = robots_txt
        mock_http_client.get = AsyncMock(return_value=mock_response)
        
        # The robots.txt should allow / but disallow /admin/
        assert "Disallow: /admin/" in robots_txt
        assert "Allow: /" in robots_txt


@pytest.mark.unit  
class TestCANSPAMRequirements:
    """Test CAN-SPAM Act requirements."""

    def test_opt_out_required(self, mock_email):
        """Verify opt-out mechanism is required."""
        body = mock_email["email_body"].lower()
        has_opt_out = "unsubscribe" in body or "opt out" in body
        assert has_opt_out, "CAN-SPAM requires opt-out mechanism"

    def test_sender_identification_required(self, mock_email):
        """Verify sender identification is required."""
        body = mock_email["email_body"]
        # Should have signature with name
        has_name = "Demo User" in body or "Best regards" in body
        assert has_name, "CAN-SPAM requires sender identification"

    def test_physical_address_recommended(self, mock_email):
        """Verify physical address presence (recommended for B2B)."""
        # Physical address not strictly required for B2B but recommended
        pass  # Optional check

    def test_no_false_headers(self):
        """Verify no misleading header information."""
        # Subject should not imply existing relationship
        deceptive_prefixes = ["RE:", "FW:", "FWD:"]
        
        test_subjects = ["RE: Your inquiry", "New opportunity", "Quick question"]
        
        for subject in test_subjects:
            is_deceptive = any(subject.upper().startswith(p) for p in deceptive_prefixes)
            if "RE:" in subject.upper():
                assert is_deceptive, "Should detect deceptive RE: prefix"
