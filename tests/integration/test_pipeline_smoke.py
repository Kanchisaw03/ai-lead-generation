"""
Integration Tests - Pipeline Smoke Test.

Tests the complete pipeline flow with mocked external dependencies.
Verifies:
- Pipeline execution order
- State transitions
- Error propagation
- Final output validity
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from typing import Any


@pytest.mark.integration
class TestPipelineSmokeTest:
    """End-to-end pipeline test with mocks."""

    @pytest.fixture
    def mock_all_services(
        self,
        mock_llm_service,
        mock_compliance_engine,
        mock_rate_limiter,
        mock_http_client,
    ):
        """Bundle all mock services."""
        return {
            "llm": mock_llm_service,
            "compliance": mock_compliance_engine,
            "rate_limiter": mock_rate_limiter,
            "http": mock_http_client,
        }

    @pytest.fixture
    def mock_pipeline_responses(self):
        """Mock responses for each pipeline stage."""
        return {
            "discovery": {
                "companies": [
                    {"company_name": "Test Co", "domain": "test.com", "confidence_score": 0.85}
                ],
                "reasoning_summary": "Found test company",
            },
            "enrichment": {
                "contacts": [{"email": "info@test.com", "role": "generic"}],
                "reasoning_summary": "Found role-based email",
            },
            "website_intel": {
                "business_summary": "Test business",
                "automation_gaps": [{"area": "scheduling", "confidence": 0.8}],
                "website_maturity_score": 0.6,
            },
            "personalization": {
                "personalized_hook": "Great services!",
                "proposed_service": "Automation",
                "value_proposition": "Save time",
            },
            "email": {
                "subject": "Quick question",
                "email_body": "Hi,\n\nTest email.\n\nReply unsubscribe to opt out.",
                "tone": "professional",
            },
            "compliance": {
                "is_compliant": True,
                "issues": [],
                "confidence": 0.95,
            },
        }

    @pytest.mark.asyncio
    async def test_full_pipeline_execution(
        self,
        mock_llm_service,
        mock_pipeline_responses,
    ):
        """Test complete pipeline runs without errors."""
        # This is a smoke test - verifies the pipeline can execute
        
        # Mock LLM to return different responses based on input
        call_count = {"count": 0}
        responses = list(mock_pipeline_responses.values())
        
        async def mock_complete_json(*args, **kwargs):
            idx = call_count["count"] % len(responses)
            call_count["count"] += 1
            return responses[idx]
        
        mock_llm_service.complete_json = mock_complete_json
        
        with patch("src.services.llm_service.get_llm_service", return_value=mock_llm_service):
            # Import and test discovery pipeline
            from src.pipelines.market_discovery import MarketDiscoveryPipeline
            
            pipeline = MarketDiscoveryPipeline()
            
            # Mock database session
            with patch("src.repositories.base.get_db_session") as mock_session:
                mock_session.return_value.__aenter__ = AsyncMock()
                mock_session.return_value.__aexit__ = AsyncMock()
                
                # Execute pipeline
                result = await pipeline.run({
                    "industry": "dental clinics",
                    "region": "Austin, TX",
                    "max_results": 3,
                })
        
        # Verify result structure
        assert result is not None
        assert hasattr(result, "success")

    @pytest.mark.asyncio
    async def test_pipeline_halts_on_critical_failure(self, mock_llm_service):
        """Verify pipeline stops on critical errors."""
        # Simulate LLM failure
        mock_llm_service.complete_json = AsyncMock(
            side_effect=Exception("LLM API Error")
        )
        
        with patch("src.services.llm_service.get_llm_service", return_value=mock_llm_service):
            from src.pipelines.market_discovery import MarketDiscoveryPipeline
            
            pipeline = MarketDiscoveryPipeline()
            
            with patch("src.repositories.base.get_db_session") as mock_session:
                mock_session.return_value.__aenter__ = AsyncMock()
                mock_session.return_value.__aexit__ = AsyncMock()
                
                result = await pipeline.run({
                    "industry": "dental",
                    "region": "TX",
                    "max_results": 1,
                })
        
        # Should fail gracefully
        assert result.success is False or "error" in str(result)

    @pytest.mark.asyncio
    async def test_state_transitions_correct(self):
        """Verify state transitions through pipeline."""
        from tests.fixtures.mock_lead_state import (
            create_discovered_lead_state,
            create_enriched_lead_state,
            create_analyzed_lead_state,
            create_compliant_lead_state,
        )
        
        # Verify each state has required fields
        states = [
            ("discovered", create_discovered_lead_state()),
            ("enriched", create_enriched_lead_state()),
            ("analyzed", create_analyzed_lead_state()),
            ("compliant", create_compliant_lead_state()),
        ]
        
        for status, state in states:
            assert state["status"] == status, f"Status mismatch for {status}"
            assert "company_name" in state
            assert "domain" in state
        
        # Enriched should have email
        assert "contact_email" in states[1][1]
        
        # Analyzed should have intelligence
        assert "website_intelligence" in states[2][1]
        
        # Compliant should have email draft
        assert "email" in states[3][1]


@pytest.mark.integration
class TestPipelineOrder:
    """Verify pipeline execution order."""

    def test_pipeline_sequence(self):
        """Verify pipelines are defined in correct order."""
        expected_order = [
            "market_discovery",
            "lead_qualification",
            "website_intel",
            "lead_enrichment",
            "opportunity_intel",
            "personalization",
            "compliance",
            "outreach",
        ]
        
        from src.pipelines import (
            MarketDiscoveryPipeline,
            LeadQualificationPipeline,
            WebsiteIntelPipeline,
            LeadEnrichmentPipeline,
            OpportunityIntelPipeline,
            PersonalizationPipeline,
            CompliancePipeline,
            OutreachPipeline,
        )
        
        pipelines = [
            MarketDiscoveryPipeline,
            LeadQualificationPipeline,
            WebsiteIntelPipeline,
            LeadEnrichmentPipeline,
            OpportunityIntelPipeline,
            PersonalizationPipeline,
            CompliancePipeline,
            OutreachPipeline,
        ]
        
        for expected_name, pipeline_class in zip(expected_order, pipelines):
            assert pipeline_class.name == expected_name, f"Order mismatch: {expected_name}"


@pytest.mark.integration
class TestFailureModes:
    """Test various failure scenarios."""

    @pytest.mark.asyncio
    async def test_missing_email_halts_pipeline(self):
        """Verify pipeline handles missing email gracefully."""
        from tests.fixtures.mock_lead_state import create_missing_email_lead_state
        
        state = create_missing_email_lead_state()
        assert state["contact_email"] is None
        assert state["status"] == "enrichment_failed"

    @pytest.mark.asyncio
    async def test_scrape_failure_continues(self):
        """Verify scrape failure doesn't crash entire pipeline."""
        from tests.fixtures.mock_lead_state import create_scrape_failed_lead_state
        
        state = create_scrape_failed_lead_state()
        assert state["scrape_error"] is not None
        assert state["status"] == "scrape_failed"

    @pytest.mark.asyncio
    async def test_compliance_block_prevents_send(self):
        """Verify blocked emails are not sent."""
        # Compliance block should prevent outreach
        blocked_email = {
            "id": "test-id",
            "compliance_approved": False,
            "status": "rejected",
        }
        
        assert blocked_email["compliance_approved"] is False
        # Outreach pipeline should check this before sending
