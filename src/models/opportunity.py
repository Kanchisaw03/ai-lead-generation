"""
Opportunity Model - Identified automation opportunities.
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Column, String, Float, Text, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship

from src.models.base import Base, TimestampMixin


class Opportunity(Base, TimestampMixin):
    """Opportunity model for identified automation opportunities."""
    
    __tablename__ = "opportunities"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_id = Column(String(36), ForeignKey("companies.id"), nullable=False)
    
    # Opportunity details
    problem = Column(Text, nullable=False)
    proposed_automation = Column(Text, nullable=False)
    estimated_impact = Column(String(500))
    confidence = Column(Float, default=0.5)
    
    # Classification
    category = Column(String(100))
    priority_rank = Column(Integer)
    
    # Additional metadata
    roi_estimate = Column(Float)
    implementation_complexity = Column(String(50))
    
    # Relationships
    company = relationship("Company", back_populates="opportunities")
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "company_id": str(self.company_id),
            "problem": self.problem,
            "proposed_automation": self.proposed_automation,
            "estimated_impact": self.estimated_impact,
            "confidence": self.confidence,
            "category": self.category,
            "priority_rank": self.priority_rank,
            "roi_estimate": self.roi_estimate,
            "implementation_complexity": self.implementation_complexity,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
