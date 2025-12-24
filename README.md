# AI Lead Generation & Outreach Automation Platform

A production-grade, modular AI automation platform for lead discovery, enrichment, analysis, personalization, and outreach.

## 🚀 Quick Start

```bash
# 1. Clone and setup
cd ai-lead-platform
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 2. Configure environment
copy .env.example .env
# Edit .env with your API keys

# 3. Run the server
python -m src.main
```

Open http://localhost:8000/docs for the interactive API documentation.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI Layer                           │
├─────────────────────────────────────────────────────────────────┤
│  /api/pipelines  │  /api/leads  │  /api/campaigns  │  /api/health │
└────────┬─────────────────┬─────────────────┬────────────────────┘
         │                 │                 │
         ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Pipeline Layer (8 Pipelines)                │
│  Discovery → Qualification → Website → Enrichment →             │
│  Opportunities → Personalization → Compliance → Outreach        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Agent Layer (8 Agents)                     │
│  MarketDiscovery │ WebsiteIntel │ Enrichment │ Opportunity │    │
│  Personalization │ EmailGen │ Compliance │ Orchestrator         │
└────────────────────────────┬────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   LLM API   │     │  Search API │     │ Enrichment  │
│  OpenRouter │     │   SerpAPI   │     │  Hunter.io  │
│  HuggingFace│     │    Brave    │     │   Apollo    │
└─────────────┘     └─────────────┘     └─────────────┘
```

## 📁 Project Structure

```
ai-lead-platform/
├── src/
│   ├── main.py              # FastAPI entry point
│   ├── config.py            # Configuration management
│   ├── agents/              # 8 LangChain-based agents
│   ├── pipelines/           # 8 async pipelines
│   ├── tools/               # Search, scraper, enrichment
│   ├── services/            # LLM, compliance, rate limiting
│   ├── models/              # SQLAlchemy models
│   ├── repositories/        # Data access layer
│   ├── api/routes/          # FastAPI endpoints
│   └── utils/               # Exceptions, logging, validators
├── tests/                   # Test suite
├── examples/                # Example requests
├── .env.example             # Environment template
├── requirements.txt         # Dependencies
└── pyproject.toml           # Project config
```

## 🔐 Configuration

Copy `.env.example` to `.env` and configure:

```env
# Required: At least one LLM provider
OPENROUTER_API_KEY=your_key_here

# Optional: External APIs
SEARCH_API_KEY=your_serpapi_key
ENRICHMENT_API_KEY=your_hunter_key

# Database (SQLite for dev, PostgreSQL for prod)
DATABASE_URL=sqlite+aiosqlite:///./leadgen.db
```

## 🔄 Pipeline Flow

1. **Market Discovery** → Find companies via search APIs
2. **Lead Qualification** → Filter by confidence score
3. **Website Intelligence** → Analyze websites for opportunities
4. **Lead Enrichment** → Add contact emails (role-based only)
5. **Opportunity Intelligence** → Identify automation opportunities
6. **Personalization** → Create tailored offers
7. **Compliance** → Validate emails for legal compliance
8. **Outreach** → Send emails (**requires human approval**)

## 📡 API Examples

### Start Discovery Pipeline

```bash
curl -X POST http://localhost:8000/api/pipelines/discovery/start \
  -H "Content-Type: application/json" \
  -d '{
    "industry": "real estate agencies",
    "region": "Austin, TX",
    "max_results": 20
  }'
```

### Get Pending Emails for Review

```bash
curl http://localhost:8000/api/campaigns/emails/pending
```

### Approve an Email

```bash
curl -X POST http://localhost:8000/api/campaigns/emails/{email_id}/approve \
  -H "Content-Type: application/json" \
  -d '{
    "reviewed_by": "admin@company.com",
    "review_notes": "Looks good"
  }'
```

## 🛡️ Compliance & Safety

| Feature | Status |
|---------|--------|
| robots.txt compliance | ✅ Enforced |
| Role-based emails only | ✅ Enforced |
| Human approval for sending | ✅ Required |
| Rate limiting | ✅ Per-service |
| Cost tracking | ✅ Monthly budget |
| Audit logging | ✅ All actions |

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src
```

## 📦 Deployment

### Docker

```bash
docker build -t ai-lead-platform .
docker run -p 8000:8000 --env-file .env ai-lead-platform
```

### Docker Compose

```bash
docker-compose up -d
```

## 🔒 Security Notes

- **Never commit `.env`** - contains API keys
- **Email sending is disabled by default** - set `EMAIL_SENDING_ENABLED=true` only when ready
- **All credentials from environment** - no hardcoded secrets
- **Rate limiting protects external APIs** - prevents abuse

## 📄 License

MIT License - See LICENSE file for details.
