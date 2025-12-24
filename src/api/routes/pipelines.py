"""Pipeline Control Endpoints."""
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from src.pipelines import (
    MarketDiscoveryPipeline,
    LeadQualificationPipeline,
    WebsiteIntelPipeline,
    LeadEnrichmentPipeline,
    OpportunityIntelPipeline,
    PersonalizationPipeline,
    CompliancePipeline,
    OutreachPipeline,
)

router = APIRouter(prefix="/pipelines", tags=["Pipelines"])

# Pipeline registry
PIPELINES = {
    "market_discovery": MarketDiscoveryPipeline,
    "lead_qualification": LeadQualificationPipeline,
    "website_intelligence": WebsiteIntelPipeline,
    "lead_enrichment": LeadEnrichmentPipeline,
    "opportunity_intelligence": OpportunityIntelPipeline,
    "personalization": PersonalizationPipeline,
    "compliance": CompliancePipeline,
    "outreach": OutreachPipeline,
}


class DiscoveryInput(BaseModel):
    """Input for market discovery pipeline."""
    industry: str
    region: Optional[str] = None
    company_size: Optional[str] = "any"
    keywords: Optional[list[str]] = []
    max_results: Optional[int] = 50


class BatchInput(BaseModel):
    """Input for batch processing pipelines."""
    company_ids: Optional[list[str]] = None
    lead_ids: Optional[list[str]] = None


class OutreachInput(BaseModel):
    """Input for outreach pipeline."""
    email_ids: list[str]


@router.get("")
async def list_pipelines():
    """List available pipelines."""
    return {
        "pipelines": [
            {"name": name, "description": cls.__doc__ or ""} 
            for name, cls in PIPELINES.items()
        ]
    }


@router.post("/discovery/start")
async def start_discovery(input_data: DiscoveryInput, background_tasks: BackgroundTasks):
    """Start market discovery pipeline."""
    pipeline = MarketDiscoveryPipeline()
    
    # Run in background for long operations
    result = await pipeline.execute(input_data.model_dump())
    
    return {
        "execution_id": result.execution_id,
        "status": "completed" if result.success else "failed",
        "data": result.data,
        "error": result.error,
    }


@router.post("/qualification/start")
async def start_qualification(input_data: BatchInput):
    """Start lead qualification pipeline."""
    pipeline = LeadQualificationPipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}


@router.post("/website-intelligence/start")
async def start_website_intel(input_data: BatchInput):
    """Start website intelligence pipeline."""
    pipeline = WebsiteIntelPipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}


@router.post("/enrichment/start")
async def start_enrichment(input_data: BatchInput):
    """Start lead enrichment pipeline."""
    pipeline = LeadEnrichmentPipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}


@router.post("/opportunities/start")
async def start_opportunities(input_data: BatchInput):
    """Start opportunity intelligence pipeline."""
    pipeline = OpportunityIntelPipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}


@router.post("/personalization/start")
async def start_personalization(input_data: BatchInput):
    """Start personalization pipeline."""
    pipeline = PersonalizationPipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}


@router.post("/compliance/start")
async def start_compliance(input_data: BatchInput):
    """Start compliance pipeline (generates and validates emails)."""
    pipeline = CompliancePipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}


@router.post("/outreach/start")
async def start_outreach(input_data: OutreachInput):
    """Start outreach pipeline (sends approved emails)."""
    pipeline = OutreachPipeline()
    result = await pipeline.execute(input_data.model_dump())
    return {"execution_id": result.execution_id, "status": "completed" if result.success else "failed", "data": result.data}
