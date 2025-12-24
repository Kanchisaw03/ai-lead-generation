"""
Compliance Engine for AI Lead Generation Platform.

Enforces legal and ethical constraints:
- robots.txt compliance
- Rate limit enforcement
- Blocked domain management
- Email legality checks
"""

import asyncio
from functools import lru_cache
from typing import Any
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from src.config import settings
from src.utils.exceptions import ComplianceViolationError, ScrapingBlockedError
from src.utils.logging import ComplianceLogger

logger = ComplianceLogger()


class ComplianceEngine:
    """Enforce compliance rules across the platform.
    
    This is the internal lawyer - it blocks non-compliant operations.
    """
    
    # User agent for robots.txt compliance
    USER_AGENT = "AI-Lead-Platform-Bot/1.0"
    
    # Default blocked domains
    DEFAULT_BLOCKED_DOMAINS = {
        "linkedin.com",  # Requires auth
        "facebook.com",  # Requires auth
        "twitter.com",   # Rate limited
        "x.com",         # Rate limited
        "instagram.com", # Requires auth
    }
    
    def __init__(self) -> None:
        """Initialize compliance engine."""
        self._robots_cache: dict[str, RobotFileParser] = {}
        self._blocked_domains = set(settings.blocked_domains) | self.DEFAULT_BLOCKED_DOMAINS
        self._client = httpx.AsyncClient(timeout=10.0)
    
    async def check_url_allowed(self, url: str) -> bool:
        """Check if a URL can be accessed.
        
        Args:
            url: URL to check
            
        Returns:
            True if allowed
            
        Raises:
            ComplianceViolationError: If URL is blocked
        """
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove www prefix
        if domain.startswith("www."):
            domain = domain[4:]
        
        # Check blocked domains
        if domain in self._blocked_domains:
            logger.violation(
                violation_type="blocked_domain",
                resource=url,
                reason=f"Domain {domain} is in blocked list",
            )
            raise ComplianceViolationError(
                f"Domain {domain} is blocked",
                violation_type="blocked_domain",
                resource=url,
            )
        
        # Check robots.txt if enabled
        if settings.respect_robots_txt:
            allowed = await self._check_robots_txt(url)
            if not allowed:
                logger.violation(
                    violation_type="robots_txt",
                    resource=url,
                    reason="Blocked by robots.txt",
                )
                raise ScrapingBlockedError(
                    f"URL blocked by robots.txt: {url}",
                    url=url,
                    reason="robots.txt disallows access",
                )
        
        logger.check_passed(
            check_type="url_access",
            resource=url,
        )
        return True
    
    async def _check_robots_txt(self, url: str) -> bool:
        """Check robots.txt for URL.
        
        Args:
            url: URL to check
            
        Returns:
            True if allowed by robots.txt
        """
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        
        # Check cache
        if robots_url in self._robots_cache:
            parser = self._robots_cache[robots_url]
            return parser.can_fetch(self.USER_AGENT, url)
        
        # Fetch and parse robots.txt
        try:
            response = await self._client.get(robots_url)
            
            if response.status_code == 200:
                parser = RobotFileParser()
                parser.parse(response.text.split("\n"))
            else:
                # No robots.txt or error - assume allowed
                parser = RobotFileParser()
                parser.parse([])  # Empty = allow all
            
            self._robots_cache[robots_url] = parser
            return parser.can_fetch(self.USER_AGENT, url)
            
        except Exception:
            # If we can't fetch robots.txt, assume allowed
            return True
    
    def check_email_compliance(
        self,
        email_body: str,
        *,
        has_opt_out: bool = False,
        sender_identified: bool = False,
    ) -> dict[str, Any]:
        """Check email compliance with CAN-SPAM and best practices.
        
        Args:
            email_body: Email body text
            has_opt_out: Whether email has opt-out mechanism
            sender_identified: Whether sender is identified
            
        Returns:
            Compliance check result
        """
        issues = []
        risk_level = "low"
        
        # Check for opt-out
        if not has_opt_out:
            opt_out_phrases = ["unsubscribe", "opt-out", "opt out", "stop receiving"]
            if not any(phrase in email_body.lower() for phrase in opt_out_phrases):
                issues.append("Missing opt-out mechanism (CAN-SPAM violation)")
                risk_level = "high"
        
        # Check for manipulation tactics
        manipulation_phrases = [
            "act now",
            "limited time",
            "expires today",
            "don't miss out",
            "urgent",
            "final notice",
        ]
        for phrase in manipulation_phrases:
            if phrase in email_body.lower():
                issues.append(f"Manipulative language detected: '{phrase}'")
                if risk_level == "low":
                    risk_level = "medium"
        
        # Check for excessive claims
        excessive_phrases = [
            "guarantee",
            "100%",
            "risk-free",
            "no obligation",
        ]
        for phrase in excessive_phrases:
            if phrase in email_body.lower():
                issues.append(f"Potentially excessive claim: '{phrase}'")
                if risk_level == "low":
                    risk_level = "medium"
        
        # Check sender identification
        if not sender_identified:
            issues.append("Sender not clearly identified")
            if risk_level == "low":
                risk_level = "medium"
        
        approved = len(issues) == 0 or risk_level == "low"
        
        result = {
            "approved": approved,
            "risk_level": risk_level,
            "issues": issues,
            "rejection_reason": "; ".join(issues) if not approved else None,
        }
        
        # Log compliance check
        if approved:
            logger.check_passed(
                check_type="email_compliance",
                resource="email",
                details={"risk_level": risk_level},
            )
        else:
            logger.violation(
                violation_type="email_compliance",
                resource="email",
                reason=result["rejection_reason"],
            )
        
        return result
    
    def check_data_source(self, source: str, data_type: str) -> bool:
        """Check if a data source is legitimate.
        
        Args:
            source: Data source name
            data_type: Type of data being sourced
            
        Returns:
            True if source is legitimate
            
        Raises:
            ComplianceViolationError: If source is not allowed
        """
        # Blocked data acquisition methods
        blocked_methods = {
            "scraping_login_required",
            "captcha_bypass",
            "session_hijacking",
            "browser_fingerprinting",
            "personal_data_purchase",
        }
        
        if source in blocked_methods:
            logger.violation(
                violation_type="data_source",
                resource=source,
                reason=f"Data acquisition method '{source}' not allowed",
            )
            raise ComplianceViolationError(
                f"Data source '{source}' is not allowed for compliance reasons",
                violation_type="data_source",
                resource=source,
            )
        
        logger.check_passed(
            check_type="data_source",
            resource=source,
            details={"data_type": data_type},
        )
        return True
    
    def is_domain_blocked(self, domain: str) -> bool:
        """Check if a domain is blocked.
        
        Args:
            domain: Domain to check
            
        Returns:
            True if blocked
        """
        domain = domain.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain in self._blocked_domains
    
    def add_blocked_domain(self, domain: str) -> None:
        """Add a domain to the blocked list.
        
        Args:
            domain: Domain to block
        """
        domain = domain.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        self._blocked_domains.add(domain)
        logger.audit(
            action="domain_blocked",
            entity_type="domain",
            entity_id=domain,
            actor="system",
        )
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()


# Singleton instance
_compliance_engine: ComplianceEngine | None = None


def get_compliance_engine() -> ComplianceEngine:
    """Get the compliance engine singleton."""
    global _compliance_engine
    if _compliance_engine is None:
        _compliance_engine = ComplianceEngine()
    return _compliance_engine
