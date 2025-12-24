"""
Pytest Configuration and Shared Fixtures.

Provides mocks for all external dependencies:
- LLM API calls
- Search API calls
- Web scraping
- Database sessions
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Any
import json


# =============================================================================
# MOCK LEAD STATE - Standard test data
# =============================================================================

@pytest.fixture
def mock_lead_state() -> dict[str, Any]:
    """Standard LeadState for testing pipeline flow."""
    return {
        "company_name": "Austin Dental Care",
        "domain": "austindentalcare.com",
        "industry": "dental clinics",
        "location": "Austin, TX",
        "confidence_score": 0.85,
        "discovery_source": "search",
        "status": "discovered",
    }


@pytest.fixture
def mock_enriched_lead_state(mock_lead_state) -> dict[str, Any]:
    """LeadState after enrichment."""
    return {
        **mock_lead_state,
        "contact_email": "info@austindentalcare.com",
        "contact_role": "generic",
        "company_size": "10-50 employees",
        "enrichment_source": "hunter",
        "enrichment_confidence": 0.9,
        "status": "enriched",
    }


@pytest.fixture
def mock_website_intel() -> dict[str, Any]:
    """Website intelligence data."""
    return {
        "business_summary": "Full-service dental clinic offering preventive and cosmetic dentistry.",
        "tech_stack_signals": {
            "frameworks": [],
            "platforms": ["wordpress"],
            "tools": ["google_analytics"],
            "has_forms": True,
            "has_chat": False,
        },
        "automation_gaps": [
            {
                "area": "appointment_booking",
                "indicator": "Phone-only booking visible",
                "confidence": 0.85,
            }
        ],
        "services_offered": ["Preventive Care", "Cosmetic Dentistry", "Dental Implants"],
        "website_maturity_score": 0.6,
    }


@pytest.fixture
def mock_opportunity() -> dict[str, Any]:
    """Identified opportunity."""
    return {
        "problem": "Patients must call to book appointments",
        "proposed_automation": "Online scheduling system with calendar sync",
        "estimated_impact": "Reduce no-shows by 25%, save 8 hours/week",
        "confidence": 0.8,
        "category": "scheduling",
        "priority": 1,
    }


@pytest.fixture
def mock_personalization() -> dict[str, Any]:
    """Personalization data."""
    return {
        "personalized_hook": "I noticed your practice offers same-day appointments - great patient focus!",
        "proposed_service": "Automated scheduling with real-time availability",
        "value_proposition": "Save 10+ hours per week on admin while reducing no-shows by 25%",
        "tone": "professional",
    }


@pytest.fixture
def mock_email() -> dict[str, Any]:
    """Generated email."""
    return {
        "subject": "Quick question about Austin Dental Care's scheduling",
        "email_body": """Hi there,

I noticed your practice offers same-day appointments - that's great patient focus!

We help dental practices streamline their operations with automated scheduling.

Would you be open to a quick 15-minute call?

Best regards,
Demo User

P.S. Not interested? Reply 'unsubscribe' and I won't contact you again.""",
        "tone": "professional",
        "word_count": 58,
        "personalization_elements": ["same-day appointments"],
        "compliance_checklist": {
            "has_opt_out": True,
            "no_false_urgency": True,
            "sender_identified": True,
            "no_deceptive_subject": True,
        },
    }


# =============================================================================
# MOCK HTML RESPONSES
# =============================================================================

@pytest.fixture
def mock_website_html() -> str:
    """Mock HTML for web scraping tests."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Austin Dental Care - Quality Dentistry</title>
        <meta name="description" content="Full-service dental clinic in Austin, TX">
    </head>
    <body>
        <h1>Welcome to Austin Dental Care</h1>
        <p>We offer comprehensive dental services for the whole family.</p>
        <h2>Our Services</h2>
        <ul>
            <li>Preventive Care</li>
            <li>Cosmetic Dentistry</li>
            <li>Dental Implants</li>
        </ul>
        <p>Call us at (512) 555-1234 to schedule an appointment.</p>
        <a href="mailto:info@austindentalcare.com">Contact Us</a>
        <footer>
            <p>123 Main St, Austin, TX 78701</p>
        </footer>
    </body>
    </html>
    """


