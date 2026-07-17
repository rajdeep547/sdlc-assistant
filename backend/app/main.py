from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import init_db
from app.api.v1.endpoints import requirements
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="AI SDLC Assistant",
    description="AI-powered SDLC automation tool",
    version="1.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("🚀 AI SDLC Assistant started!")
    logger.info("📚 API Docs: http://localhost:8000/docs")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    requirements.router,
    prefix="/api/v1/requirements",
    tags=["requirements"]
)

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Welcome to AI SDLC Assistant",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "requirements": "/api/v1/requirements"
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/test")
async def test():
    return {"message": "Test successful!"}