"""
Mock Lead State Fixtures.

Provides various LeadState configurations for testing.
"""

from typing import Any


def create_base_lead_state() -> dict[str, Any]:
    """Create minimal valid lead state."""
    return {
        "company_name": "Test Company",
        "domain": "testcompany.com",
        "industry": "technology",
        "status": "discovered",
    }


def create_discovered_lead_state() -> dict[str, Any]:
    """Lead state after discovery stage."""
    return {
        "company_name": "Austin Dental Care",
        "domain": "austindentalcare.com",
        "industry": "dental clinics",
        "location": "Austin, TX",
        "confidence_score": 0.85,
        "discovery_source": "search",
        "status": "discovered",
    }


def create_enriched_lead_state() -> dict[str, Any]:
    """Lead state after enrichment."""
    state = create_discovered_lead_state()
    state.update({
        "contact_email": "info@austindentalcare.com",
        "contact_role": "generic",
        "company_size": "10-50 employees",
        "phone_number": "+1-512-555-1234",
        "enrichment_source": "hunter",
        "enrichment_confidence": 0.9,
        "status": "enriched",
    })
    return state


def create_analyzed_lead_state() -> dict[str, Any]:
    """Lead state after website analysis."""
    state = create_enriched_lead_state()
    state.update({
        "website_intelligence": {
            "business_summary": "Full-service dental clinic.",
            "tech_stack_signals": {"platforms": ["wordpress"]},
            "automation_gaps": [{"area": "scheduling", "confidence": 0.8}],
            "website_maturity_score": 0.6,
        },
        "opportunities": [
            {
                "problem": "Phone-only booking",
                "proposed_automation": "Online scheduling",
                "estimated_impact": "Save 8 hours/week",
                "confidence": 0.8,
                "category": "scheduling",
            }
        ],
        "status": "analyzed",
    })
    return state


def create_personalized_lead_state() -> dict[str, Any]:
    """Lead state after personalization."""
    state = create_analyzed_lead_state()
    state.update({
        "personalized_hook": "I noticed your practice offers same-day appointments!",
        "proposed_service": "Automated scheduling system",
        "value_proposition": "Save 10+ hours per week",
        "status": "personalized",
    })
    return state


def create_compliant_lead_state() -> dict[str, Any]:
    """Lead state with compliant email ready to send."""
    state = create_personalized_lead_state()
    state.update({
        "email": {
            "subject": "Quick question about scheduling",
            "body": "Hi there,\n\nI noticed...\n\nBest,\nDemo\n\nP.S. Reply unsubscribe to opt out.",
            "tone": "professional",
            "compliance_approved": True,
        },
        "status": "ready_for_review",
    })
    return state


# =============================================================================
# INVALID/EDGE CASE STATES
# =============================================================================

def create_personal_email_lead_state() -> dict[str, Any]:
    """Lead state with personal email (should be blocked)."""
    state = create_discovered_lead_state()
    state.update({
        "contact_email": "john.smith@gmail.com",  # Personal email - BLOCKED
        "contact_role": "personal",
        "status": "enriched",
    })
    return state


def create_blocked_domain_lead_state() -> dict[str, Any]:
    """Lead state with blocked domain."""
    return {
        "company_name": "Blocked Company",
        "domain": "blocked-domain.com",  # In blocked list
        "industry": "spam",
        "status": "discovered",
    }


def create_missing_email_lead_state() -> dict[str, Any]:
    """Lead state without contact email."""
    state = create_discovered_lead_state()
    state["contact_email"] = None
    state["status"] = "enrichment_failed"
    return state


def create_scrape_failed_lead_state() -> dict[str, Any]:
    """Lead state after scrape failure."""
    state = create_enriched_lead_state()
    state.update({
        "scrape_error": "Connection timeout",
        "website_intelligence": None,
        "status": "scrape_failed",
    })
    return state
