"""
Web Scraper Tool with Robots.txt Compliance.

Fetches and parses public web pages while respecting robots.txt.
"""

from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from src.config import settings
from src.services.compliance_engine import get_compliance_engine
from src.tools.base import BaseTool, ToolResult
from src.utils.logging import get_logger

logger = get_logger(__name__)


class WebScraperTool(BaseTool):
    """Web scraper tool for extracting public website data.
    
    Features:
    - robots.txt compliance
    - HTML parsing with BeautifulSoup
    - Playwright rendering for JS-heavy pages (optional)
    - Structured data extraction
    """
    
    name = "web_scraper"
    description = "Fetch and parse public web pages with robots.txt compliance"
    service_name = "web_scraper"
    
    USER_AGENT = "AI-Lead-Platform-Bot/1.0 (+https://ai-lead-platform.local/bot)"
    
    def __init__(self) -> None:
        """Initialize web scraper."""
        super().__init__()
        self._client = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": self.USER_AGENT},
            follow_redirects=True,
        )
    
    async def _execute(
        self,
        url: str,
        *,
        extract_links: bool = True,
        extract_text: bool = True,
        max_text_length: int = 10000,
    ) -> ToolResult:
        """Fetch and parse a web page.
        
        Args:
            url: URL to fetch
            extract_links: Whether to extract links
            extract_text: Whether to extract text content
            max_text_length: Maximum text length to return
            
        Returns:
            ToolResult with parsed page data
        """
        # Check compliance first
        try:
            await self.compliance.check_url_allowed(url)
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                source="compliance_check",
            )
        
        try:
            response = await self._client.get(url)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.text, "lxml")
            
            # Extract data
            data = {
                "url": str(response.url),
                "status_code": response.status_code,
                "title": self._get_title(soup),
                "meta_description": self._get_meta_description(soup),
            }
            
            if extract_text:
                data["text_content"] = self._get_text_content(soup, max_text_length)
            
            if extract_links:
                data["links"] = self._get_links(soup, str(response.url))
            
            # Extract structured data
            data["tech_signals"] = self._detect_tech_signals(soup, response.text)
            data["contact_info"] = self._extract_contact_info(soup)
            data["ctas"] = self._extract_ctas(soup)
            
            return ToolResult(
                success=True,
                data=data,
                source="web_scraper",
                confidence=0.95,
                metadata={"url": url},
            )
            
        except httpx.HTTPError as e:
            logger.error("scraper_http_error", url=url, error=str(e))
            return ToolResult(
                success=False,
                error=f"HTTP error: {e}",
                source="web_scraper",
            )
    
    def _get_title(self, soup: BeautifulSoup) -> str | None:
        """Extract page title."""
        title_tag = soup.find("title")
        return title_tag.get_text(strip=True) if title_tag else None
    
    def _get_meta_description(self, soup: BeautifulSoup) -> str | None:
        """Extract meta description."""
        meta = soup.find("meta", attrs={"name": "description"})
        if meta:
            return meta.get("content", "").strip()
        return None
    
    def _get_text_content(self, soup: BeautifulSoup, max_length: int) -> str:
        """Extract main text content."""
        # Remove script, style, nav, footer elements
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        
        # Get text
        text = soup.get_text(separator=" ", strip=True)
        
        # Clean up whitespace
        import re
        text = re.sub(r"\s+", " ", text)
        
        return text[:max_length]
    
    def _get_links(self, soup: BeautifulSoup, base_url: str) -> list[dict]:
        """Extract links from page."""
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            
            # Skip anchors, javascript, mailto
            if href.startswith(("#", "javascript:", "mailto:", "tel:")):
                continue
            
            # Resolve relative URLs
            full_url = urljoin(base_url, href)
            
            links.append({
                "url": full_url,
                "text": a.get_text(strip=True)[:100],
                "internal": urlparse(full_url).netloc == urlparse(base_url).netloc,
            })
        
        return links[:50]  # Limit to 50 links
    
    def _detect_tech_signals(self, soup: BeautifulSoup, html: str) -> dict[str, Any]:
        """Detect technology signals in the page."""
        signals = {
            "frameworks": [],
            "platforms": [],
            "tools": [],
        }
        
        # Check for common frameworks/platforms
        tech_patterns = {
            "wordpress": ["wp-content", "wp-includes", "wordpress"],
            "shopify": ["shopify", "cdn.shopify"],
            "wix": ["wix.com", "wixsite"],
            "squarespace": ["squarespace"],
            "react": ["react", "__NEXT_DATA__", "nextjs"],
            "angular": ["ng-version", "angular"],
            "vue": ["vue", "nuxt"],
            "hubspot": ["hubspot", "hs-scripts"],
            "salesforce": ["salesforce", "pardot"],
            "intercom": ["intercom"],
            "zendesk": ["zendesk"],
            "google_analytics": ["google-analytics", "gtag", "ga.js"],
            "google_tag_manager": ["googletagmanager"],
            "facebook_pixel": ["fbevents", "facebook.net"],
        }
        
        html_lower = html.lower()
        for tech, patterns in tech_patterns.items():
            for pattern in patterns:
                if pattern in html_lower:
                    signals["tools"].append(tech)
                    break
        
        # Check for forms (indicate manual processes)
        forms = soup.find_all("form")
        signals["has_forms"] = len(forms) > 0
        signals["form_count"] = len(forms)
        
        # Check for chat widgets
        chat_indicators = ["chat", "livechat", "tawk", "drift", "crisp", "olark"]
        signals["has_chat"] = any(ind in html_lower for ind in chat_indicators)
        
        return signals
    
    def _extract_contact_info(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract contact information from page."""
        import re
        
        contact = {}
        text = soup.get_text()
        
        # Find email patterns (role-based only)
        email_pattern = r"(?:info|contact|hello|support|sales)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        emails = re.findall(email_pattern, text.lower())
        contact["emails"] = list(set(emails))[:5]
        
        # Find phone patterns
        phone_pattern = r"[\+]?[(]?[0-9]{1,3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}"
        phones = re.findall(phone_pattern, text)
        contact["phones"] = list(set(phones))[:5]
        
        # Find address patterns (simplified)
        address_link = soup.find("a", href=lambda x: x and "maps.google" in x)
        if address_link:
            contact["address_link"] = address_link.get("href")
        
        return contact
    
    def _extract_ctas(self, soup: BeautifulSoup) -> list[str]:
        """Extract calls-to-action from page."""
        ctas = []
        
        # Look for buttons and CTA-like elements
        cta_keywords = [
            "get started", "contact us", "request", "demo", "free trial",
            "sign up", "subscribe", "learn more", "get quote", "book",
            "schedule", "consultation",
        ]
        
        for element in soup.find_all(["button", "a"]):
            text = element.get_text(strip=True).lower()
            for keyword in cta_keywords:
                if keyword in text:
                    ctas.append(element.get_text(strip=True))
                    break
        
        return list(set(ctas))[:10]
    
    async def close(self) -> None:
        """Close HTTP client."""
        await self._client.aclose()
