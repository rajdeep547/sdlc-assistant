from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import logging

from app.core.database import init_db
from app.api.v1.endpoints import requirements, auth, projects

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI SDLC Assistant",
    description="AI-powered SDLC automation tool",
    version="2.0.0",
)


@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("AI SDLC Assistant started")
    logger.info("API Docs: http://localhost:8000/docs")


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
    tags=["requirements"],
)
app.include_router(
    auth.router,
    prefix="/api/v1/auth",
    tags=["auth"],
)
app.include_router(
    projects.router,
    prefix="/api/v1/projects",
    tags=["projects"],
)


@app.get("/health")
async def health():
    return {"status": "healthy", "version": "2.0.0"}


# Serve the frontend explicitly by filename rather than mounting the repo
# root — that directory also holds backend/.env, sdlc.db, and venv/, which
# must never be reachable over HTTP.
@app.get("/")
async def serve_frontend_index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/script.js")
async def serve_frontend_script():
    return FileResponse(FRONTEND_DIR / "script.js", media_type="application/javascript")


@app.get("/styles.css")
async def serve_frontend_styles():
    return FileResponse(FRONTEND_DIR / "styles.css", media_type="text/css")
