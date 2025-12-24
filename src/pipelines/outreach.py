"""Outreach Pipeline - GATED BY HUMAN APPROVAL."""
from typing import Any
from src.config import settings
from src.pipelines.base import BasePipeline
from src.repositories.base import get_db_session
from src.repositories.campaign_repo import CampaignRepository
from src.repositories.lead_repo import LeadRepository
from src.services.email_service import get_email_service
from src.utils.exceptions import ComplianceViolationError


class OutreachPipeline(BasePipeline[dict, dict]):
    """Pipeline for sending approved emails.
    
    CRITICAL: This pipeline is gated by:
    1. settings.email_sending_enabled must be True
    2. Each email must be human-approved
    3. Compliance must have passed
    """
    
    name = "outreach"
    
    async def _execute(self, input_data: dict[str, Any], execution_id: str) -> dict[str, Any]:
        # SAFETY CHECK: Email sending must be explicitly enabled
        if not settings.email_sending_enabled:
            return {
                "sent_count": 0,
                "error": "Email sending is disabled. Set EMAIL_SENDING_ENABLED=true to enable.",
                "message": "Emails are stored as drafts pending human approval.",
            }
        
        # Check SMTP is configured
        if not settings.smtp_user or not settings.smtp_password:
            return {
                "sent_count": 0,
                "error": "SMTP not configured. Set SMTP_USER and SMTP_PASSWORD in .env",
                "message": "Configure your email account to send emails.",
            }
        
        email_ids = input_data.get("email_ids", [])
        from_name = input_data.get("from_name", "AI Lead Platform")
        
        results = []
        blocked = []
        
        email_service = get_email_service()
        
        async with get_db_session() as session:
            repo = CampaignRepository(session)
            lead_repo = LeadRepository(session)
            
            for email_id in email_ids:
                email = await repo.get_by_id(email_id)
                if not email:
                    blocked.append({"email_id": email_id, "reason": "Not found"})
                    continue
                
                # Verify all requirements
                if not email.is_sendable:
                    blocked.append({
                        "email_id": email_id,
                        "reason": f"Not sendable: status={email.status}, compliance={email.compliance_approved}",
                    })
                    continue
                
                # Get recipient email
                lead = await lead_repo.get_by_id(email.lead_id)
                if not lead or not lead.contact_email:
                    blocked.append({"email_id": email_id, "reason": "No recipient email"})
                    continue
                
                # Send the email via SMTP
                result = await email_service.send_email(
                    to=lead.contact_email,
                    subject=email.subject,
                    body=email.body,
                    from_name=from_name,
                )
                
                if result["success"]:
                    await repo.mark_sent(email_id)
                    results.append({
                        "email_id": email_id,
                        "to": lead.contact_email,
                        "status": "sent",
                    })
                else:
                    blocked.append({
                        "email_id": email_id,
                        "reason": result.get("error", "Unknown error"),
                    })
        
        return {
            "sent_count": len(results),
            "blocked_count": len(blocked),
            "sent": results,
            "blocked": blocked,
        }
