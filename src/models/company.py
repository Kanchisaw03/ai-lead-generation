"""
Company Model.

Represents a discovered company/business entity.
"""

from datetime import datetime
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Float, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from src.models.lead import Lead
    from src.models.website_intel import WebsiteIntelligence
    from src.models.opportunity import Opportunity


class Company(Base, TimestampMixin):
    """Company/business entity discovered during market research."""
    
    __tablename__ = "companies"
    
    # Primary key
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    
    # Core fields
    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    domain: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
    )
    industry: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )
    location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    
    # Discovery metadata
    discovery_source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="unknown",
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    
    # Additional info
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    company_size: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    linkedin_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    
    # Status
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="discovered",
        index=True,
    )
    
    # Relationships
    leads: Mapped[list["Lead"]] = relationship(
        "Lead",
        back_populates="company",
        cascade="all, delete-orphan",
    )
    website_intelligence: Mapped["WebsiteIntelligence | None"] = relationship(
        "WebsiteIntelligence",
        back_populates="company",
        uselist=False,
        cascade="all, delete-orphan",
    )
    opportunities: Mapped[list["Opportunity"]] = relationship(
        "Opportunity",
        back_populates="company",
        cascade="all, delete-orphan",
    )
    
    def __repr__(self) -> str:
        return f"Company(id={self.id!r}, name={self.company_name!r}, domain={self.domain!r})"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "company_name": self.company_name,
            "domain": self.domain,
            "industry": self.industry,
            "location": self.location,
            "discovery_source": self.discovery_source,
            "confidence_score": self.confidence_score,
            "description": self.description,
            "company_size": self.company_size,
            "linkedin_url": self.linkedin_url,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

