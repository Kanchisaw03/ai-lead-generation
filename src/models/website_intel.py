"""
Website Intelligence Model - Website analysis data.
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Column, String, Float, Text, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship

from src.models.base import Base, TimestampMixin


class WebsiteIntelligence(Base, TimestampMixin):
    """Website intelligence model for website analysis data."""
    
    __tablename__ = "website_intelligence"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_id = Column(String(36), ForeignKey("companies.id"), nullable=False, unique=True)
    
    # Business understanding
    business_summary = Column(Text)
    services_offered = Column(JSON, default=list)
    
    # Technical signals
    tech_stack_signals = Column(JSON, default=dict)
    automation_gaps = Column(JSON, default=list)
    
    # CTAs and engagement
    ctas_found = Column(JSON, default=list)
    
    # Scoring
    website_maturity_score = Column(Float)
    
    # Crawl metadata
    pages_crawled = Column(Integer, default=1)
    crawl_status = Column(String(50), default="pending")
    crawl_error = Column(Text)
    last_crawled_at = Column(DateTime(timezone=True))
    
    # Relationships
    company = relationship("Company", back_populates="website_intelligence")
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "company_id": str(self.company_id),
            "business_summary": self.business_summary,
            "services_offered": self.services_offered or [],
            "tech_stack_signals": self.tech_stack_signals or {},
            "automation_gaps": self.automation_gaps or [],
            "ctas_found": self.ctas_found or [],
            "website_maturity_score": self.website_maturity_score,
            "pages_crawled": self.pages_crawled,
            "crawl_status": self.crawl_status,
            "last_crawled_at": self.last_crawled_at.isoformat() if self.last_crawled_at else None,
        }
