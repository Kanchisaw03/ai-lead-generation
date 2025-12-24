"""
Search Tool for Market Discovery.

Integrates with search APIs (SerpAPI, Brave, Google) for company discovery.
"""

from typing import Any

import httpx

from src.config import settings
from src.tools.base import BaseTool, ToolResult
from src.utils.logging import get_logger

logger = get_logger(__name__)


class SearchTool(BaseTool):
    """Search tool for discovering companies and business information.
    
    Supports multiple search providers:
    - SerpAPI (default)
    - Brave Search
    - Google Custom Search
    """
    
    name = "search"
    description = "Search for companies, business information, and market data"
    service_name = "search_api"
    
    # API endpoints
    ENDPOINTS = {
        "serpapi": "https://serpapi.com/search",
        "brave": "https://api.search.brave.com/res/v1/web/search",
        "google": "https://www.googleapis.com/customsearch/v1",
    }
    
    def __init__(self) -> None:
        """Initialize search tool."""
        super().__init__()
        self._client = httpx.AsyncClient(timeout=30.0)
        self._provider = settings.search_api_provider
        self._api_key = settings.search_api_key
    
    async def _execute(
        self,
        query: str,
        *,
        num_results: int = 10,
        location: str | None = None,
    ) -> ToolResult:
        """Execute search query.
        
        Args:
            query: Search query
            num_results: Number of results to return
            location: Optional location filter
            
        Returns:
            ToolResult with search results
        """
        if not self._api_key:
            # Return mock results for development
            return self._mock_results(query)
        
        try:
            if self._provider == "serpapi":
                return await self._search_serpapi(query, num_results, location)
            elif self._provider == "brave":
                return await self._search_brave(query, num_results)
            else:
                return await self._search_google(query, num_results)
                
        except httpx.HTTPError as e:
            logger.error("search_api_error", error=str(e), provider=self._provider)
            return ToolResult(
                success=False,
                error=f"Search API error: {e}",
                source=self._provider,
            )
    
    async def _search_serpapi(
        self,
        query: str,
        num_results: int,
        location: str | None,
    ) -> ToolResult:
        """Search using SerpAPI."""
        params = {
            "api_key": self._api_key,
            "q": query,
            "num": num_results,
            "engine": "google",
        }
        if location:
            params["location"] = location
        
        response = await self._client.get(self.ENDPOINTS["serpapi"], params=params)
        response.raise_for_status()
        data = response.json()
        
        results = []
        for item in data.get("organic_results", [])[:num_results]:
            results.append({
                "title": item.get("title"),
                "url": item.get("link"),
                "snippet": item.get("snippet"),
                "domain": self._extract_domain(item.get("link", "")),
            })
        
        return ToolResult(
            success=True,
            data=results,
            source="serpapi",
            confidence=0.9,
            metadata={"query": query, "result_count": len(results)},
        )
    
    async def _search_brave(self, query: str, num_results: int) -> ToolResult:
        """Search using Brave Search API."""
        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self._api_key,
        }
        params = {
            "q": query,
            "count": num_results,
        }
        
        response = await self._client.get(
            self.ENDPOINTS["brave"],
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        data = response.json()
        
        results = []
        for item in data.get("web", {}).get("results", [])[:num_results]:
            results.append({
                "title": item.get("title"),
                "url": item.get("url"),
                "snippet": item.get("description"),
                "domain": self._extract_domain(item.get("url", "")),
            })
        
        return ToolResult(
            success=True,
            data=results,
            source="brave",
            confidence=0.9,
            metadata={"query": query, "result_count": len(results)},
        )
    
    async def _search_google(self, query: str, num_results: int) -> ToolResult:
        """Search using Google Custom Search API."""
        params = {
            "key": self._api_key,
            "cx": settings.google_cse_id if hasattr(settings, 'google_cse_id') else "",
            "q": query,
            "num": min(num_results, 10),  # Google CSE max is 10
        }
        
        response = await self._client.get(self.ENDPOINTS["google"], params=params)
        response.raise_for_status()
        data = response.json()
        
        results = []
        for item in data.get("items", []):
            results.append({
                "title": item.get("title"),
                "url": item.get("link"),
                "snippet": item.get("snippet"),
                "domain": self._extract_domain(item.get("link", "")),
            })
        
        return ToolResult(
            success=True,
            data=results,
            source="google",
            confidence=0.9,
            metadata={"query": query, "result_count": len(results)},
        )
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            if domain.startswith("www."):
                domain = domain[4:]
            return domain
        except Exception:
            return ""
    
    def _mock_results(self, query: str) -> ToolResult:
        """Return mock results for development/testing."""
        logger.warning("search_mock_mode", message="No API key configured, using mock results")
        
        mock_data = [
            {
                "title": f"Example Company - {query}",
                "url": "https://example-company.com",
                "snippet": f"Leading provider of {query} solutions...",
                "domain": "example-company.com",
            },
            {
                "title": f"Another Business - {query}",
                "url": "https://another-business.com",
                "snippet": f"Specializing in {query} services...",
                "domain": "another-business.com",
            },
        ]
        
        return ToolResult(
            success=True,
            data=mock_data,
            source="mock",
            confidence=0.5,
            metadata={"query": query, "mock": True},
        )
    
    async def close(self) -> None:
        """Close HTTP client."""
        await self._client.aclose()
