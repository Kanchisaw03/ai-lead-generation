"""API Routes Package."""

from src.api.routes.health import router as health_router
from src.api.routes.pipelines import router as pipelines_router
from src.api.routes.leads import router as leads_router
from src.api.routes.campaigns import router as campaigns_router

__all__ = [
    "health_router",
    "pipelines_router",
    "leads_router",
    "campaigns_router",
]
