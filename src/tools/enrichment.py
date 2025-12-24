"""
Enrichment Tool for Lead Data Enhancement.

Integrates with enrichment APIs (Hunter.io, Apollo, Clearbit).
"""

from typing import Any

import httpx

from src.config import settings
from src.tools.base import BaseTool, ToolResult
from src.utils.logging import get_logger
from src.utils.validators import validate_domain, validate_email

logger = get_logger(__name__)


class EnrichmentTool(BaseTool):
    """Enrichment tool for company and contact data.
    
    Supports multiple providers:
    - Hunter.io (email finding)
    - Apollo (contact enrichment)
    - Clearbit (company data)
    """
    
    name = "enrichment"
    description = "Enrich company and lead data with contact information"
    service_name = "enrichment_api"
    
    # API endpoints
    ENDPOINTS = {
        "hunter": {
            "domain": "https://api.hunter.io/v2/domain-search",
            "email_verify": "https://api.hunter.io/v2/email-verifier",
        },
        "apollo": {
            "people": "https://api.apollo.io/v1/people/search",
            "organizations": "https://api.apollo.io/v1/organizations/search",
        },
        "clearbit": {
            "company": "https://company.clearbit.com/v2/companies/find",
        },
    }
    
    def __init__(self) -> None:
        """Initialize enrichment tool."""
        super().__init__()
        self._client = httpx.AsyncClient(timeout=30.0)
        self._provider = settings.enrichment_api_provider
        self._api_key = settings.enrichment_api_key
    
    async def _execute(
        self,
        domain: str,
        *,
        find_emails: bool = True,
        company_data: bool = True,
    ) -> ToolResult:
        """Enrich data for a domain.
        
        Args:
            domain: Company domain to enrich
            find_emails: Whether to find emails
            company_data: Whether to get company data
            
        Returns:
            ToolResult with enriched data
        """
        # Validate domain
        try:
            domain = validate_domain(domain)
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"Invalid domain: {e}",
                source="validation",
            )
        
        if not self._api_key:
            return self._mock_enrichment(domain)
        
        try:
            if self._provider == "hunter":
                return await self._enrich_hunter(domain, find_emails)
            elif self._provider == "apollo":
                return await self._enrich_apollo(domain, find_emails)
            else:
                return await self._enrich_clearbit(domain)
                
        except httpx.HTTPError as e:
            logger.error("enrichment_api_error", error=str(e), provider=self._provider)
            return ToolResult(
                success=False,
                error=f"Enrichment API error: {e}",
                source=self._provider,
            )
    
    async def _enrich_hunter(self, domain: str, find_emails: bool) -> ToolResult:
        """Enrich using Hunter.io API."""
        params = {
            "api_key": self._api_key,
            "domain": domain,
        }
        
        response = await self._client.get(
            self.ENDPOINTS["hunter"]["domain"],
            params=params,
        )
        response.raise_for_status()
        data = response.json()
        
        result_data = data.get("data", {})
        
        # Filter to role-based emails only
        emails = []
        for email_data in result_data.get("emails", []):
            email = email_data.get("value", "")
            email_type = email_data.get("type", "")
            
            # Only include generic/role-based emails
            if email_type == "generic" or self._is_role_based_email(email):
                emails.append({
                    "email": email,
                    "type": email_type,
                    "confidence": email_data.get("confidence", 0),
                    "department": email_data.get("department"),
                })
        
        return ToolResult(
            success=True,
            data={
                "domain": domain,
                "company_name": result_data.get("organization"),
                "emails": emails,
                "phone_numbers": result_data.get("phones", []),
                "linkedin_url": result_data.get("linkedin"),
                "twitter_url": result_data.get("twitter"),
                "employee_count": result_data.get("employees_count"),
                "industry": result_data.get("industry"),
            },
            source="hunter",
            confidence=0.9,
            metadata={"domain": domain},
        )
    
    async def _enrich_apollo(self, domain: str, find_emails: bool) -> ToolResult:
        """Enrich using Apollo API."""
        headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
        }
        payload = {
            "api_key": self._api_key,
            "q_organization_domains": domain,
        }
        
        response = await self._client.post(
            self.ENDPOINTS["apollo"]["organizations"],
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        
        organizations = data.get("organizations", [])
        if not organizations:
            return ToolResult(
                success=True,
                data={"domain": domain, "found": False},
                source="apollo",
                confidence=0.0,
            )
        
        org = organizations[0]
        
        return ToolResult(
            success=True,
            data={
                "domain": domain,
                "company_name": org.get("name"),
                "industry": org.get("industry"),
                "employee_count": org.get("estimated_num_employees"),
                "linkedin_url": org.get("linkedin_url"),
                "location": org.get("primary_domain"),
                "description": org.get("short_description"),
            },
            source="apollo",
            confidence=0.85,
            metadata={"domain": domain},
        )
    
    async def _enrich_clearbit(self, domain: str) -> ToolResult:
        """Enrich using Clearbit API."""
        headers = {
            "Authorization": f"Bearer {self._api_key}",
        }
        params = {
            "domain": domain,
        }
        
        response = await self._client.get(
            self.ENDPOINTS["clearbit"]["company"],
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        data = response.json()
        
        return ToolResult(
            success=True,
            data={
                "domain": domain,
                "company_name": data.get("name"),
                "industry": data.get("category", {}).get("industry"),
                "employee_count": data.get("metrics", {}).get("employees"),
                "location": data.get("geo", {}).get("city"),
                "country": data.get("geo", {}).get("country"),
                "linkedin_url": data.get("linkedin", {}).get("handle"),
                "description": data.get("description"),
                "tech": data.get("tech", []),
            },
            source="clearbit",
            confidence=0.9,
            metadata={"domain": domain},
        )
    
    def _is_role_based_email(self, email: str) -> bool:
        """Check if email is role-based (not personal)."""
        role_prefixes = {
            "info", "contact", "hello", "support", "sales", "admin",
            "office", "team", "help", "inquiries", "business", "press",
            "media", "partnerships", "careers", "jobs", "hr",
        }
        prefix = email.split("@")[0].lower()
        return prefix in role_prefixes
    
    def _mock_enrichment(self, domain: str) -> ToolResult:
        """Return mock enrichment for development."""
        logger.warning("enrichment_mock_mode", message="No API key, using mock data")
        
        return ToolResult(
            success=True,
            data={
                "domain": domain,
                "company_name": f"Company at {domain}",
                "emails": [{"email": f"info@{domain}", "type": "generic", "confidence": 80}],
                "phone_numbers": [],
                "linkedin_url": None,
                "employee_count": None,
                "industry": "Unknown",
            },
            source="mock",
            confidence=0.3,
            metadata={"domain": domain, "mock": True},
        )
    
    async def verify_email(self, email: str) -> ToolResult:
        """Verify an email address.
        
        Args:
            email: Email to verify
            
        Returns:
            ToolResult with verification status
        """
        if not self._api_key or self._provider != "hunter":
            return ToolResult(
                success=True,
                data={"email": email, "verified": False, "reason": "No API key"},
                source="mock",
                confidence=0.0,
            )
        
        try:
            params = {
                "api_key": self._api_key,
                "email": email,
            }
            
            response = await self._client.get(
                self.ENDPOINTS["hunter"]["email_verify"],
                params=params,
            )
            response.raise_for_status()
            data = response.json()
            
            result = data.get("data", {})
            
            return ToolResult(
                success=True,
                data={
                    "email": email,
                    "verified": result.get("status") == "valid",
                    "status": result.get("status"),
                    "score": result.get("score"),
                    "disposable": result.get("disposable"),
                    "webmail": result.get("webmail"),
                },
                source="hunter",
                confidence=0.95,
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                source="hunter",
            )
    
    async def close(self) -> None:
        """Close HTTP client."""
        await self._client.aclose()
