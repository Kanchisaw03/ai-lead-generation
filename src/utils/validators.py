"""
Input Validators for AI Lead Generation Platform.

Provides validation utilities for domains, emails, URLs, and other inputs.
"""

import re
from urllib.parse import urlparse

from src.utils.exceptions import ValidationError


# Regex patterns
DOMAIN_PATTERN = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
)
EMAIL_PATTERN = re.compile(
    r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)
# Role-based email prefixes (allowed for cold outreach)
ROLE_BASED_PREFIXES = {
    "info", "contact", "hello", "support", "sales", "admin",
    "office", "team", "help", "inquiries", "business", "press",
    "media", "partnerships", "careers", "jobs", "hr",
}


def validate_domain(domain: str) -> str:
    """Validate and normalize a domain name.
    
    Args:
        domain: Domain to validate
        
    Returns:
        Normalized domain (lowercase, no protocol)
        
    Raises:
        ValidationError: If domain is invalid
    """
    if not domain:
        raise ValidationError(
            "Domain cannot be empty",
            field="domain",
            value=domain,
        )
    
    # Remove protocol if present
    if "://" in domain:
        parsed = urlparse(domain)
        domain = parsed.netloc or parsed.path
    
    # Remove www. prefix
    if domain.startswith("www."):
        domain = domain[4:]
    
    # Remove trailing slash and path
    domain = domain.split("/")[0].lower().strip()
    
    # Validate format
    if not DOMAIN_PATTERN.match(domain):
        raise ValidationError(
            f"Invalid domain format: {domain}",
            field="domain",
            value=domain,
            constraints=["Must be a valid domain name (e.g., example.com)"],
        )
    
    return domain


def validate_email(email: str, *, allow_personal: bool = False) -> str:
    """Validate an email address.
    
    Args:
        email: Email to validate
        allow_personal: If False, only role-based emails are allowed
        
    Returns:
        Normalized email (lowercase)
        
    Raises:
        ValidationError: If email is invalid or personal (when not allowed)
    """
    if not email:
        raise ValidationError(
            "Email cannot be empty",
            field="email",
            value=email,
        )
    
    email = email.lower().strip()
    
    if not EMAIL_PATTERN.match(email):
        raise ValidationError(
            f"Invalid email format: {email}",
            field="email",
            value=email,
        )
    
    if not allow_personal:
        prefix = email.split("@")[0]
        if prefix not in ROLE_BASED_PREFIXES:
            # Check if it looks like a personal email (first.last, firstlast, etc.)
            if not any(prefix.startswith(role) for role in ROLE_BASED_PREFIXES):
                raise ValidationError(
                    f"Personal emails not allowed: {email}. "
                    "Only role-based emails (info@, contact@, etc.) are permitted.",
                    field="email",
                    value=email,
                    constraints=list(f"{p}@..." for p in sorted(ROLE_BASED_PREFIXES)[:5]),
                )
    
    return email


def validate_url(url: str, *, require_https: bool = False) -> str:
    """Validate a URL.
    
    Args:
        url: URL to validate
        require_https: If True, only HTTPS URLs are allowed
        
    Returns:
        Normalized URL
        
    Raises:
        ValidationError: If URL is invalid
    """
    if not url:
        raise ValidationError(
            "URL cannot be empty",
            field="url",
            value=url,
        )
    
    # Add https if no protocol
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    
    try:
        parsed = urlparse(url)
    except Exception as e:
        raise ValidationError(
            f"Invalid URL: {url}",
            field="url",
            value=url,
        ) from e
    
    if not parsed.netloc:
        raise ValidationError(
            f"Invalid URL (no host): {url}",
            field="url",
            value=url,
        )
    
    if require_https and parsed.scheme != "https":
        raise ValidationError(
            f"HTTPS required: {url}",
            field="url",
            value=url,
            constraints=["URL must use HTTPS"],
        )
    
    return url


def validate_industry(industry: str) -> str:
    """Validate and normalize an industry name.
    
    Args:
        industry: Industry to validate
        
    Returns:
        Normalized industry name
        
    Raises:
        ValidationError: If industry is invalid
    """
    if not industry or not industry.strip():
        raise ValidationError(
            "Industry cannot be empty",
            field="industry",
            value=industry,
        )
    
    # Normalize: title case, strip whitespace
    industry = industry.strip().title()
    
    if len(industry) < 2:
        raise ValidationError(
            "Industry name too short",
            field="industry",
            value=industry,
            constraints=["At least 2 characters"],
        )
    
    if len(industry) > 100:
        raise ValidationError(
            "Industry name too long",
            field="industry",
            value=industry,
            constraints=["Maximum 100 characters"],
        )
    
    return industry


def validate_company_name(name: str) -> str:
    """Validate and normalize a company name.
    
    Args:
        name: Company name to validate
        
    Returns:
        Normalized company name
        
    Raises:
        ValidationError: If name is invalid
    """
    if not name or not name.strip():
        raise ValidationError(
            "Company name cannot be empty",
            field="company_name",
            value=name,
        )
    
    name = name.strip()
    
    if len(name) < 2:
        raise ValidationError(
            "Company name too short",
            field="company_name",
            value=name,
            constraints=["At least 2 characters"],
        )
    
    if len(name) > 200:
        raise ValidationError(
            "Company name too long",
            field="company_name",
            value=name,
            constraints=["Maximum 200 characters"],
        )
    
    return name


def sanitize_text(text: str, *, max_length: int = 10000) -> str:
    """Sanitize text input by removing control characters.
    
    Args:
        text: Text to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Remove control characters except newlines and tabs
    sanitized = "".join(
        char for char in text
        if char in ("\n", "\t") or (ord(char) >= 32 and ord(char) != 127)
    )
    
    # Truncate if too long
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    return sanitized.strip()
