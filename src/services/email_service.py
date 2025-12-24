"""
SMTP Email Service - Python equivalent of Nodemailer.

Supports Gmail, Outlook, and any SMTP server.
"""

import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

import aiosmtplib

from src.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class EmailService:
    """Async email service using SMTP (like Nodemailer for Python)."""
    
    # Common SMTP server configs
    SMTP_CONFIGS = {
        "gmail": {
            "host": "smtp.gmail.com",
            "port": 587,
            "use_tls": True,
        },
        "outlook": {
            "host": "smtp.office365.com", 
            "port": 587,
            "use_tls": True,
        },
        "yahoo": {
            "host": "smtp.mail.yahoo.com",
            "port": 587,
            "use_tls": True,
        },
    }
    
    def __init__(
        self,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        smtp_user: Optional[str] = None,
        smtp_password: Optional[str] = None,
        smtp_provider: Optional[str] = None,
        use_tls: bool = True,
    ):
        """Initialize email service.
        
        Args:
            smtp_host: SMTP server host (or use smtp_provider)
            smtp_port: SMTP server port
            smtp_user: Email/username for authentication
            smtp_password: Password or app password
            smtp_provider: Shortcut - 'gmail', 'outlook', 'yahoo'
            use_tls: Use TLS encryption (recommended)
        """
        # Use provider shortcuts if specified
        if smtp_provider and smtp_provider.lower() in self.SMTP_CONFIGS:
            config = self.SMTP_CONFIGS[smtp_provider.lower()]
            self.host = smtp_host or config["host"]
            self.port = smtp_port or config["port"]
            self.use_tls = config["use_tls"]
        else:
            self.host = smtp_host or settings.smtp_host
            self.port = smtp_port or settings.smtp_port
            self.use_tls = use_tls
        
        self.user = smtp_user or settings.smtp_user
        self.password = smtp_password or settings.smtp_password
        self.from_email = self.user
    
    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        reply_to: Optional[str] = None,
    ) -> dict:
        """Send an email.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            from_email: Override sender email
            from_name: Sender display name
            reply_to: Reply-to address
            
        Returns:
            dict with success status and message_id or error
        """
        try:
            # Create message
            if html_body:
                message = MIMEMultipart("alternative")
                message.attach(MIMEText(body, "plain"))
                message.attach(MIMEText(html_body, "html"))
            else:
                message = MIMEText(body, "plain")
            
            sender = from_email or self.from_email
            if from_name:
                sender = f"{from_name} <{sender}>"
            
            message["From"] = sender
            message["To"] = to
            message["Subject"] = subject
            
            if reply_to:
                message["Reply-To"] = reply_to
            
            # Send via SMTP
            async with aiosmtplib.SMTP(
                hostname=self.host,
                port=self.port,
                use_tls=self.use_tls,
            ) as smtp:
                await smtp.login(self.user, self.password)
                result = await smtp.send_message(message)
            
            logger.info(
                "email_sent",
                to=to,
                subject=subject[:50],
            )
            
            return {
                "success": True,
                "message_id": result[1] if result else None,
                "to": to,
            }
            
        except aiosmtplib.SMTPAuthenticationError as e:
            logger.error("smtp_auth_error", error=str(e))
            return {
                "success": False,
                "error": "Authentication failed. Check email/password.",
                "to": to,
            }
        except Exception as e:
            logger.error("email_send_error", error=str(e), to=to)
            return {
                "success": False,
                "error": str(e),
                "to": to,
            }
    
    async def send_bulk(
        self,
        emails: list[dict],
        delay_between: float = 1.0,
    ) -> dict:
        """Send multiple emails with rate limiting.
        
        Args:
            emails: List of dicts with 'to', 'subject', 'body' keys
            delay_between: Seconds to wait between emails (avoid spam flags)
            
        Returns:
            Summary of sent/failed emails
        """
        sent = []
        failed = []
        
        for email_data in emails:
            result = await self.send_email(
                to=email_data["to"],
                subject=email_data["subject"],
                body=email_data["body"],
                html_body=email_data.get("html_body"),
                from_name=email_data.get("from_name"),
            )
            
            if result["success"]:
                sent.append(result)
            else:
                failed.append(result)
            
            # Rate limit to avoid spam flags
            if delay_between > 0:
                await asyncio.sleep(delay_between)
        
        return {
            "sent_count": len(sent),
            "failed_count": len(failed),
            "sent": sent,
            "failed": failed,
        }


# Singleton instance
_email_service: Optional[EmailService] = None


def get_email_service() -> EmailService:
    """Get email service singleton."""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
