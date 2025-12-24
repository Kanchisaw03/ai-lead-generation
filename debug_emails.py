"""Debug script to check leads and emails."""
import httpx

client = httpx.Client(timeout=60.0)
base = "http://localhost:8000/api"

# Check leads
print("=== LEADS ===")
r = client.get(f"{base}/leads")
leads = r.json()
print(f"Count: {leads['count']}")
for l in leads.get("leads", []):
    print(f"  ID: {l['id']}")
    print(f"  Email: {l.get('contact_email', 'none')}")
    hook = l.get("personalized_hook")
    print(f"  Hook: {hook[:50] if hook else 'NONE - needs personalization'}...")
    print()

# Check if we need to run personalization
if leads["count"] > 0:
    lead_ids = [l["id"] for l in leads["leads"]]
    
    # Check if any leads lack personalization
    needs_personalization = [l for l in leads["leads"] if not l.get("personalized_hook")]
    
    if needs_personalization:
        print(f"\n=== Running Personalization for {len(needs_personalization)} leads ===")
        r = client.post(f"{base}/pipelines/personalization/start", json={"lead_ids": lead_ids})
        print(f"Result: {r.json()}")
    
    # Now run compliance/email generation
    print(f"\n=== Running Email Generation ===")
    r = client.post(f"{base}/pipelines/compliance/start", json={
        "lead_ids": lead_ids,
        "sender_name": "Demo User",
        "sender_company": "AI Solutions"
    })
    result = r.json()
    print(f"Result: {result}")
    
    # Check emails again
    print(f"\n=== Check Emails ===")
    r = client.get(f"{base}/campaigns/emails/pending")
    emails = r.json()
    print(f"Pending emails: {emails}")

print("\nDone!")
