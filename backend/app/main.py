from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.database import init_db
from backend.app.api.v1.endpoints import requirements
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI SDLC Assistant",
    description="AI-powered SDLC automation tool",
    version="2.0.0"
)

@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("🚀 AI SDLC Assistant started!")
    logger.info("📚 API Docs: http://localhost:8000/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    requirements.router,
    prefix="/api/v1/requirements",
    tags=["requirements"]
)

@app.get("/")
async def root():
    return {
        "message": "Welcome to AI SDLC Assistant",
        "version": "2.0.0",
        "status": "running"
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "version": "2.0.0"}