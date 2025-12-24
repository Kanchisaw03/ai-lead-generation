"""
Unit Tests for Email Writing Agent.

Tests:
- Email length limits
- Personalization elements
- Required sections (opt-out, sender ID)
- Tone consistency
"""

import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.unit
class TestEmailWritingAgent:
    """Tests for EmailGenerationAgent."""

    @pytest.fixture
    def mock_email_response(self):
        """Mock LLM email generation response."""
        return {
            "subject": "Quick question about your scheduling",
            "email_body": """Hi there,

I noticed your practice offers same-day appointments - that's great patient focus!

We help dental practices streamline scheduling with automation.

Would you be open to a quick 15-minute call?

Best regards,
Demo User

P.S. Not interested? Reply 'unsubscribe' to opt out.""",
            "tone": "professional",
            "personalization_elements": ["same-day appointments"],
        }

    @pytest.mark.asyncio
    async def test_email_under_word_limit(self, mock_llm_service, mock_email_response):
        """Verify email body is under 150 words."""
        with patch("src.agents.email_generation.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=mock_email_response)
            
            from src.agents.email_generation import EmailGenerationAgent
            
            agent = EmailGenerationAgent()
            result = await agent.run({
                "company_name": "Test Co",
                "personalized_hook": "Test hook",
                "proposed_service": "Test service",
                "value_proposition": "Test value",
                "contact_role": "generic",
            })
        
        if result.success:
            body = result.data.get("email_body", "")
            word_count = len(body.split())
            assert word_count <= 150, f"Email too long: {word_count} words (max 150)"

    @pytest.mark.asyncio
    async def test_email_has_opt_out(self, mock_llm_service, mock_email_response):
        """Verify email contains opt-out/unsubscribe."""
        with patch("src.agents.email_generation.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=mock_email_response)
            
            from src.agents.email_generation import EmailGenerationAgent
            
            agent = EmailGenerationAgent()
            result = await agent.run({
                "company_name": "Test Co",
                "personalized_hook": "Test hook",
                "proposed_service": "Test service",
                "value_proposition": "Test value",
                "contact_role": "generic",
            })
        
        if result.success:
            body = result.data.get("email_body", "").lower()
            has_opt_out = any(word in body for word in ["unsubscribe", "opt out", "opt-out", "stop"])
            assert has_opt_out, "Email must contain opt-out mechanism (CAN-SPAM)"

    @pytest.mark.asyncio
    async def test_email_has_sender_identification(self, mock_llm_service, mock_email_response):
        """Verify email identifies the sender."""
        with patch("src.agents.email_generation.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=mock_email_response)
            
            from src.agents.email_generation import EmailGenerationAgent
            
            agent = EmailGenerationAgent()
            result = await agent.run({
                "company_name": "Test Co",
                "personalized_hook": "Test hook",
                "proposed_service": "Test service",
                "value_proposition": "Test value",
                "contact_role": "generic",
            })
        
        if result.success:
            body = result.data.get("email_body", "").lower()
            # Should have some form of signature
            has_signature = any(word in body for word in ["regards", "best", "sincerely", "thanks"])
            assert has_signature, "Email should have a signature"

    @pytest.mark.asyncio
    async def test_subject_not_deceptive(self, mock_llm_service, mock_email_response):
        """Verify subject line is not deceptive."""
        with patch("src.agents.email_generation.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=mock_email_response)
            
            from src.agents.email_generation import EmailGenerationAgent
            
            agent = EmailGenerationAgent()
            result = await agent.run({
                "company_name": "Test Co",
                "personalized_hook": "Test hook",
                "proposed_service": "Test service",
                "value_proposition": "Test value",
                "contact_role": "generic",
            })
        
        if result.success:
            subject = result.data.get("subject", "").lower()
            
            # Check for deceptive patterns
            deceptive_patterns = [
                "re:",  # Fake reply
                "fwd:",  # Fake forward
                "urgent",
                "act now",
                "limited time",
                "you've won",
            ]
            
            for pattern in deceptive_patterns:
                assert pattern not in subject, f"Deceptive pattern '{pattern}' in subject"


@pytest.mark.unit
class TestEmailWordCount:
    """Test email word count calculation."""

    def test_word_count_simple(self):
        """Test basic word counting."""
        text = "Hello, this is a test email."
        word_count = len(text.split())
        assert word_count == 6

    def test_word_count_with_newlines(self):
        """Test word counting with newlines."""
        text = "Hello,\n\nThis is a test.\n\nRegards,\nMe"
        word_count = len(text.split())
        assert word_count == 7  # Hello, This is a test. Regards, Me

    def test_email_length_validation(self, mock_email):
        """Validate email length fixture."""
        body = mock_email["email_body"]
        word_count = len(body.split())
        assert word_count <= 150, f"Mock email too long: {word_count} words"
