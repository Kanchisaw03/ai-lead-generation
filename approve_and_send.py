"""Script to approve all pending emails and optionally send them."""
import httpx
import sys

client = httpx.Client(timeout=60.0)
base = "http://localhost:8000/api"


def get_pending_emails():
    """Get all pending emails."""
    r = client.get(f"{base}/campaigns/emails/pending")
    return r.json()


def approve_email(email_id: str, reviewer: str = "admin@company.com"):
    """Approve a single email."""
    r = client.post(f"{base}/campaigns/emails/{email_id}/approve", json={
        "reviewed_by": reviewer,
        "review_notes": "Approved via script"
    })
    return r.json()


def send_emails(email_ids: list[str], from_name: str = "AI Lead Platform"):
    """Send approved emails via outreach pipeline."""
    r = client.post(f"{base}/pipelines/outreach/start", json={
        "email_ids": email_ids,
        "from_name": from_name
    })
    return r.json()


def main():
    print("=" * 60)
    print("EMAIL APPROVAL & SENDING TOOL")
    print("=" * 60)
    
    # Get pending emails
    print("\n=== Checking Pending Emails ===")
    pending = get_pending_emails()
    print(f"Found {pending['count']} pending emails")
    
    if pending["count"] == 0:
        print("No emails to approve.")
        return
    
    # Show emails
    for i, email in enumerate(pending["emails"], 1):
        print(f"\n{i}. {email['subject']}")
        print(f"   To: {email.get('lead_id', 'unknown')}")
        print(f"   Status: {email['status']}")
    
    # Ask for approval
    print("\n" + "=" * 60)
    response = input("Approve all emails? (yes/no): ").strip().lower()
    
    if response not in ["yes", "y"]:
        print("Cancelled.")
        return
    
    # Get reviewer name
    reviewer = input("Your email (for audit): ").strip() or "admin@company.com"
    
    # Approve all
    print("\n=== Approving Emails ===")
    approved_ids = []
    for email in pending["emails"]:
        result = approve_email(email["id"], reviewer)
        if "email" in result:
            print(f"  ✓ Approved: {email['subject'][:40]}...")
            approved_ids.append(email["id"])
        else:
            print(f"  ✗ Failed: {result.get('detail', 'Unknown error')}")
    
    if not approved_ids:
        print("No emails approved.")
        return
    
    # Ask to send
    print("\n" + "=" * 60)
    response = input(f"Send {len(approved_ids)} approved emails now? (yes/no): ").strip().lower()
    
    if response not in ["yes", "y"]:
        print("Emails approved but not sent. Run outreach pipeline later to send.")
        return
    
    # Get sender name
    from_name = input("Sender name (default: AI Lead Platform): ").strip() or "AI Lead Platform"
    
    # Send
    print("\n=== Sending Emails ===")
    result = send_emails(approved_ids, from_name)
    
    if "error" in result and result.get("sent_count", 0) == 0:
        print(f"  ⚠ {result['error']}")
        print(f"  {result.get('message', '')}")
    else:
        print(f"  ✓ Sent: {result.get('sent_count', 0)}")
        print(f"  ✗ Blocked: {result.get('blocked_count', 0)}")
        
        if result.get("blocked"):
            print("\n  Blocked emails:")
            for b in result["blocked"]:
                print(f"    - {b.get('email_id', 'unknown')}: {b.get('reason', 'unknown')}")
    
    print("\n" + "=" * 60)
    print("Done!")


if __name__ == "__main__":
    main()
