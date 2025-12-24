"""
FastAPI Application Entry Point.

AI Lead Generation & Outreach Automation Platform
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.repositories.base import init_db, close_db
from src.api.routes.health import router as health_router
from src.api.routes.pipelines import router as pipelines_router
from src.api.routes.leads import router as leads_router
from src.api.routes.campaigns import router as campaigns_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


# Create FastAPI app
app = FastAPI(
    title="AI Lead Generation Platform",
    description="""
    Production-grade AI automation platform for lead discovery, enrichment, 
    analysis, personalization, and outreach.
    
    ## Features
    
    - **Market Discovery**: Find companies using search APIs
    - **Website Intelligence**: Analyze company websites for automation opportunities
    - **Lead Enrichment**: Add contact information from enrichment APIs
    - **Personalization**: Create tailored outreach content
    - **Compliance**: Validate all emails for legal compliance
    - **Outreach**: Send emails (gated by human approval)
    
    ## Compliance
    
    - All scraping respects robots.txt
    - Only role-based emails (info@, contact@, etc.)
    - Email sending requires explicit human approval
    - All operations are logged for audit
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health_router, prefix="/api")
app.include_router(pipelines_router, prefix="/api")
app.include_router(leads_router, prefix="/api")
app.include_router(campaigns_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AI Lead Generation Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )
