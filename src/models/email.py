"""
Email Model.

Stores generated emails for leads with approval workflow.
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from src.models.lead import Lead


class EmailStatus(str, Enum):
    """Email status workflow states."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SENT = "sent"
    FAILED = "failed"
    BOUNCED = "bounced"


class Email(Base, TimestampMixin):
    """Generated email for a lead."""
    
    __tablename__ = "emails"
    
    # Primary key
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    
    # Foreign key
    lead_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("leads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Email content
    subject: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    body: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    tone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    
    # Personalization tracking
    personalization_elements: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
    )
    
    # Approval workflow
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=EmailStatus.DRAFT.value,
        index=True,
    )
    compliance_approved: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    compliance_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Human review
    reviewed_by: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    review_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Sending
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    send_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Relationship
    lead: Mapped["Lead"] = relationship(
        "Lead",
        back_populates="emails",
    )
    
    @property
    def is_sendable(self) -> bool:
        """Check if email can be sent."""
        return (
            self.status == EmailStatus.APPROVED.value
            and self.compliance_approved
            and self.sent_at is None
        )
    
    def __repr__(self) -> str:
        return f"Email(id={self.id!r}, subject={self.subject[:30]!r}..., status={self.status!r})"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "lead_id": self.lead_id,
            "subject": self.subject,
            "body": self.body,
            "tone": self.tone,
            "personalization_elements": self.personalization_elements,
            "status": self.status,
            "compliance_approved": self.compliance_approved,
            "compliance_notes": self.compliance_notes,
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "review_notes": self.review_notes,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

