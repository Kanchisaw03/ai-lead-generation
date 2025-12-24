"""
Audit Log Model.

Tracks all agent decisions and actions for traceability.
"""

from datetime import datetime
from enum import Enum
import uuid

from sqlalchemy import DateTime, String, Text, func, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class AuditAction(str, Enum):
    """Types of auditable actions."""
    # Discovery
    COMPANY_DISCOVERED = "company_discovered"
    LEAD_CREATED = "lead_created"
    
    # Intelligence
    WEBSITE_CRAWLED = "website_crawled"
    WEBSITE_ANALYZED = "website_analyzed"
    
    # Enrichment
    LEAD_ENRICHED = "lead_enriched"
    ENRICHMENT_FAILED = "enrichment_failed"
    
    # Opportunities
    OPPORTUNITY_IDENTIFIED = "opportunity_identified"
    
    # Personalization
    OFFER_GENERATED = "offer_generated"
    EMAIL_GENERATED = "email_generated"
    
    # Compliance
    COMPLIANCE_CHECK_PASSED = "compliance_check_passed"
    COMPLIANCE_CHECK_FAILED = "compliance_check_failed"
    SCRAPING_BLOCKED = "scraping_blocked"
    
    # Email workflow
    EMAIL_APPROVED = "email_approved"
    EMAIL_REJECTED = "email_rejected"
    EMAIL_SENT = "email_sent"
    EMAIL_FAILED = "email_failed"
    
    # Pipeline
    PIPELINE_STARTED = "pipeline_started"
    PIPELINE_COMPLETED = "pipeline_completed"
    PIPELINE_FAILED = "pipeline_failed"
    PIPELINE_RETRIED = "pipeline_retried"


class AuditLog(Base):
    """Audit log entry for traceability."""
    
    __tablename__ = "audit_logs"
    
    # Primary key
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    
    # Timestamp
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    
    # Action info
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    
    # Entity reference
    entity_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    entity_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )
    
    # Actor (agent or user)
    actor: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    
    # Agent reasoning
    reasoning_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Additional context
    details: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
    )
    
    # Data source tracking
    data_source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    
    # Execution tracking
    execution_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )
    pipeline_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    
    def __repr__(self) -> str:
        return f"AuditLog(id={self.id!r}, action={self.action!r}, actor={self.actor!r})"
