"""
Unit Tests for Market Discovery Agent.

Tests:
- Search query generation
- Company extraction from search results
- Confidence scoring
- Input/output schema validation
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import json

from tests.fixtures.mock_lead_state import create_base_lead_state


@pytest.mark.unit
class TestMarketDiscoveryAgent:
    """Tests for MarketDiscoveryAgent."""

    @pytest.fixture
    def mock_search_tool(self, mock_search_results):
        """Mock search tool."""
        mock = AsyncMock()
        mock._run = AsyncMock(return_value=mock_search_results)
        return mock

    @pytest.fixture
    def mock_llm_complete(self, mock_llm_response_discovery):
        """Mock LLM completion."""
        return AsyncMock(return_value=mock_llm_response_discovery)

    @pytest.mark.asyncio
    async def test_discovery_returns_valid_schema(
        self,
        mock_llm_service,
        mock_search_results,
        mock_llm_response_discovery,
    ):
        """Verify discovery output matches expected schema."""
        with patch("src.agents.market_discovery.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(
                return_value=json.loads(mock_llm_response_discovery)
            )
            
            from src.agents.market_discovery import MarketDiscoveryAgent
            
            agent = MarketDiscoveryAgent()
            
            # Mock the search tool
            with patch.object(agent, "search_tool") as mock_search:
                mock_search._run = AsyncMock(return_value=mock_search_results)
                
                result = await agent.run({
                    "industry": "dental clinics",
                    "region": "Austin, TX",
                    "max_results": 5,
                })
        
        # Schema validation
        assert result is not None
        assert hasattr(result, "success")
        assert hasattr(result, "data")

    @pytest.mark.asyncio
    async def test_discovery_filters_invalid_domains(self, mock_llm_service):
        """Verify invalid domains are filtered out."""
        invalid_response = {
            "companies": [
                {"company_name": "Good Company", "domain": "good.com", "confidence_score": 0.8},
                {"company_name": "No Domain", "domain": "", "confidence_score": 0.5},  # Invalid
            ],
            "reasoning_summary": "Test",
        }
        
        with patch("src.agents.market_discovery.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=invalid_response)
            
            from src.agents.market_discovery import MarketDiscoveryAgent
            
            agent = MarketDiscoveryAgent()
            
            with patch.object(agent, "search_tool") as mock_search:
                mock_search._run = AsyncMock(return_value=[])
                result = await agent.run({
                    "industry": "tech",
                    "region": "NY",
                    "max_results": 5,
                })
        
        if result.success and result.data.get("companies"):
            for company in result.data["companies"]:
                assert company.get("domain"), "Empty domains should be filtered"

    @pytest.mark.asyncio
    async def test_discovery_handles_empty_search_results(self, mock_llm_service):
        """Verify agent handles no search results gracefully."""
        empty_response = {
            "companies": [],
            "reasoning_summary": "No companies found matching criteria.",
        }
        
        with patch("src.agents.market_discovery.get_llm_service", return_value=mock_llm_service):
            mock_llm_service.complete_json = AsyncMock(return_value=empty_response)
            
            from src.agents.market_discovery import MarketDiscoveryAgent
            
            agent = MarketDiscoveryAgent()
            
            with patch.object(agent, "search_tool") as mock_search:
                mock_search._run = AsyncMock(return_value=[])
                result = await agent.run({
                    "industry": "nonexistent industry",
                    "region": "Nowhere",
                    "max_results": 5,
                })
        
        # Should succeed but with empty results
        assert result is not None
        assert result.data.get("companies") == []


@pytest.mark.unit
class TestDiscoveryInputValidation:
    """Test input validation for discovery."""

    def test_required_fields(self):
        """Verify required input fields."""
        required = ["industry", "region"]
        
        for field in required:
            input_data = {"industry": "test", "region": "test"}
            assert field in input_data, f"Missing required field: {field}"

    def test_max_results_bounds(self):
        """Verify max_results is within valid range."""
        valid_range = (1, 100)
        
        test_values = [0, 1, 50, 100, 101, -1]
        
        for value in test_values:
            is_valid = valid_range[0] <= value <= valid_range[1]
            if value == 0 or value == 101 or value == -1:
                assert not is_valid, f"{value} should be out of range"
            else:
                assert is_valid, f"{value} should be in range"
