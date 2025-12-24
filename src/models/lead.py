"""
Lead Model.

Represents a contact/lead associated with a company.
"""

from datetime import datetime
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from src.models.company import Company
    from src.models.email import Email


class Lead(Base, TimestampMixin):
    """Contact/lead associated with a company."""
    
    __tablename__ = "leads"
    
    # Primary key
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    
    # Foreign key
    company_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Contact info
    contact_email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    contact_role: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    contact_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    phone_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    
    # Enrichment data
    enrichment_source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    enrichment_confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    
    # Personalization
    personalized_hook: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    proposed_service: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    value_proposition: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Status tracking
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="new",
        index=True,
    )
    qualification_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    
    # Notes
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Relationships
    company: Mapped["Company"] = relationship(
        "Company",
        back_populates="leads",
    )
    emails: Mapped[list["Email"]] = relationship(
        "Email",
        back_populates="lead",
        cascade="all, delete-orphan",
    )
    
    def __repr__(self) -> str:
        return f"Lead(id={self.id!r}, email={self.contact_email!r}, status={self.status!r})"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "company_id": self.company_id,
            "contact_email": self.contact_email,
            "contact_role": self.contact_role,
            "contact_name": self.contact_name,
            "phone_number": self.phone_number,
            "enrichment_source": self.enrichment_source,
            "enrichment_confidence": self.enrichment_confidence,
            "personalized_hook": self.personalized_hook,
            "proposed_service": self.proposed_service,
            "value_proposition": self.value_proposition,
            "status": self.status,
            "qualification_score": self.qualification_score,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

