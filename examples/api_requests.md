# Example API Requests & Responses

## 1. Health Check

### Request
```bash
GET http://localhost:8000/api/health
```

### Response
```json
{
  "status": "healthy",
  "environment": "development"
}
```

---

## 2. Start Market Discovery

### Request
```bash
POST http://localhost:8000/api/pipelines/discovery/start
Content-Type: application/json

{
  "industry": "dental clinics",
  "region": "Los Angeles, CA",
  "company_size": "small",
  "keywords": ["family dentist", "cosmetic dentistry"],
  "max_results": 10
}
```

### Response
```json
{
  "execution_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "status": "completed",
  "data": {
    "companies_discovered": 8,
    "companies_saved": 8,
    "company_ids": [
      "a1b2c3d4-...",
      "e5f6g7h8-..."
    ],
    "search_queries_used": [
      "dental clinics companies in Los Angeles, CA",
      "family dentist dental clinics Los Angeles, CA"
    ],
    "reasoning_summary": "Discovered 8 companies in dental clinics industry in Los Angeles, CA. Used 2 search queries. Results deduplicated and validated."
  }
}
```

---

## 3. Get Company with Full Data

### Request
```bash
GET http://localhost:8000/api/leads/companies/a1b2c3d4-...
```

### Response
```json
{
  "company": {
    "id": "a1b2c3d4-...",
    "company_name": "Bright Smile Dentistry",
    "domain": "brightsmile.com",
    "industry": "dental clinics",
    "location": "Los Angeles, CA",
    "confidence_score": 0.85,
    "status": "qualified"
  },
  "leads": [
    {
      "id": "lead-123",
      "contact_email": "info@brightsmile.com",
      "contact_role": "generic",
      "enrichment_confidence": 0.9,
      "personalized_hook": "I noticed your website mentions same-day appointments..."
    }
  ],
  "website_intelligence": {
    "business_summary": "Full-service dental clinic offering preventive, cosmetic, and restorative dentistry for families.",
    "tech_stack_signals": {
      "tools": ["wordpress", "google_analytics"],
      "has_forms": true,
      "has_chat": false
    },
    "automation_gaps": [
      {
        "area": "appointment_booking",
        "indicator": "Phone-only booking visible on homepage",
        "confidence": 0.8
      }
    ],
    "website_maturity_score": 0.6
  },
  "opportunities": [
    {
      "problem": "Patients must call to book appointments, creating friction and missed opportunities",
      "proposed_automation": "Online booking system with calendar integration",
      "estimated_impact": "Reduce no-shows by 30%, free up 2 hours/day of staff time",
      "confidence": 0.75,
      "category": "scheduling",
      "priority": 1
    }
  ]
}
```

---

## 4. Get Email Preview

### Request
```bash
GET http://localhost:8000/api/leads/lead-123/email-preview
```

### Response
```json
{
  "lead_id": "lead-123",
  "email": {
    "id": "email-456",
    "subject": "Streamline Patient Bookings at Bright Smile Dentistry",
    "body": "Hi Bright Smile team,\n\nI noticed you're offering same-day appointments on your website - that's a great patient-first approach! However, I saw that booking still requires a phone call, which might be causing some friction for busy patients.\n\nWe help dental practices like yours implement online booking systems that typically reduce no-shows by 20-30% while freeing up front desk staff for patient care.\n\nWould you be open to a 15-minute call to discuss how this could work for your practice?\n\nBest regards,\n[Your Name]\n\nP.S. Not interested? Just reply 'unsubscribe' and I won't reach out again.",
    "tone": "professional",
    "status": "pending_review",
    "compliance_approved": true
  }
}
```

---

## 5. Approve Email for Sending

### Request
```bash
POST http://localhost:8000/api/campaigns/emails/email-456/approve
Content-Type: application/json

{
  "reviewed_by": "john@mycompany.com",
  "review_notes": "Good personalization, sending approved"
}
```

### Response
```json
{
  "message": "Email approved",
  "email": {
    "id": "email-456",
    "status": "approved",
    "reviewed_by": "john@mycompany.com",
    "reviewed_at": "2024-01-15T10:30:00Z"
  }
}
```

---

## 6. Get Campaign Statistics

### Request
```bash
GET http://localhost:8000/api/campaigns/stats
```

### Response
```json
{
  "total": 45,
  "by_status": {
    "draft": 5,
    "pending_review": 12,
    "approved": 8,
    "rejected": 3,
    "sent": 15,
    "failed": 2
  },
  "pending_review": 12,
  "approved": 8,
  "sent": 15,
  "failed": 2
}
```

---

## 7. Detailed Health Check

### Request
```bash
GET http://localhost:8000/api/health/detailed
```

### Response
```json
{
  "status": "healthy",
  "environment": "development",
  "llm_provider": "openrouter",
  "cost_stats": {
    "month": "2024-01",
    "budget_usd": 100.0,
    "spent_usd": 12.45,
    "remaining_usd": 87.55,
    "percentage_used": 12.5,
    "total_requests": 156
  },
  "rate_limits": {
    "openrouter": {
      "capacity": 60,
      "remaining": 45,
      "refill_rate_per_minute": 60
    },
    "search_api": {
      "capacity": 30,
      "remaining": 28,
      "refill_rate_per_minute": 30
    }
  }
}
```
