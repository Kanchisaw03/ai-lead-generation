"""Demo script to run the complete pipeline workflow."""
import httpx
import json

client = httpx.Client(timeout=180.0)
base = "http://localhost:8000/api"

print("=" * 60)
print("AI LEAD PLATFORM - FULL WORKFLOW DEMO")
print("=" * 60)

# Step 1: Get discovered companies
print("\n=== STEP 1: Get Companies ===")
r = client.get(f"{base}/leads/companies")
companies = r.json()
print(f"Companies found: {companies['count']}")

if companies["count"] == 0:
    print("\nNo companies found. Running discovery first...")
    r = client.post(f"{base}/pipelines/discovery/start", json={
        "industry": "dental clinics",
        "region": "Austin, TX",
        "max_results": 3
    })
    result = r.json()
    print(f"Discovery result: {result['status']}")
    
    # Fetch companies again
    r = client.get(f"{base}/leads/companies")
    companies = r.json()
    print(f"Companies after discovery: {companies['count']}")

if companies["count"] > 0:
    for c in companies["companies"][:3]:
        print(f"  - {c['company_name']} ({c['domain']})")
    
    company_ids = [c["id"] for c in companies["companies"][:2]]
    
    # Step 2: Run Website Intelligence
    print(f"\n=== STEP 2: Website Intelligence ===")
    r = client.post(f"{base}/pipelines/website-intelligence/start", json={"company_ids": company_ids})
    result = r.json()
    print(f"Status: {result.get('status', 'unknown')}")
    if result.get("data"):
        print(f"Analyzed: {result['data'].get('analyzed_count', 0)} companies")
    
    # Step 3: Run Lead Enrichment
    print(f"\n=== STEP 3: Lead Enrichment ===")
    r = client.post(f"{base}/pipelines/enrichment/start", json={"company_ids": company_ids})
    result = r.json()
    print(f"Status: {result.get('status', 'unknown')}")
    if result.get("data"):
        print(f"Enriched: {result['data'].get('enriched_count', 0)} companies")
    
    # Step 4: Get leads
    print(f"\n=== STEP 4: Check Leads ===")
    r = client.get(f"{base}/leads")
    leads = r.json()
    print(f"Leads found: {leads['count']}")
    
    if leads["count"] > 0:
        lead_ids = [l["id"] for l in leads["leads"][:2]]
        
        # Step 5: Run Personalization
        print(f"\n=== STEP 5: Personalization ===")
        r = client.post(f"{base}/pipelines/personalization/start", json={"lead_ids": lead_ids})
        result = r.json()
        print(f"Status: {result.get('status', 'unknown')}")
        
        # Step 6: Run Compliance (generates emails)
        print(f"\n=== STEP 6: Generate Emails (Compliance) ===")
        r = client.post(f"{base}/pipelines/compliance/start", json={"lead_ids": lead_ids})
        result = r.json()
        print(f"Status: {result.get('status', 'unknown')}")
        if result.get("data"):
            print(f"Emails processed: {result['data'].get('processed_count', 0)}")
        
        # Step 7: Check pending emails
        print(f"\n=== STEP 7: Pending Emails ===")
        r = client.get(f"{base}/campaigns/emails/pending")
        emails = r.json()
        print(f"Pending emails: {emails.get('count', 0)}")
        for e in emails.get("emails", [])[:3]:
            print(f"  - Subject: {e.get('subject', 'N/A')[:50]}...")

print("\n" + "=" * 60)
print("WORKFLOW COMPLETE!")
print("=" * 60)
print("\nView results at:")
print("  - Companies: http://localhost:8000/api/leads/companies")
print("  - Leads: http://localhost:8000/api/leads")
print("  - Pending Emails: http://localhost:8000/api/campaigns/emails/pending")
print("  - API Docs: http://localhost:8000/docs")
