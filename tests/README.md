# Test Strategy & Execution Guide

## Overview

This test suite validates the AI Lead Generation Platform using:
- **Unit Tests**: Isolated tests for each agent/chain
- **Integration Tests**: Pipeline flow and state transitions  
- **Mock Fixtures**: Deterministic external dependency mocks

## File Structure

```
tests/
├── conftest.py              # Shared fixtures and mocks
├── fixtures/
│   ├── __init__.py
│   └── mock_lead_state.py   # LeadState fixtures for all stages
├── unit/
│   ├── __init__.py
│   ├── test_lead_discovery.py
│   ├── test_contact_extraction.py
│   ├── test_website_intelligence.py
│   ├── test_email_writing.py
│   └── test_compliance.py
└── integration/
    ├── __init__.py
    └── test_pipeline_smoke.py
```

## Running Tests

### Run All Tests
```bash
.\venv\Scripts\pytest tests\ -v
```

### Run Unit Tests Only
```bash
.\venv\Scripts\pytest tests\unit\ -v
```

### Run Integration Tests Only
```bash
.\venv\Scripts\pytest tests\integration\ -v
```

### Run Specific Test Class
```bash
.\venv\Scripts\pytest tests\unit\test_email_writing.py::TestEmailWordCount -v
```

### Run Tests by Marker
```bash
.\venv\Scripts\pytest -m unit       # Unit tests only
.\venv\Scripts\pytest -m integration # Integration only
```

### CI-Friendly Command
```bash
pytest tests/ --tb=short -q --no-header --junitxml=test-results.xml
```

## Test Coverage

| Component | Tests | Coverage |
|-----------|-------|----------|
| Market Discovery | 4 | Schema, filtering, empty results |
| Contact Extraction | 4 | Role-based, personal email block |
| Website Intelligence | 4 | HTML parsing, robots.txt |
| Email Writing | 6 | Word limit, opt-out, deception |
| Compliance | 6 | CAN-SPAM, blocked domains |
| Pipeline Smoke | 7 | Full flow, failures, state |

## What's Tested

### ✅ Unit Tests Verify:
- Correct input/output schema per agent
- No hallucinated fields in LLM responses
- Email body < 150 words
- Personal emails (gmail, yahoo) are blocked
- Role-based emails (info@, contact@) allowed
- Opt-out mechanism present
- No deceptive subject lines (RE:, URGENT)

### ✅ Integration Tests Verify:
- Pipeline execution order
- State transitions (discovered → enriched → analyzed → ready)
- Critical failure halts pipeline
- Missing email gracefully handled
- Compliance block prevents sending

## Mock Strategy

All external dependencies are mocked:
- **LLM API**: Returns deterministic JSON responses
- **Search API**: Returns fixed company results
- **Web Scraper**: Returns mock HTML
- **Database**: AsyncMock for sessions
- **HTTP Client**: Mock responses

## Common Failures & Fixes

### 1. Import Errors
```
ModuleNotFoundError: No module named 'src'
```
**Fix**: Run from project root with `PYTHONPATH=.`

### 2. Async Test Failures
```
RuntimeError: Event loop closed
```
**Fix**: Ensure `pytest-asyncio` is installed and `asyncio_mode = auto` in pytest.ini

### 3. Mock Patch Path Issues
```
AttributeError: module does not have attribute
```
**Fix**: Patch where the function is used, not where it's defined:
```python
# Wrong
@patch("src.services.llm_service.get_llm_service")

# Right
@patch("src.agents.market_discovery.get_llm_service")
```

### 4. Database Connection Errors
```
sqlite3.OperationalError: database is locked
```
**Fix**: Tests should mock database, not use real connection

## Safety Guarantees

- ❌ NO live scraping
- ❌ NO real API calls
- ❌ NO network requests
- ❌ NO email sending
- ✅ All deterministic
- ✅ Fast execution (<5s)