# =============================================================================
# MOCK SEARCH RESULTS
# =============================================================================

@pytest.fixture
def mock_search_results() -> list[dict]:
    """Mock search API response."""
    return [
        {
            "title": "Austin Dental Care - Quality Dentistry",
            "link": "https://austindentalcare.com",
            "snippet": "Full-service dental clinic in Austin offering preventive and cosmetic dentistry.",
        },
        {
            "title": "Smile Dental - Austin TX",
            "link": "https://smiledental.com",
            "snippet": "Family dentistry serving Austin for over 20 years.",
        },
        {
            "title": "Bright Smile Dentistry",
            "link": "https://brightsmile.com",
            "snippet": "Cosmetic and restorative dentistry in Austin.",
        },
    ]


# =============================================================================
# MOCK LLM RESPONSES
# =============================================================================

@pytest.fixture
def mock_llm_response_discovery() -> str:
    """Mock LLM response for market discovery."""
    return json.dumps({
        "companies": [
            {
                "company_name": "Austin Dental Care",
                "domain": "austindentalcare.com",
                "industry": "dental clinics",
                "location": "Austin, TX",
                "confidence_score": 0.85,
            }
        ],
        "reasoning_summary": "Found 1 company matching criteria.",
    })


@pytest.fixture
def mock_llm_response_analysis() -> str:
    """Mock LLM response for website analysis."""
    return json.dumps({
        "business_summary": "Full-service dental clinic.",
        "automation_gaps": [{"area": "scheduling", "confidence": 0.8}],
        "website_maturity_score": 0.6,
    })


@pytest.fixture
def mock_llm_response_email() -> str:
    """Mock LLM response for email generation."""
    return json.dumps({
        "subject": "Quick question about your scheduling",
        "email_body": "Hi there,\n\nI noticed your practice...\n\nBest,\nDemo\n\nP.S. Reply unsubscribe to opt out.",
        "tone": "professional",
        "compliance_checklist": {"has_opt_out": True, "no_false_urgency": True},
    })


# =============================================================================
# MOCK SERVICES
# =============================================================================

@pytest.fixture
def mock_llm_service():
    """Mock LLM service that returns deterministic responses."""
    mock = AsyncMock()
    mock.complete = AsyncMock(return_value="Test response")
    mock.complete_json = AsyncMock(return_value={"test": "response"})
    mock.provider = "mock"
    return mock


@pytest.fixture
def mock_compliance_engine():
    """Mock compliance engine."""
    mock = MagicMock()
    mock.check_robots_txt = AsyncMock(return_value=True)
    mock.is_domain_blocked = MagicMock(return_value=False)
    mock.check_email_compliance = MagicMock(return_value={"compliant": True, "issues": []})
    return mock


@pytest.fixture
def mock_rate_limiter():
    """Mock rate limiter that always allows."""
    mock = MagicMock()
    mock.acquire = AsyncMock(return_value=True)
    return mock


@pytest.fixture
def mock_http_client(mock_website_html):
    """Mock HTTP client for web scraping."""
    mock = AsyncMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = mock_website_html
    mock_response.raise_for_status = MagicMock()
    mock.get = AsyncMock(return_value=mock_response)
    return mock


# =============================================================================
# DATABASE SESSION MOCK
# =============================================================================

@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    mock = AsyncMock()
    mock.commit = AsyncMock()
    mock.rollback = AsyncMock()
    mock.close = AsyncMock()
    mock.add = MagicMock()
    return mock


# =============================================================================
# PYTEST CONFIGURATION
# =============================================================================

def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (isolated, fast)")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "slow: Slow tests (>1s)")


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton instances between tests."""
    # Import singletons and reset them
    import src.services.llm_service as llm
    import src.services.compliance_engine as compliance
    import src.services.rate_limiter as limiter
    import src.services.cost_tracker as cost
    
    llm._llm_service = None
    compliance._compliance_engine = None
    limiter._rate_limiter = None
    cost._cost_tracker = None
    
    yield
