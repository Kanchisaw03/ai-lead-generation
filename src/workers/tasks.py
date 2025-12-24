"""Celery Background Tasks."""
import asyncio
from src.workers import celery_app
from src.pipelines import (
    MarketDiscoveryPipeline,
    LeadQualificationPipeline,
    WebsiteIntelPipeline,
    LeadEnrichmentPipeline,
    OpportunityIntelPipeline,
    PersonalizationPipeline,
    CompliancePipeline,
)


def run_async(coro):
    """Run async function in sync context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3)
def run_discovery_pipeline(self, input_data: dict):
    """Run market discovery pipeline as background task."""
    try:
        pipeline = MarketDiscoveryPipeline()
        result = run_async(pipeline.execute(input_data))
        return result.to_dict()
    except Exception as e:
        self.retry(exc=e, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def run_qualification_pipeline(self, input_data: dict):
    """Run qualification pipeline as background task."""
    try:
        pipeline = LeadQualificationPipeline()
        result = run_async(pipeline.execute(input_data))
        return result.to_dict()
    except Exception as e:
        self.retry(exc=e, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def run_website_intel_pipeline(self, input_data: dict):
    """Run website intelligence pipeline as background task."""
    try:
        pipeline = WebsiteIntelPipeline()
        result = run_async(pipeline.execute(input_data))
        return result.to_dict()
    except Exception as e:
        self.retry(exc=e, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def run_enrichment_pipeline(self, input_data: dict):
    """Run enrichment pipeline as background task."""
    try:
        pipeline = LeadEnrichmentPipeline()
        result = run_async(pipeline.execute(input_data))
        return result.to_dict()
    except Exception as e:
        self.retry(exc=e, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def run_full_pipeline(self, input_data: dict):
    """Run full pipeline chain for a company."""
    company_ids = input_data.get("company_ids", [])
    
    # Run pipelines in sequence
    results = {}
    
    # Qualification
    qual_result = run_async(
        LeadQualificationPipeline().execute({"company_ids": company_ids})
    )
    results["qualification"] = qual_result.to_dict()
    qualified_ids = qual_result.data.get("qualified_ids", [])
    
    if not qualified_ids:
        return {"status": "no_qualified_leads", "results": results}
    
    # Website Intelligence
    intel_result = run_async(
        WebsiteIntelPipeline().execute({"company_ids": qualified_ids})
    )
    results["website_intelligence"] = intel_result.to_dict()
    
    # Enrichment
    enrich_result = run_async(
        LeadEnrichmentPipeline().execute({"company_ids": qualified_ids})
    )
    results["enrichment"] = enrich_result.to_dict()
    
    # Opportunities
    opp_result = run_async(
        OpportunityIntelPipeline().execute({"company_ids": qualified_ids})
    )
    results["opportunities"] = opp_result.to_dict()
    
    return {"status": "completed", "results": results}
