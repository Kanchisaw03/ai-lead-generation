"""Health Check Endpoints."""
from fastapi import APIRouter
from src.config import settings
from src.services.cost_tracker import get_cost_tracker
from src.services.rate_limiter import get_rate_limiter

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def health_check():
    """Basic health check."""
    return {"status": "healthy", "environment": settings.app_env}


@router.get("/detailed")
async def detailed_health():
    """Detailed health with service status."""
    cost_tracker = get_cost_tracker()
    rate_limiter = get_rate_limiter()
    
    return {
        "status": "healthy",
        "environment": settings.app_env,
        "llm_provider": "openrouter" if settings.has_openrouter else "huggingface" if settings.has_huggingface else "none",
        "cost_stats": cost_tracker.get_stats(),
        "rate_limits": rate_limiter.get_limits(),
    }
