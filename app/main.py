"""
FastAPI application entry point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestLoggingMiddleware, ErrorHandlingMiddleware
from app.core.exceptions import AppException
from app.db.base import init_db, close_db
from app.api.health import router as health_router
from app.api.documents import router as documents_router
from app.api.summarization import router as summarization_router
from app.api.ingestion import router as ingestion_router
from app.api.rag import router as rag_router
from app.api.extraction import router as extraction_router
from app.api.fhir import router as fhir_router, root_router as fhir_root_router

# Configure logging
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context manager
    Handles startup and shutdown events
    """
    # Startup
    logger.info(
        "application_startup",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
    
    # Initialize database (commented out - will be handled by Alembic)
    # await init_db()
    
    yield
    
    # Shutdown
    logger.info("application_shutdown")
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Medical document processing system with structured extraction and FHIR conversion",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

# Add custom middleware
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(ErrorHandlingMiddleware)

# Exception handlers
@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    """Handle application exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.exception("unhandled_exception", error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# Include routers
app.include_router(health_router, prefix="", tags=["Health"])
app.include_router(documents_router, prefix="", tags=["Documents"])
app.include_router(summarization_router, prefix="", tags=["Summarization"])
app.include_router(ingestion_router, prefix="", tags=["Ingestion"])
app.include_router(rag_router, prefix="", tags=["RAG Q&A"])
app.include_router(extraction_router, prefix="", tags=["Extraction"])
app.include_router(fhir_root_router, prefix="", tags=["FHIR Conversion"])  # Root-level /to_fhir
app.include_router(fhir_router, prefix="", tags=["FHIR Conversion"])

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "docs": "/docs" if settings.debug else "disabled in production",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
